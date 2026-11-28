"""Synthetic NEX wire tests. These do not certify game-client compatibility."""
import asyncio
import base64
import contextlib
import hashlib
import json
import logging
import secrets
import ssl
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import anyio
from anynet import util
from nintendo.nex import authentication, common, kerberos, matchmaking, notification, prudp, rmc, secure, streams
from websockets.asyncio.client import connect
from websockets.datastructures import Headers
from websockets.exceptions import ConnectionClosed, InvalidStatus

import server
from natcheck import probe_response

ROOT = Path(__file__).resolve().parents[1]
PEER = 'g250f8f00-lp1.s.n.srv.nintendo.net'


class HeaderAndNatTests(unittest.TestCase):
    def test_transport_rejects_ambiguous_and_unknown_credentials(self):
        token = secrets.token_urlsafe(32)
        identities = {1001: server.Identity('unused', hashlib.sha256(token.encode()).digest())}
        self.assertEqual(server.transport_principal(Headers({'Authorization': 'Bearer '+token}), identities), 1001)
        for headers in (Headers(), Headers({'Authorization': 'Bearer '+'x'*32}),
                        Headers([('Authorization', 'Bearer '+token), ('Authorization', 'Bearer '+token)])):
            self.assertIsNone(server.transport_principal(headers, identities))

    def test_natcheck_uses_public_big_endian_format_and_ignores_bad_length(self):
        import struct
        import socket
        probe = struct.pack('!IIII', 101, 999, 888, 777)
        reply = probe_response(probe, ('127.0.0.1', 4567), '127.0.0.2')
        self.assertEqual(struct.unpack('!IIII', reply), (101, 4567,
                         int.from_bytes(socket.inet_aton('127.0.0.1'), 'big'),
                         int.from_bytes(socket.inet_aton('127.0.0.2'), 'big')))
        self.assertIsNone(probe_response(probe[:-1], ('127.0.0.1', 4567), '127.0.0.2'))

    def test_account_envelope_does_not_substitute_identity_claims_for_a_proof(self):
        payload = base64.urlsafe_b64encode(json.dumps({'nnex': 'synthetic-proof', 'sub': 1002}).encode()).decode().rstrip('=')
        self.assertEqual(server.account_token(SimpleNamespace(token='header.'+payload+'.signature')), 'synthetic-proof')
        self.assertEqual(server.account_token(SimpleNamespace(token='not-a-token')), '')

    def test_valid_ticket_for_another_player_cannot_override_transport_identity(self):
        config = server.switch_settings('synthetic-access-key-for-test')
        server_key, session_key = secrets.token_bytes(16), secrets.token_bytes(32)
        ticket = kerberos.ServerTicket()
        ticket.timestamp, ticket.source, ticket.session_key = common.DateTime.now(), 1002, session_key
        request = streams.StreamOut(config)
        request.pid(1002)
        request.u32(1)
        request.u32(5)
        message = streams.StreamOut(config)
        message.buffer(ticket.encrypt(server_key, config))
        message.buffer(kerberos.KerberosEncryption(session_key).encrypt(request.get()))
        stream = object.__new__(server.BoundStream)
        stream._key, stream._settings = server_key, config
        stream._transport = SimpleNamespace(principal=1001)

        class Client:
            def login(self, pid, cid, key):
                self.principal = pid

            def pid(self):
                return self.principal

        with self.assertRaisesRegex(ValueError, 'transport identity'):
            stream.process_login_request(message.get(), Client())


class SocketAdapter:
    def __init__(self, websocket):
        self.websocket = websocket

    def local_address(self):
        return self.websocket.local_address[:2]

    def remote_address(self):
        return self.websocket.remote_address[:2]

    async def send(self, data):
        await self.websocket.send(data)

    async def recv(self):
        try:
            return await self.websocket.recv()
        except ConnectionClosed:
            raise anyio.EndOfStream from None


