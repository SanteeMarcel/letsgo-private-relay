# Client preparation

The client needs an Apple Silicon Mac and a user's own authorized Let’s Go, Eevee! 1.0.2 material and compatible generated build. The historical successful trade used an NX-Port-Studio-based host with the removed backend. The public replacement backend has not been retested with actual game clients, and a clean third-party client build has not yet been validated. This repository does not include the game, keys, firmware, Nintendo SDK, profile, generated executable, shader cache, or save.

The included patch was produced against NX-Port-Studio commit `d0d59e373a1d19da6d50a154f03fa66e95575a19`; use a clean checkout of that exact revision and verify the patch before applying:

```sh
git clone https://github.com/RobiiAragon/NX-Port-Studio.git
cd NX-Port-Studio
git checkout d0d59e373a1d19da6d50a154f03fa66e95575a19
git apply --check /path/to/letsgo-relay/client/nx-port-studio-local-test.patch
git apply /path/to/letsgo-relay/client/nx-port-studio-local-test.patch
```

Follow that project's build and game preparation instructions to build the patched host and generate the game's executable, RomFS, fonts, shader cache, and shader map from your own authorized inputs. Those steps depend on the upstream project and local game; they have not been reproduced from scratch by an outside player. A simple nxnative binary without these changes is not sufficient.

Create a separate runtime directory, temp directory, and **copy** of your own save, and keep a backup outside that directory. Never use another player's save, keys, credentials, or generated game files. Identify the following paths for `tools/client.py`: `--dmhost`, `--program`, `--romfs`, `--fonts`, `--shader-cache`, `--shader-map`, `--run-root`, `--save`, and `--temp`. Every path must exist before launch. See [TESTING.md](TESTING.md) for the complete command.

The patch includes an opt-in local test account, exact route configuration and local NAT alias handling. It changes only the isolated host when the corresponding environment variables are set. Treat it as experimental. Public availability does not resolve its documented provenance questions; review those questions and the included upstream license when using or redistributing the patch.
