# BROM (BudgetROM) — build guide

Automated One UI **7** port for the **Galaxy A04 / A04e**, built from a donor
system image plus the device's own vendor and kernel.

| input | device | used for |
|---|---|---|
| `stock/target/a04/super.img` | A04 SM-A045F | vendor, odm (auto-extracted) |
| `stock/target/a04e/vendor.img` | A04e SM-A042F | vendor (odm is shared from A04) |
| `donor/super.img` | A05s SM-A057G (One UI 7) | system, system_ext, product |
| `patches/target/<device>/boot.img` + `vbmeta*.img` | patched | boot image + AVB (already in git) |

Each source is a **single image** — the build unpacks `super.img` (or the
a04e `vendor.img`) and extracts every partition it needs itself. `boot.img`
comes from `patches/`, not stock.

The only files kept out of git are the few above GitHub's 100 MB limit:
`patches/target/a04/vendor.img` (pinned), the two `system_ext.img` pins, and
the whole-file `SamSungCamera.apk`. Everything else is committed.

### Fetching the payload

Those four files are listed in `payload.json` and hosted on Hugging Face.
Fetch them once (or use `--fetch-payload`, which downloads, SHA-256-verifies,
and extracts them into `patches/`):

```bash
./run.sh --fetch-payload          # or: python3 tools/fetch_payload.py
```

The build still runs without them (it warns and falls back to freshly-built
vendor/system_ext and the donor camera), but for a byte-identical 1.6 you want
the payload. Re-upload after changing the files:

```bash
bin/hf-venv/bin/python tools/upload_payload.py     # needs $HF_TOKEN
```

### Signing key

Member-patched APKs (SecSettings, SamSungCamera, TouchWizHome) are re-signed
with the project dev key at `keys/portsettings.keystore` (alias `ps`, password
`android`). To use your own key, export the overrides — no source edit needed:

```bash
export BROM_KEYSTORE=/path/to/my.keystore
export BROM_KEYSTORE_ALIAS=myalias
export BROM_KEYSTORE_PASS=mypass
```

Version, name and maintainer come from **`config.json`** (see
[`docs/VERSIONING.md`](VERSIONING.md)).

---

## 1. Requirements

Linux x86_64 with:

- `python3` (3.9+)
- `fakeroot`
- `mkfs.erofs` (erofs-utils, **1.7+**)
- `sed`, `patch`, `tar` (zstd), `zip`, `curl`
- `zipalign` + `apksigner` (re-signing the member-patched APKs)
- `keytool` (only for the `--resign` full re-sign mode)
- `imgkit` — bundled in `bin/imgkit` (no download needed)
- optional: `docker` (only when a stock `vendor.img` is F2FS — see §5)

The `bin/venv` is local-only: Python venvs aren't portable. `bin/bootstrap.sh`
recreates it; the build scripts use only the standard library, so nothing needs
installing.

---

## 2. Folder layout

```
BROM/
├── config.json             # version / version_name / maintainer
├── build.py                # orchestrator + CLI
├── run.sh                  # launcher (uses bin/venv when present)
├── cleanup.py              # delete tmp/ and report freed space
├── stock/target/<device>/  # A04/A04e stock images (NOT in git)
├── donor/super.img         # A05s One UI 7 donor (NOT in git)
├── patches/target/<device>/# the port recipe
│   ├── config/             # fs_config + file_contexts metadata
│   ├── files/              # files copied verbatim over the port tree
│   ├── edits/              # .patch / .sed text edits
│   ├── zip/                # per-archive (APK/jar) member patches
│   ├── tree_deletions.txt  # exact paths to remove
│   ├── deletions_glob.txt  # glob patterns to remove
│   ├── boot.img            # target boot image
│   ├── vbmeta.img          # patched AVB (flags 3)
│   ├── vbmeta_system.img   # patched AVB (flags 3)
│   ├── vendor.img          # optional pinned vendor image
│   ├── system_ext.img      # optional pinned system_ext image
│   └── up_param.img        # optional custom boot logo
├── tools/
│   ├── build_images.py     # EROFS image builder (run under fakeroot)
│   ├── apply_patches.py    # patch engine
│   ├── resign.py           # full re-sign
│   ├── installer/          # recovery ZIP template
│   └── upload*.py / publish.py  # OTA upload + manifest
├── docs/
├── out/target/<device>/    # build results (NOT in git)
└── tmp/target/<device>/    # scratch (NOT in git, safe to delete)
```

