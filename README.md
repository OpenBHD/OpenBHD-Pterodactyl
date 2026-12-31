# OpenBHD for Pterodactyl

[Download the egg](https://raw.githubusercontent.com/OpenBHD/OpenBHD-Pterodactyl/master/egg-openbhd.json) · [Server commands](https://github.com/OpenBHD/OpenBHD-Server/blob/master/ADMIN.md) · [OpenBHD client](https://github.com/OpenBHD/OpenBHD)

Run the native [OpenBHD dedicated server](https://github.com/OpenBHD/OpenBHD-Server) on a Linux Wings node. The egg uses one TCP allocation and the panel console. You provide the game files.

| Mode | Total slots | Example map |
| --- | --- | --- |
| Campaign co-op | 2 to 4 | `BH01` |
| Deathmatch | 2 to 32 | `DMM_01H` |
| Team deathmatch | 4 to 32, even numbers | `TDMM_01A` |

**Use a private network or VPN.** Game traffic is unauthenticated and unencrypted. Restrict the allocation at the firewall. Original retail clients cannot join.

## Install

1. In the admin panel under **Nests**, create a custom nest. Choose **Import Egg** and upload `egg-openbhd.json` to that nest.
2. Create an OpenBHD server. Assign one private TCP port above 1023. Keep the startup command `openbhd` and turn off automatic startup after installation.
3. Upload the archives from your own installation over SFTP. Put them directly in `game/` and preserve the filename case.

   ```text
   game/
     _FILES.PFF
     localres.pff
     med.pff
     resource.pff
     EXP1.PFF
   ```

   `EXP1.PFF` is for Team Sabre. Use matching game content on every client. Keep the server files and backups private.
4. For a solo test, leave **Total slots** at 2 and set **Bot slots** to 1. Start the server and wait for `Listening on 0.0.0.0:` followed by your port.
5. Connect with a matching x64 OpenBHD build. Replace the example game folder, node address and port.

   ```bat
   BHD64.exe --join "C:\Games\Delta Force Black Hawk Down" 192.168.1.50 17480
   ```

The default image is `ghcr.io/openbhd/openbhd-pterodactyl:dev`. If Wings cannot pull it, use the local build below. Do not enter registry credentials as egg variables.

## Run a server

Slots include bots. Leave at least one slot for a person. A round waits for every human slot to connect. A disconnect can end the session. Avoid TCP health probes on the game port.

Use the **Startup** tab for persistent settings. The first code in a rotation takes precedence over the opening map. For example, use `BH01,BH02,BH03` for campaign co-op. Enable revives only in co-op. Put trusted mission packs under `mods/`, such as `mods/example/ccbh01.bms`, then select the folder name.

| Console command | Effect |
| --- | --- |
| `help` | List available commands |
| `status` | Show the current map, slots, scores and tick rate |
| `maps` | List map codes for this mode |
| `inspect 2` | Show player two's state |
| `freeze 2` and `unfreeze 2` | Suspend or restore player input |
| `schedule 10 restart` | Restart the lobby in ten minutes |
| `next` | Start the next map in the rotation |
| `stop` | Save the round report and shut down |

Only grant console access to trusted administrators. Live settings reset when the container restarts. The controller keeps bans in `state/bans.txt` and recent rounds in `state/rounds.json`. Back up these files before updating. Reinstallation preserves uploads.

## Build on the node

Clone this repository on the Wings node and run the following from its root, outside any server data directory.

```sh
docker build -t openbhd-egg:local .
sh tests/smoke.sh openbhd-egg:local
```

Add `~openbhd-egg:local` to the egg's Docker images and select it for the server. The tilde tells Wings to use a [local image](https://docs.pterodactyl.io/v2/guides/egg-creation/creating-custom-image). Build it on each participating node.

The image uses a non-root account and accepts Wings' numeric UID. It reads the [primary port and variables](https://docs.pterodactyl.io/v1/guides/egg-creation/egg-variables) directly. It never passes the startup field to a shell. The game host applies Landlock and seccomp when supported.

## Verify a published build

The CI workflow builds Linux AMD64 and ARM64 images, scans both and attests the image index and egg file. Use the image digest from the successful publishing job to pin a deployment. Replace `DIGEST` with the full `sha256:` value.

```sh
gh attestation verify egg-openbhd.json --repo OpenBHD/OpenBHD-Pterodactyl
gh attestation verify oci://ghcr.io/openbhd/openbhd-pterodactyl@DIGEST --repo OpenBHD/OpenBHD-Pterodactyl
```

## Project

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

This independent project includes no NovaLogic game data. Obtain the game separately and use only files you are authorized to host. The MIT license covers this integration. Game assets and trademarks remain with their owners.

GPT 6.3 Astra and other models assisted development and testing.
