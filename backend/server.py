#!/usr/bin/env python3
"""Experimental NEX backend built on MIT-licensed NintendoClients.

Protocol schemas, codecs, and PRUDP come from NintendoClients 5.2.0.
This module adds a two-account coordinator, not a general Nintendo service.
See docs/DEPENDENCY_MIGRATION.md for provenance and compatibility limits.
"""
import argparse
import asyncio
import base64
import contextlib
import copy
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import secrets
import ssl
import weakref
from dataclasses import dataclass, field
from http import HTTPStatus

import anyio
from anynet import util
from nintendo.nex import authentication, common, kerberos, matchmaking
from nintendo.nex import nattraversal, notification, prudp, rmc, secure, settings, utility
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

LOG = logging.getLogger(__name__)
PLAYERS = (1001, 1002)
MAX_CONNECTIONS = 16


def switch_settings(access_key, version=40500):
    config = settings.default()
    config.configure(access_key, version, 0)
    for name, value in {
        'nex.pid_size': 8, 'nex.struct_header': 1,
        'prudp.transport': settings.Settings.TRANSPORT_WEBSOCKET,
        'prudp.version': 2, 'prudp.minor_version': 5,
        'prudp.encryption': settings.Settings.ENCRYPTION_NONE,
        'kerberos.key_derivation': 1,
    }.items():
        config[name] = value
    return config


@dataclass(frozen=True)
class Identity:
    account_proof: str
    transport_hash: bytes


def identities_from_environment():
    result = {}
    for pid, suffix in ((1001, ''), (1002, '_2')):
        proof = os.environ.get('LETSGO_TEST_PROOF' + suffix, '')
        token = os.environ.get('LETSGO_TRANSPORT_PROOF' + suffix, '')
        if min(len(proof), len(token)) < 32 or max(len(proof), len(token)) > 512:
            raise ValueError('configure two distinct account and transport credentials')
        result[pid] = Identity(proof, hashlib.sha256(token.encode()).digest())
    a, b = result.values()
    if a.account_proof == b.account_proof or a.transport_hash == b.transport_hash:
        raise ValueError('players must have distinct credentials')
    return result


def transport_principal(headers, identities):
    values = headers.get_all('Authorization')
    if len(values) != 1 or not values[0].startswith('Bearer '):
        return None
    token = values[0][7:]
    if not 32 <= len(token) <= 512:
        return None
    digest = hashlib.sha256(token.encode()).digest()
    matches = [pid for pid, identity in identities.items()
               if hmac.compare_digest(digest, identity.transport_hash)]
    return matches[0] if len(matches) == 1 else None


def account_token(data):
    """Accept a synthetic proof directly or inside the client's unsigned envelope.

    The envelope is only a carrier. Identity comes from exact secret comparison
    plus the separately authenticated TLS WebSocket, never from its claims.
    """
    token = getattr(data, 'token', '')
    if not isinstance(token, str) or len(token) > 65536:
        return ''
    if token.startswith('nx2.'):
        return token
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return ''
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + '=' * (-len(parts[1]) % 4)))
        value = payload.get('nnex', '')
        return value if isinstance(value, str) else ''
    except (ValueError, TypeError, UnicodeError):
        return ''


def response(**fields):
    result = rmc.RMCResponse()
    result.__dict__.update(fields)
    return result