class Notifications(notification.NotificationServer):
    def __init__(self):
        super().__init__()
        self.events = []

    async def process_notification_event(self, client, event):
        self.events.append(event)


class WireTests(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name)/'state'
        subprocess.run([sys.executable, str(ROOT/'tools/provision.py'), str(cls.path)],
                       check=True, stdout=subprocess.DEVNULL)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    async def asyncSetUp(self):
        self.config = server.switch_settings('synthetic-access-key-for-test')
        self.tokens = {pid: secrets.token_urlsafe(32) for pid in server.PLAYERS}
        self.proofs = {pid: 'nx2.'+secrets.token_urlsafe(40) for pid in server.PLAYERS}
        self.identities = {pid: server.Identity(self.proofs[pid], hashlib.sha256(self.tokens[pid].encode()).digest())
                           for pid in server.PLAYERS}
        self.server_key = secrets.token_bytes(16)
        self.tls_server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls_server.load_cert_chain(self.path/'host/server.pem', self.path/'host/server.key')
        self.tls_client = ssl.create_default_context(cafile=str(self.path/'host/server.pem'))
        self.state = server.Coordinator({1001: '192.0.2.10', 1002: '198.51.100.20'})
        self.handlers = [server.SecureConnection(self.state), server.MatchMaking(self.state),
                         server.MatchMakingExt(self.state), server.MatchmakeExtension(self.state)]

    @contextlib.asynccontextmanager
    async def rpc(self, port, pid, *, creds=None, notifications=None):
        async with connect(f'wss://127.0.0.1:{port}', ssl=self.tls_client, server_hostname=PEER,
                           additional_headers={'Authorization': 'Bearer '+self.tokens[pid]},
                           compression=None, subprotocols=['NEX']) as websocket:
            async with util.create_task_group() as group:
                transport = prudp.PRUDPClientTransport(self.config, SocketAdapter(websocket), group)
                transport.start()
                client = None
                try:
                    async with transport.connect(1, credentials=creds, disconnect_timeout=.2) as client:
                        rpc = rmc.RMCClient(self.config, client)
                        async with rpc:
                            group.start_soon(rpc.start, [notifications] if notifications else [])
                            yield rpc
                finally:
                    if client is not None:
                        with anyio.CancelScope(shield=True):
                            await server.close_packet_queues(client)

    async def test_two_accounts_authenticate_and_cannot_swap_proofs(self):
        auth = server.Authentication(self.config, self.identities, self.server_key, {1001: 18080, 1002: 18081})
        async with server.endpoint(self.config, [auth], self.identities, self.tls_server, 0) as listener:
            port = listener.sockets[0].getsockname()[1]
            with anyio.fail_after(10):
                for pid in server.PLAYERS:
                    async with self.rpc(port, pid) as client:
                        info = authentication.AuthenticationInfo()
                        info.token = self.proofs[pid]
                        result = await authentication.AuthenticationClientNX(client).validate_and_request_ticket_with_custom_data(str(pid), info)
                        self.assertEqual(result.pid, pid)
                        self.assertEqual(result.connection_data.main_station['port'], 18080 if pid == 1001 else 18081)
                        ticket = kerberos.ClientTicket.decrypt(result.ticket, bytes.fromhex(result.source_key), self.config)
                        internal = kerberos.ServerTicket.decrypt(ticket.internal, self.server_key, self.config)
                        self.assertEqual(internal.source, pid)
                        with self.assertRaises(common.RMCError):
                            await authentication.AuthenticationClientNX(client).validate_and_request_ticket_with_custom_data(str(1002 if pid == 1001 else 1001), info)
                        param = authentication.ValidateAndRequestTicketParam()
                        param.username, param.data = str(pid), info
                        param.nex_version, param.client_version = 40500, 0
                        extended = await authentication.AuthenticationClientNX(client).validate_and_request_ticket_with_param(param)
                        self.assertEqual(extended.pid, pid)

    async def test_unknown_bearer_is_rejected_before_upgrade(self):
        async with server.endpoint(self.config, [], self.identities, self.tls_server, 0) as listener:
            port = listener.sockets[0].getsockname()[1]
            with self.assertRaises(InvalidStatus) as error:
                async with connect(f'wss://127.0.0.1:{port}', ssl=self.tls_client, server_hostname=PEER):
                    self.fail('missing bearer accepted')
            self.assertEqual(error.exception.response.status_code, 401)

    async def test_two_player_match_and_relay_addresses_over_prudp_lite(self):
        async with server.endpoint(self.config, self.handlers, self.identities, self.tls_server, 0,
                                   server_key=self.server_key, state=self.state) as listener:
            port = listener.sockets[0].getsockname()[1]
            events = Notifications()
            with anyio.fail_after(10):
                async with self.rpc(port, 1001, notifications=events) as first, self.rpc(port, 1002) as second:
                    station = common.StationURL(address='192.0.2.10', port=5555, PID=1001, CID=99, RVCID=123, type=1)
                    await secure.SecureConnectionClient(first).register([station])
                    other = common.StationURL(address='198.51.100.20', port=6666, PID=1002, CID=98, RVCID=124, type=1)
                    await secure.SecureConnectionClient(second).register([other])
                    param = matchmaking.AutoMatchmakeParam()
                    param.participants, param.search_criteria, param.target_gids = [], [], []
                    param.gid_for_participation_check = param.options = 0
                    param.join_message, param.num_participants = '', 1
                    param.session.game_mode, param.session.codeword = 1231, 'synthetic-link'
                    a = await matchmaking.MatchmakeExtensionClient(first).auto_matchmake_with_param_postpone(param)
                    b = await matchmaking.MatchmakeExtensionClient(second).auto_matchmake_with_param_postpone(param)
                    self.assertEqual(a.id, b.id)
                    self.assertEqual(b.num_participants, 2)
                    self.assertEqual(b.owner, 1001)
                    urls = await matchmaking.MatchMakingClient(second).get_session_urls(b.id)
                    self.assertEqual(urls[0]['address'], '198.51.100.20')
                    self.assertEqual(urls[0]['port'], 41002)
                    self.assertEqual(urls[0]['RVCID'], 123)
                    members = await matchmaking.MatchMakingClientExt(second).get_participants(b.id, True)
                    self.assertEqual(members, [1001, 1002])
                    while len(events.events) < 2:
                        await asyncio.sleep(.01)
                    self.assertEqual(events.events[-1].type, 3001)
                    self.assertEqual(events.events[-1].param2, 1002)
                    with self.assertRaises(common.RMCError):
                        await matchmaking.MatchMakingClient(second).unregister_gathering(b.id)
                    await matchmaking.MatchMakingClientExt(second).end_participation(b.id, '')
                    self.assertEqual(self.state.rooms[a.id].members, [1001])

    async def test_different_link_codes_are_isolated_and_results_are_copies(self):
        first, second = (SimpleNamespace(pid=lambda pid=pid: pid) for pid in server.PLAYERS)
        source = matchmaking.MatchmakeSession()
        source.game_mode, source.codeword = 1231, 'first'
        a = self.state.match(first, source)
        source.codeword = 'second'
        b = self.state.match(second, source)
        self.assertNotEqual(a.id, b.id)
        a.owner = 9999
        self.assertEqual(self.state.rooms[a.id].session.owner, 1001)
        with self.assertRaises(common.RMCError):
            self.state.require_room(second, a.id)
        source.codeword = 'changed'
        changed = self.state.match(first, source)
        self.assertNotEqual(changed.id, a.id)
        self.assertNotIn(a.id, self.state.rooms)
        await asyncio.gather(*self.state.tasks)


if __name__ == '__main__':
    logging.basicConfig(level=logging.CRITICAL)
    unittest.main()
