# First outside tester: preparation and invitation

## Host checklist

1. Review the outstanding licensing and provenance questions in `LICENSING_AND_PROVENANCE.md` when planning the test or further distribution. The source repository is public; that visibility and a free service do not change the license terms or complete the provenance review.
2. Find one trusted volunteer who has an Apple Silicon Mac, the required macOS/Xcode environment, their own authorized Let’s Go, Eevee! 1.0.2 game material, and a disposable copy of their own save. Do not ask them to send game files, account credentials, system keys, firmware, SDK files, or saves.
3. Use the public repository for source and test instructions. Agree on a private authenticated channel for sharing `player-1002` credentials and session details. Agree on a separate channel to verify the SHA-256 fingerprint of the backend certificate. Do not post endpoints or credentials publicly.
4. Both participants install and activate the pinned Python environment from `README.md`; each separately builds the patched client and prepares their own game inputs. Follow `CLIENT.md` and `TESTING.md`. The replacement backend has not been retested with actual game clients, and the client build procedure has not yet been reproduced by an independent tester; expect to troubleshoot it together without exchanging proprietary files.
5. Generate a fresh state directory. Confirm only `player-1002` goes to the tester, its file permissions remain private, and its `backend-ca.pem` fingerprint matches the host certificate via the separate channel. The host keeps the backend private key, the first player's bundle, and the game-specific NEX access key.
6. The tester shares only their local interface IPv4 address through the private channel. The host starts the services and the three temporary ngrok endpoints, then shares their current endpoint arguments privately. Both launch isolated clients and use the same three-picture trade code.
7. Record the result: client version and macOS version, whether authentication, matchmaking, trade confirmation and post-trade inventories succeeded, and any error code. Do not publish raw logs, screenshots or private addresses without reviewing them.
8. Stop both clients, ngrok, the broker and backend. Re-provision before a different tester; removing or replacing a token in the running setup is not a supported live-revocation mechanism.

## Invitation draft

> I'm looking for one trusted Apple Silicon tester for a private experiment with a self-hosted Pokémon: Let's Go, Eevee! trade backend and relay. A trade between my own Macs worked with an earlier backend. The replacement backend, independent client build and trade still need verification.
>
> You would need your own authorized game materials, a compatible Mac and development environment, and a backed-up disposable save. The setup is technical and experimental, and there is a risk of losing or corrupting test-save data. I won't ask for your game files, keys, account credentials, or save. If you're interested, we can coordinate privately once the licensing and provenance questions are resolved.