class Authentication(authentication.AuthenticationServerNX):
    def __init__(self, config, identities, server_key, advertised_ports):
        super().__init__()
        self.config = config
        self.identities = identities
        self.server_key = server_key
        self.advertised_ports = advertised_ports

    def issue(self, client, username, data):
        pid = client.pid()
        identity = self.identities.get(pid)
        if identity is None or username != str(pid) or not hmac.compare_digest(
                account_token(data).encode(), identity.account_proof.encode()):
            raise common.RMCError('RendezVous::InvalidUsername')
        source_key = secrets.token_bytes(16)
        ticket = kerberos.ClientTicket()
        ticket.target = 1
        ticket.session_key = secrets.token_bytes(self.config['kerberos.key_size'])
        internal = kerberos.ServerTicket()
        internal.timestamp = common.DateTime.now()
        internal.source = pid
        internal.session_key = ticket.session_key
        ticket.internal = internal.encrypt(self.server_key, self.config)
        connection = authentication.RVConnectionData()
        connection.main_station = common.StationURL(
            address='127.0.0.1', port=self.advertised_ports[pid], PID=1, sid=1, stream=10)
        connection.server_time = common.DateTime.now()
        return response(result=common.Result.success(), pid=pid,
                        ticket=ticket.encrypt(source_key, self.config),
                        connection_data=connection, server_name='local-test',
                        source_key=source_key.hex())

    async def validate_and_request_ticket_with_custom_data(self, client, username, extra_data):
        return self.issue(client, username, extra_data)

    async def validate_and_request_ticket_with_param(self, client, param):
        result = self.issue(client, param.username, param.data)
        value = authentication.ValidateAndRequestTicketResult()
        value.pid = result.pid
        value.ticket = result.ticket
        value.server_url = result.connection_data.main_station
        value.server_time = common.DateTime.now()
        value.server_name = result.server_name
        value.source_key = result.source_key
        return value


@dataclass
class Room:
    session: matchmaking.MatchmakeSession
    members: list[int] = field(default_factory=list)


class Coordinator:
    def __init__(self, local_addresses):
        self.local_addresses = local_addresses
        self.clients = {}
        self.stations = {}
        self.rooms = {}
        self.next_room = 1
        self.next_connection = 1
        self.connection_ids = {}
        self.tasks = set()

    def require_player(self, client):
        pid = client.pid()
        if pid not in PLAYERS:
            raise common.RMCError('RendezVous::InvalidUsername')
        return pid

    def require_room(self, client, gid, owner=False):
        pid = self.require_player(client)
        room = self.rooms.get(gid)
        if room is None:
            raise common.RMCError('RendezVous::SessionVoid')
        if pid not in room.members or (owner and room.session.owner != pid):
            raise common.RMCError('Core::InvalidArgument')
        return room

    def leave(self, pid):
        for gid, room in list(self.rooms.items()):
            if pid in room.members:
                room.members.remove(pid)
                if not room.members or room.session.owner == pid:
                    del self.rooms[gid]
                else:
                    room.session.num_participants = len(room.members)

    def match(self, client, session, create=False):
        pid = self.require_player(client)
        if session.system_password_enabled:
            raise common.RMCError('Core::NotImplemented')

        def compatible(target):
            return (target.game_mode == session.game_mode
                    and target.attribs == session.attribs
                    and target.codeword == session.codeword
                    and target.user_password_enabled == session.user_password_enabled
                    and hmac.compare_digest(target.user_password.encode(), session.user_password.encode()))

        for room in self.rooms.values():
            if pid in room.members:
                if compatible(room.session):
                    return copy.deepcopy(room.session)
                self.leave(pid)
                break
        if not create:
            for room in self.rooms.values():
                target = room.session
                if (target.open_participation and len(room.members) < 2
                        and compatible(target)):
                    room.members.append(pid)
                    target.num_participants = len(room.members)
                    self.participation(pid, room)
                    return copy.deepcopy(target)
        if len(self.rooms) >= 2:
            raise common.RMCError('RendezVous::SessionFull')
        target = copy.deepcopy(session)
        target.id = self.next_room
        self.next_room += 1
        target.owner = target.host = pid
        target.max_participants = 2
        target.min_participants = min(target.min_participants, 2)
        target.num_participants = 1
        target.session_key = secrets.token_bytes(32)
        target.started_time = common.DateTime.now()
        room = Room(target, [pid])
        self.rooms[target.id] = room
        self.participation(pid, room)
        return copy.deepcopy(target)

    def participation(self, pid, room):
        # Public Notification protocol: type 3001 targets the room owner.
        async def send():
            await asyncio.sleep(0.05)  # Send after the joining method's response.
            current = self.rooms.get(room.session.id)
            owner = self.clients.get(room.session.owner)
            if current is not room or pid not in room.members or owner is None:
                return
            event = notification.NotificationEvent()
            event.pid, event.type = pid, 3001
            event.param1, event.param2 = room.session.id, pid
            event.param3 = len(room.members)
            try:
                await notification.NotificationClient(owner).process_notification_event(event)
            except (RuntimeError, anyio.BrokenResourceError, ConnectionClosed):
                pass
        task = asyncio.create_task(send())
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    def relay_stations(self, requester, owner):
        urls = self.stations.get(owner, [])
        local = next((url for url in urls if url['CID'] and not url.is_public()), None)
        if local is None:
            return []
        candidate = local.copy()
        candidate['address'] = self.local_addresses[requester]
        candidate['port'] = 41001 if requester == 1001 else 41002
        candidate['type'] = 3
        # Pa is an additional client station field, preserved by StationURL.
        candidate['Pa'] = self.local_addresses[requester]
        return [candidate]


