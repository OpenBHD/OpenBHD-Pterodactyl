# Contributing

## Pick an issue

Check [open issues](https://github.com/OpenBHD/OpenBHD-Pterodactyl/issues) and [pull requests](https://github.com/OpenBHD/OpenBHD-Pterodactyl/pulls) for related work. Comment on the issue before starting so others can coordinate. If nothing matches, [open a report](https://github.com/OpenBHD/OpenBHD-Pterodactyl/issues/new/choose). Report security problems privately through [security advisories](https://github.com/OpenBHD/OpenBHD-Pterodactyl/security/advisories/new).

## Submit a change

1. Create a branch from the latest `master` in your fork. Include the issue number in the branch name.
2. Keep the change focused. Record the panel and Wings versions, architecture, image tag and server mode where relevant.
3. Open a pull request against `master`. Include the checks you ran and anything you could not verify. Use `Closes #123` for a complete fix or `Refs #123` for partial progress. Replace 123 with the issue number.

## Project checks

Use a short conventional commit message. Keep the egg, its defaults and the adapter in sync. Describe the mode, architecture and test outcome in the pull request.

Run the offline checks and build a local image.

```sh
python3 -B tests/check.py
podman build -t localhost/openbhd-egg:qa .
RUNTIME=podman sh tests/smoke.sh localhost/openbhd-egg:qa
```

For an integration test, build the matching [server QA peer](https://github.com/OpenBHD/OpenBHD-Server/tree/master/host) with `BUILD_PEER=1`. Run the following as a non-root user with Podman and your own game files.

```sh
python3 -B tests/live.py "$GAME_DIR" ../OpenBHD-Server/dist/bot-peer localhost/openbhd-egg:qa
```

The test installs twice, mounts game data read-only, assigns a loopback port, checks console commands and bans, then plays a bot duel. It simulates the Wings environment. For panel changes, also import the JSON on a test node, verify startup detection, use the console and stop the server from the panel.

When updating the server, verify the engine commit in its Dockerfile. Pin both public source archives to full commit IDs and update their SHA-256 checksums. Keep runtime code outside the upload directory. Review all new image layers for unintended files.

Never submit game files, logs containing addresses, credentials or private server state.