---

## 3. Build

```bash
cd /home/qoij/BROM
./run.sh --device-a04  --zip    # A04 only, with flashable zip
./run.sh --device-a04e --zip    # A04e only
./run.sh --all-devices --zip    # both
```

`run.sh` uses `bin/venv` when present, otherwise system `python3`. With no
device flag the build defaults to **A04**.

### Full pipeline

`build.py` runs, in order:

1. **check inputs** — stock/donor/patched images must be present
2. **unpack** — `imgkit` unpacks `donor/super.img` and the stock super/vendor
   into filesystem trees (`tmp/target/<device>/`)
3. **compose** — donor `system`/`system_ext`/`product` + stock `vendor`/`odm`
   + `patches/config` → `tmp/target/<device>/port`
4. **patch** — `tools/apply_patches.py`: rsync `files/`, apply `edits/`
   (`.sed`/`.patch`), remove `tree_deletions.txt` / `deletions_glob.txt`,
   and rewrite archives in `zip/` (re-signing where the `sign` marker is set)
5. *(optional)* **re-sign** — `tools/resign.py` re-signs every APK with the
   platform key (`--resign`)
6. **tweaks** — device identity props, debloat/cleanup boot services,
   `persist.sys.brom.spoof`
7. **stamp** — writes `ro.brom.version` / `version_name` / `maintainer` /
   `device` / `date` from `config.json`
8. **verify** — sanity checks the composed tree
9. **build images** — `fakeroot tools/build_images.py` writes legacy-LZ4 EROFS
   images with correct fs_config + SELinux contexts
10. **checksums** — `md5sums.txt`
11. *(optional)* **zip** — assembles the TWRP-flashable `BROM_v<VERSION>_<device>.zip`

### Every CLI option

| option | effect |
|---|---|
| `--device-a04` | build for Galaxy A04 (default when no device flag is given) |
| `--device-a04e` | build for Galaxy A04e |
| `--all-devices` | build both targets in one run |
| `--zip` | also build the flashable zip |
| `--rebuild` | skip unpack/compose/patch — rebuild images from the existing `port` tree |
| `--resign` | re-sign **all** APKs with the platform key (full re-sign mode) |
| `--skip-unpack` | reuse the already-unpacked trees in `tmp/` |
| `--clean` | wipe `tmp/target/<device>/` before building |
| `--force-unpack` | re-unpack stock/donor images even if the trees exist |

Device flags combine: `--device-a04 --device-a04e` is the same as
`--all-devices`. `--rebuild` requires a prior full build (it dies if
`tmp/target/<device>/port/system` is missing).

Useful combinations:

```bash
./run.sh --device-a04e --zip            # first build of the A04e
./run.sh --all-devices --rebuild --zip  # fast re-image + re-zip
./run.sh --device-a04 --clean --zip     # clean rebuild from scratch
./run.sh --device-a04 --resign --zip    # full re-sign build
./run.sh --device-a04 --skip-unpack --zip  # skip the unpack stage
```

Typical times: unpack 2–4 min, compose 1–2 min, image build 4–8 min.

---

## 4. Output

`out/target/<device>/`:

```
images/{system,system_ext,product,vendor,odm}.img
boot.img
vbmeta.img  vbmeta_system.img
md5sums.txt
BROM_v<VERSION>_<device>.zip     # with --zip
```

---

## 5. Flashing

Never flash `super` as a whole. Flash the partitions individually from
**fastbootd**, or use the generated ZIP in TWRP:

```bash
adb reboot fastboot
fastboot flash system     out/target/a04/images/system.img
fastboot flash vendor     out/target/a04/images/vendor.img
fastboot flash product    out/target/a04/images/product.img
fastboot flash system_ext out/target/a04/images/system_ext.img
fastboot flash odm        out/target/a04/images/odm.img
fastboot flash boot       out/target/a04/boot.img
fastboot flash vbmeta        out/target/a04/vbmeta.img
fastboot flash vbmeta_system out/target/a04/vbmeta_system.img
fastboot reboot
```

Then `Wipe → Format Data` on first install of a new Android version.
Never run `fastboot -w`.