class SecureConnection(secure.SecureConnectionServer):
    def __init__(self, state):
        super().__init__()
        self.state = state

    async def register(self, client, urls):
        pid = self.state.require_player(client)
        if not urls or len(urls) > 8:
            raise common.RMCError('Core::InvalidArgument')
        cid = self.state.next_connection
        self.state.next_connection += 1
        self.state.connection_ids[pid] = cid
        self.state.stations[pid] = [url.copy() for url in urls]
        public = urls[0].copy()
        public['PID'], public['CID'] = pid, cid
        public['type'] = public['type'] | 2
        return response(result=common.Result.success(), connection_id=cid, public_station=public)

    async def register_ex(self, client, urls, login_data):
        return await self.register(client, urls)

    async def update_urls(self, client, urls):
        pid = self.state.require_player(client)
        if len(urls) > 8:
            raise common.RMCError('Core::InvalidArgument')
        self.state.stations[pid] = [url.copy() for url in urls]

    async def replace_url(self, client, url, new):
        pid = self.state.require_player(client)
        existing = self.state.stations.get(pid, [])
        self.state.stations[pid] = [new.copy() if value == url else value for value in existing]

    async def test_connectivity(self, client):
        self.state.require_player(client)


class MatchMaking(matchmaking.MatchMakingServer):
    def __init__(self, state):
        super().__init__()
        self.state = state

    async def get_session_urls(self, client, gid):
        room = self.state.require_room(client, gid)
        return self.state.relay_stations(client.pid(), room.session.host)

    async def get_participants(self, client, gid):
        return list(self.state.require_room(client, gid).members)

    async def get_detailed_participants(self, client, gid):
        result = []
        for pid in self.state.require_room(client, gid).members:
            value = matchmaking.ParticipantDetails()
            value.pid, value.name, value.message, value.participants = pid, str(pid), '', 1
            result.append(value)
        return result

    async def unregister_gathering(self, client, gid):
        self.state.require_room(client, gid, owner=True)
        del self.state.rooms[gid]
        return True

    async def update_session_url(self, client, gid, url):
        self.state.require_room(client, gid, owner=True)
        return True

    async def update_session_host(self, client, gid, is_migrate_owner):
        room = self.state.require_room(client, gid, owner=True)
        room.session.host = client.pid()

    async def update_session_host_v1(self, client, gid):
        await self.update_session_host(client, gid, False)


class MatchMakingExt(matchmaking.MatchMakingServerExt):
    def __init__(self, state):
        super().__init__()
        self.state = state

    async def end_participation(self, client, gid, message):
        self.state.require_room(client, gid)
        self.state.leave(client.pid())
        return True

    async def get_participants(self, client, gid, only_active):
        return list(self.state.require_room(client, gid).members)

    async def get_detailed_participants(self, client, gid, only_active):
        return await MatchMaking(self.state).get_detailed_participants(client, gid)


