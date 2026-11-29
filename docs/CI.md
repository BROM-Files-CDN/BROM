# CI (GitHub Actions) builder

`.github/workflows/build.yml` builds the ROM automatically. Trigger it from the
Actions tab with **Run workflow**, picking the device and whether to publish.

## Requirements

- **Disk**: a full build peaks at ~45 GB (two ~7-8 GB supers + unpacked trees
  + composed port + images + zip). The free GitHub runner is too small, so run
  it on a **self-hosted runner** or a **larger runner**:

  ```yaml
  # .github/workflows/build.yml
  runs-on: [self-hosted, linux, x64]     # your own machine
  # or a paid larger runner:
  runs-on: ubuntu-22.04-16core
  ```

- **Secrets** (repo → Settings → Secrets and variables → Actions):
  - `DONOR_SUPER_URL` — public URL of the A05s `super.img`
  - `STOCK_A04_SUPER_URL` — public URL of the A04 `super.img`
  - `STOCK_A04E_VENDOR_URL` — public URL of the A04e `vendor.img` (a04e builds only)
  - `HF_TOKEN` — Hugging Face write token (only if `publish` is on)

## What it does

1. frees disk, installs `fakeroot`, `zstd`, `zip`, `curl`, JDK, and the Android
   build-tools (`apksigner` + `zipalign`).
2. downloads the firmware supers from the secret URLs.
3. runs `./run.sh --device-<choice> --zip`.
4. uploads the `BROM_v*.zip` as a build artifact, and optionally publishes to
   Hugging Face with `tools/upload_hf.py`.

## Caveats

- `mkfs.erofs` is **not** installed from apt on purpose: apt ships 1.8+ which
  refuses the legacy `!lz4_0padding` layout the 4.19 kernel needs. The build
  falls back to the bundled `bin/mkfs.erofs`.
- `imgkit` and `lpmake` are Linux x86_64 binaries and must match the runner
  architecture (they are dynamically linked against glibc — fine on Ubuntu).
- The firmware URLs are large (~7-8 GB each); a self-hosted runner on a fast
  connection is strongly recommended over downloading them repeatedly on CI.
