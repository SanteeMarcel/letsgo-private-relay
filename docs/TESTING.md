# Invite-only test procedure

The source repository is public; this procedure still describes an invite-only session with one trusted tester. Do not run it as an open server. Each participant must complete [client preparation](CLIENT.md), build this repository, use their own game materials and a backed-up copy of their own save, and use a trusted local network. Never send Nintendo/Nextendo account credentials, your host private key, the NEX access key, or game files to a tester. The game-specific key is needed by the host only; supply it privately with `LETSGO_NEX_ACCESS_KEY` by a method appropriate to your environment. Do not place it in repository files, logs, issue reports or chat.

Activate the pinned Python virtual environment from `README.md` in every terminal running these commands. The current backend has synthetic validation only; repeat the game trade after removing Nextendo. See `DEPENDENCY_MIGRATION.md`.

## 1. Host: make identities

From the source checkout root, choose a **new** private path outside this checkout. Its parent must already exist. The provisioner refuses to overwrite an existing state directory.

```sh
python3 tools/provision.py "$HOME/letsgo-test-state"
```

The resulting `host/`, `player-1001/` and `player-1002/` directories are mode 700 and private files mode 600. The host keeps all three. Securely transfer **only** the contents of `player-1002/` to the invited tester through an authenticated encrypted channel, and verify the host backend certificate fingerprint through a separate trusted channel. That folder contains the tester's local private key and bearer credentials; it must remain private. The host certificate private key never belongs in the tester's folder. The host can print the fingerprint with `openssl x509 -in "$HOME/letsgo-test-state/host/server.pem" -noout -fingerprint -sha256`; the tester compares it with `openssl x509 -in /path/to/player-1002/backend-ca.pem -noout -fingerprint -sha256`. Do not proceed if they differ. On the tester's Mac preserve file permissions and ownership:

```sh
chmod 700 /path/to/player-1002
chmod 600 /path/to/player-1002/*
```

Synthetic accounts expire after seven days and the certificates after 30 days. There is no live revocation: stop the service and create a new state directory to replace credentials. A participant who knows a token can authenticate as that participant while the host is running.

## 2. Host: start services and tunnels

Each participant runs `ipconfig getifaddr en0` on their Mac and shares the resulting **local** address with the host through the private channel. If the active interface is not en0, obtain the IPv4 address of the actual interface. The adapter must bind that exact address; if it changes restart the host and clients with the new values.

After the operator privately sets `LETSGO_NEX_ACCESS_KEY`, run this in Terminal 1 from the checkout root, replacing the documentation addresses:

```sh
python3 tools/host.py --state "$HOME/letsgo-test-state" --first-ip 192.0.2.10 --second-ip 198.51.100.20
```

Leave it running. On the host, configure ngrok with your own account separately. In Terminal 2 run from the checkout root:

```sh
ngrok start letsgo-auth letsgo-game letsgo-relay \
  --config "$HOME/Library/Application Support/ngrok/ngrok.yml" \
  --config tools/ngrok-tunnels.yml
```

The three random public TCP endpoints forward to the host's local auth, game and relay ports. Once ngrok is running, in Terminal 3 obtain endpoint arguments:

```sh
python3 tools/ngrok-client-command.py
```

Share those temporary arguments privately with the tester. Endpoint addresses are not credentials and are not a substitute for authentication. They may change after ngrok restarts. Ngrok account limits and fees may apply.

## 3. Both participants: launch the client

From the repository root, each participant fills in their own paths and local IP. All paths must already exist. The user's own runtime directory, temp directory and copied save must be separate from the original save. Quote paths with spaces.

The **host player** uses `player-1001` and local service endpoints as follows:

```sh
python3 tools/client.py \
  --credentials "$HOME/letsgo-test-state/player-1001" --local-ip 192.0.2.10 \
  --auth-host 127.0.0.1 --auth-port 28443 \
  --game-host 127.0.0.1 --game-port 28080 \
  --relay-host 127.0.0.1 --relay-port 29000 \
  --dmhost /path/to/patched/dmhost --program /path/to/own/generated/program \
  --romfs /path/to/own/RomFS.img --fonts /path/to/own/fonts \
  --shader-cache /path/to/own/shader-cache --shader-map /path/to/own/shader_map.tsv \
  --run-root /path/to/isolated/run --save /path/to/isolated/save --temp /path/to/isolated/temp
```

The **tester** runs the same command with `--credentials /path/to/player-1002`, their own `--local-ip` and their own paths. Replace all six host and port arguments with those printed by the host's `ngrok-client-command.py`. The tester does not need an ngrok account. Do not use the documentation IP addresses as real settings.

Both players select **Communicate → Play with Others → Faraway player → Link Trade** and the same three-picture link code. Exchange disposable test Pokémon. Confirm the resulting lists and exit. Keep detailed logs and screenshots private: they may contain addresses, account metadata, or game content.

Stop both client processes, then Ctrl-C the host and ngrok processes. This closes the public endpoints. Back up or remove the generated state securely as appropriate; the host's and tester's credentials remain private and should be replaced before inviting a different tester. If services cannot bind, close an earlier session and retry. Never upload logs, saves or state directories to GitHub.