class MatchmakeExtension(matchmaking.MatchmakeExtensionServer):
    def __init__(self, state):
        super().__init__()
        self.state = state

    async def auto_matchmake_with_param_postpone(self, client, param):
        if param.participants or param.target_gids or param.search_criteria:
            # Advanced search/join semantics have not been ported or validated.
            raise common.RMCError('Core::NotImplemented')
        return self.state.match(client, param.session)

    async def create_matchmake_session_with_param(self, client, param):
        if param.additional_participants:
            raise common.RMCError('Core::NotImplemented')
        return self.state.match(client, param.session, create=True)

    async def join_matchmake_session_with_param(self, client, param):
        pid = self.state.require_player(client)
        room = self.state.rooms.get(param.gid)
        if room is None:
            raise common.RMCError('RendezVous::SessionVoid')
        # Password-protected sessions must use the credential-aware auto matcher.
        if room.session.user_password_enabled or not room.session.open_participation:
            raise common.RMCError('Core::InvalidArgument')
        if pid not in room.members:
            if len(room.members) == 2:
                raise common.RMCError('RendezVous::SessionFull')
            self.state.leave(pid)
            room.members.append(pid)
            room.session.num_participants = len(room.members)
            self.state.participation(pid, room)
        return copy.deepcopy(room.session)

    async def find_matchmake_session_by_single_gathering_id(self, client, gid):
        return copy.deepcopy(self.state.require_room(client, gid).session)

    async def close_participation(self, client, gid):
        self.state.require_room(client, gid, owner=True).session.open_participation = False

    async def open_participation(self, client, gid):
        self.state.require_room(client, gid, owner=True).session.open_participation = True

    async def update_progress_score(self, client, gid, score):
        self.state.require_room(client, gid).session.progress_score = score


class Utility(utility.UtilityServer):
    async def acquire_nex_unique_id(self, client):
        return secrets.randbits(63) or 1

    async def get_integer_settings(self, client, index):
        return {}

    async def get_string_settings(self, client, index):
        return {}


class NATTraversal(nattraversal.NATTraversalServer):
    async def report_nat_properties(self, client, natm, natf, rtt):
        pass  # The private relay doesn't use NAT classification or hole punching.

    async def report_nat_traversal_result(self, client, cid, result):
        pass

    async def report_nat_traversal_result_detail(self, client, cid, result, detail, rtt):
        pass


class BoundStream(prudp.PRUDPServerStream):
    """Bind both ticketed and ticketless PRUDP to this authenticated WebSocket."""
    async def serve_client(self, client):
        try:
            await super().serve_client(client)
        finally:
            # NintendoClients 5.2.0 signals EOF but leaves queue receive ends
            # open. Close both ends after its connection context has exited.
            with anyio.CancelScope(shield=True):
                await close_packet_queues(client)

    def process_login_request(self, data, client):
        pid = self._transport.principal
        if self._key is None:
            return b''
        if data:
            result = super().process_login_request(data, client)
            if client.pid() != pid:
                raise ValueError('ticket does not match transport identity')
            return result
        client.login(pid, 0, secrets.token_bytes(self._settings['kerberos.key_size']))
        return b''


async def close_packet_queues(client):
    for queue in [*client._packets, client._unreliable_packets]:
        await queue.close()


class WebSocketTransport(prudp.PRUDPServerTransport):
    """Small adapter around the pinned library's PRUDP server stream API."""
    def __init__(self, config, websocket, principal):
        super().__init__(config)
        self.websocket = websocket
        self.principal = principal

    def local_address(self):
        return self.websocket.local_address[:2]

    async def _sendto(self, data, addr):
        await self.websocket.send(data)


class BoundClient(rmc.RMCClient):
    def __init__(self, config, client, principal):
        super().__init__(config, client)
        self.principal = principal

    def pid(self):
        return self.principal


