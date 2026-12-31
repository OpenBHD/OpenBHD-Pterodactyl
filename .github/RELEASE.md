## Pterodactyl egg

Import `egg-openbhd.json` into a custom nest. Use a private TCP allocation and provide your own game files. The associated image supports AMD64 and ARM64 Linux servers.

### Before starting

Keep automatic startup disabled until the archives and permissions are in place. Back up persistent state when updating an existing node. A local image build is available if the registry requires authentication.

[Wings setup and local build](https://github.com/OpenBHD/OpenBHD-Pterodactyl#readme)

### Verify the download

Compare the package with `SHA256SUMS`. To verify its GitHub provenance, replace `FILE` with the downloaded filename.

```sh
gh attestation verify FILE --repo OpenBHD/OpenBHD-Pterodactyl
```