> A04e stock `vendor.img` is F2FS and is extracted through a one-shot
> `docker` loop-mount (`ubuntu:16.04`). That's the only step that needs Docker;
> everything else is pure `imgkit`.

---

## 6. What the port patches

The recipe in `patches/` covers every change needed to boot on the A04:

- device identity retargeted to `a04` / `SM-A045F` / `a04xx`
- A04 framework, media, VNDK and permission files merged into the donor system
- donor Qualcomm HAL/VINTF entries removed, A04 MediaTek matrix kept
- A04 `vendor` + `odm` contracts (MT6765 hardware)
- kernel: patched `boot.img` (4.19.191) whose ramdisk fstab mounts
  system/system_ext/product/vendor/odm as `erofs,first_stage_mount`
- AVB: patched `vbmeta` + `vbmeta_system` (flags 3: hashtree and
  verification disabled) — without these the unsigned images never mount
- USB: vendor `init.mt6765.usb.rc` configfs fixes (MTP/ADB)
- storage: `vold` patched to mount the SD card as vfat
- graphics: `libgui.so` QTI extension bypass (boot animation, SetupWizard, camera)
- camera: `SamsungCamera.apk` density/encoder fixes (720p video, photos)
- media codecs: AVC encoder configuration
- SELinux: enforcing, extra policy in `plat_sepolicy.cil`
- Galaxy AI: apps + native libs + the midas stub
- debloat, credit markers, and BROM properties (stamped from `config.json`)

Regenerate the `files/` patch set after changing a ported file:

```bash
python3 tools/make_overlay.py /path/to/known-good/tree
```

See [`docs/PATCHES.md`](PATCHES.md) for the full patch-system rules
(especially the shared-UID signing constraint).

---

## 7. Changing version / maintainer

Edit **`config.json`**, then follow the release flow in
[`docs/VERSIONING.md`](VERSIONING.md). No edit to `build.py` is required.

---

## 8. Updating the donor (new A05s firmware)

1. Replace `donor/super.img`.
2. `./run.sh --all-devices --clean --zip`.
3. If the new firmware changed framework/media files that the port had
   customised, regenerate `files/` (step 6) from a verified tree.

---

## 9. Troubleshooting

- `Run this builder under fakeroot` — always invoke through `build.py` (it wraps
  `build_images.py` in `fakeroot`).
- `missing input files` — re-populate `stock/` and `donor/` (the patched
  `boot.img`/`vbmeta*.img` and all APK/jar patches are already in git).
- `images exceed A04 super group` — the donor grew past the A04 super group
  limit; trim apps or raise `GROUP_LIMIT` in `tools/build_images.py`.
- `imgkit not found` — fix `IMGKIT` in `build.py`.
- `--rebuild needs an existing port` — run a full build first.
- Reproducible from scratch: `./run.sh --all-devices --clean --force-unpack --zip`.

---

## 10. OTA updater (Settings > Software update)

The BROM updater lives in `SecSettings`:

- `classes6.dex` — `BromUpdatesPage` (glow screen), `BromUpdateDetailsView`
  (changelog + progress), `BromUpdaterWindow` (window flags).
- `classes5.dex` — BROM Settings.
- `assets/brom/updater.webp` — transparent glow art.
- `res/xml/sec_top_level_settings.xml` — points `top_level_software_update`
  at `com.android.settings.brom.BromUpdatesFragment`.

These members are stored in
`patches/target/<device>/zip/system/system/priv-app/SecSettings/SecSettings.apk/members/`.
`--rebuild` does **not** re-apply patches, so after changing the Java sources
also update the port tree's `SecSettings.apk` (replace members,
`zipalign -p -f 4`, `apksigner sign` with the portsettings key).

The updater reads `latest.json` from the `brom-ota` repo, picks the entry for
`ro.brom.device`, compares `ro.brom.version`, downloads with `DownloadManager`,
verifies SHA-256, and offers "Restart and install" (reboot to recovery).

### Release flow

> Full walkthrough: [`docs/VERSIONING.md`](VERSIONING.md).

1. Bump `version` in `config.json`.
2. Write `ota/notes/<device>/<version>.md` (`## What's new`,
   `## Bugs that have been fixed`).
3. `./run.sh --all-devices --clean --zip`
4. `bin/hf-venv/bin/python tools/upload_hf.py --version <v> --publish`
5. Push `ota/latest.json` to the `brom-ota` repo.