@contextlib.asynccontextmanager
async def endpoint(config, handlers, identities, tls_context, port, *, server_key=None, state=None):
    principals = weakref.WeakKeyDictionary()

    def authorize(connection, request):
        pid = transport_principal(request.headers, identities)
        if pid is None:
            return connection.respond(HTTPStatus.UNAUTHORIZED, 'Unauthorized\n')
        if len(principals) >= MAX_CONNECTIONS:
            return connection.respond(HTTPStatus.SERVICE_UNAVAILABLE, 'Busy\n')
        principals[connection] = pid
        connection.transport_principal = pid

    def check_response(connection, request, response):
        if response.status_code != 101:
            principals.pop(connection, None)

    async def handle(websocket):
        pid = websocket.transport_principal
        transport = WebSocketTransport(config, websocket, pid)

        async def connected(client):
            bound = BoundClient(config, client, pid)
            async with bound:
                if state is not None:
                    previous = state.clients.get(pid)
                    if previous is not None:
                        await previous.close()
                    state.clients[pid] = bound
                try:
                    await bound.start(handlers)
                finally:
                    if state is not None and state.clients.get(pid) is bound:
                        state.clients.pop(pid, None)
                        state.stations.pop(pid, None)
                        state.connection_ids.pop(pid, None)
                        state.leave(pid)

        try:
            async with util.create_task_group() as group:
                # The pinned library has no public connection-authentication hook.
                # Isolate its stream adaptation here; do not modify its sources.
                stream = BoundStream(config, transport, connected, server_key, group, 0,
                                     transport.local_address(), 1, 10)
                with transport._ports.bind(stream, 1, 10):
                    async for data in websocket:
                        if not isinstance(data, bytes):
                            await websocket.close(code=1003)
                            break
                        await transport._process_data(data, websocket.remote_address[:2])
        except ConnectionClosed:
            pass
        finally:
            principals.pop(websocket, None)

    # No protocol is selected when the client omits NEX, matching local_proxy's
    # existing handshake. A client offering NEX has it negotiated explicitly.
    def select_protocol(connection, offered):
        return 'NEX' if 'NEX' in offered else None

    async with serve(handle, '127.0.0.1', port, ssl=tls_context,
                     process_request=authorize, subprotocols=['NEX'],
                     process_response=check_response,
                     select_subprotocol=select_protocol, compression=None,
                     open_timeout=10, close_timeout=1, max_size=65536,
                     max_queue=8, logger=logging.getLogger('websockets.server')) as server:
        yield server


async def run(args, identities):
    tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
    tls_context.load_cert_chain(args.tls_cert, args.tls_key)
    config = switch_settings(os.environ['LETSGO_NEX_ACCESS_KEY'])
    server_key = secrets.token_bytes(16)
    state = Coordinator({1001: args.first_ip, 1002: args.second_ip})
    auth = Authentication(config, identities, server_key, {1001: 18080, 1002: 18081})
    game = [SecureConnection(state), MatchMaking(state), MatchMakingExt(state),
            MatchmakeExtension(state), Utility(), NATTraversal()]
    async with endpoint(config, [auth], identities, tls_context, args.auth_port):
        async with endpoint(config, game, identities, tls_context, args.port,
                            server_key=server_key, state=state):
            LOG.info('Two-player research endpoints ready on loopback')
            await asyncio.Future()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=28080)
    parser.add_argument('--auth-port', type=int, default=28443)
    parser.add_argument('--tls-cert', required=True)
    parser.add_argument('--tls-key', required=True)
    parser.add_argument('--first-ip', required=True)
    parser.add_argument('--second-ip', required=True)
    args = parser.parse_args()
    for value in (args.first_ip, args.second_ip):
        try:
            address = ipaddress.IPv4Address(value)
        except ValueError:
            parser.error('provide valid player IPv4 addresses')
        if address.is_unspecified or address.is_loopback or address.is_multicast:
            parser.error('provide local unicast player interface addresses')
    if not 1 <= args.port <= 65535 or not 1 <= args.auth_port <= 65535 or args.port == args.auth_port:
        parser.error('provide distinct valid backend ports')
    if not os.environ.get('LETSGO_NEX_ACCESS_KEY'):
        parser.error('set LETSGO_NEX_ACCESS_KEY privately')
    logging.basicConfig(level=logging.WARNING)
    # Library debug logs include raw packets. Keep them disabled for credentials.
    try:
        asyncio.run(run(args, identities_from_environment()))
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
