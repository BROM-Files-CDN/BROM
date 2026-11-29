# BROM (BudgetROM) — build guide

Automated One UI 7 port for the **Galaxy A04 (SM-A045F)** built from two stock
firmwares:

| input | device | used for |
|---|---|---|
| `stock/super.img` + `stock/boot.img` | A04 SM-A045F (Android 14/15 firmware) | vendor, odm, build metadata, kernel |
| `donor/super.img` | A05s SM-A057G (One UI 7 / Android 15) | system, system_ext, product |

Only those three files are required. Everything else (partition images, zip,
checksums) is generated.

---

## 1. Requirements

Linux x86_64 with:

- `python3` (3.9+)
- `fakeroot`
- `mkfs.erofs` (erofs-utils, **1.7+**)
- `lz4`, `tar` with zstd support, `zip`
- `imgkit` — bundled in `bin/imgkit` (no download needed); `build.py`
  uses it automatically

---

## 2. Folder layout

```
BROM/
├── stock/                  # A04 inputs
│   ├── super.img
│   └── boot.img
├── donor/                  # A05s input
│   └── super.img
├── patches/                # the port recipe
│   ├── config/             # fs_config + file_contexts metadata
│   ├── overlay.tar.zst     # files added/modified by the port
│   ├── overlay_deletions.txt
│   └── overlay_manifest.txt
├── tools/
│   ├── build_images.py     # EROFS image builder
│   ├── make_overlay.py     # regenerate the port patch set
│   └── installer/          # recovery ZIP template
├── docs/BUILD.md           # this file
├── archive/                # known-good releases (never touched by the build)
├── out/                    # results
├── tmp/                    # scratch (safe to delete)
├── build.py
└── cleanup.py
```

---

## 3. Build

```bash
cd /home/qoij/BROM
./run.sh            # images only
./run.sh --zip      # images + flashable zip
```

`run.sh` uses `bin/venv` when present, otherwise system `python3`. The tools
(`imgkit`, `lpmake`, `mkfs.erofs`, `magiskboot`, …) are bundled in `bin/`, so
no tool paths need to be configured. Requirements that cannot be bundled:
`fakeroot`, `tar` with zstd, `zip`.

> The `bin/venv` is local-only: Python virtual environments are not portable
> between machines/Python builds. `bin/bootstrap.sh` recreates it; the build
> scripts use only the standard library, so no packages are installed.

`build.py` performs, in order:

1. **unpack** `stock/super.img` and `donor/super.img` with `imgkit`
   (super → partition images → filesystem trees)
2. **compose** the port tree: donor `system`, `system_ext`, `product` +
   stock `vendor`, `odm` + `patches/config`
3. **patch** — extract `patches/overlay.tar.zst` and apply
   `patches/overlay_deletions.txt`
4. **tweaks** — enforce credits, debloat service, build properties
5. **build images** — `fakeroot tools/build_images.py` writes legacy-LZ4 EROFS
   images with the correct fs_config and SELinux contexts
6. **output** — `out/images/*.img`, `out/boot.img`, `out/md5sums.txt`
   (and `out/BROM_v1.2.zip` with `--zip`)

Useful flags:

```bash
python3 build.py --skip-unpack     # reuse tmp/ trees (fast rebuilds)
python3 build.py --rebuild         # only re-make images from tmp/port (fastest)
python3 build.py --force-unpack    # re-unpack the super images
python3 build.py --clean           # wipe tmp/ first
python3 cleanup.py                 # delete tmp/ and report freed space
```

Typical times: unpack 2–4 min, compose 1–2 min, image build 4–8 min.

---

## 4. Flashing

Never flash `super` as a whole. Flash the partitions individually from
**fastbootd** (or use the generated ZIP in TWRP):

```bash
adb reboot fastboot
fastboot flash system   out/images/system.img
fastboot flash vendor   out/images/vendor.img
fastboot flash product  out/images/product.img
fastboot flash system_ext out/images/system_ext.img
fastboot flash odm      out/images/odm.img
fastboot flash boot     out/boot.img
fastboot flash vbmeta        out/vbmeta.img
fastboot flash vbmeta_system out/vbmeta_system.img
fastboot reboot
```

Then `Wipe → Format Data` on first install of a new Android version.
Never run `fastboot -w`.

---

## 5. What the port patches

The recipe in `patches/` covers every change needed to boot on the A04:

- device identity retargeted to `a04` / `SM-A045F` / `a04xx`
- A04 framework, media, VNDK and permission files merged into the donor system
- donor Qualcomm HAL/VINTF entries removed, A04 MediaTek matrix kept
- A04 `vendor` + `odm` contracts (MT6765 hardware)
- kernel: port `boot.img` (4.19.191) whose ramdisk fstab mounts
  system/system_ext/product/vendor/odm as `erofs,first_stage_mount`
- AVB: patched `vbmeta` + `vbmeta_system` (flags 3: hashtree and
  verification disabled) — without these the unsigned images never mount
- USB: vendor `init.mt6765.usb.rc` configfs fixes (MTP/ADB)
- storage: `vold` patched to mount the SD card as vfat
- graphics: `libgui.so` QTI extension bypass (fixes boot animation, SetupWizard,
  camera preview)
- camera: `SamsungCamera.apk` density/encoder fixes (720p video, photos)
- media codecs: AVC encoder configuration
- SELinux: enforcing, extra policy in `plat_sepolicy.cil`
- Galaxy AI: apps + native libs + the midas stub
- debloat, credit markers (`qoij was here`) and BROM properties

Regenerate the patch set after changing a ported file:

```bash
# point the script at the tree you consider correct
python3 tools/make_overlay.py /path/to/known-good/tree
```

---

## 6. Updating the donor (new A05s firmware)

1. Replace `donor/super.img`.
2. `python3 build.py --clean`
3. If the new firmware changed framework/media files that the port had
   customised, regenerate the overlay (step 5) from a tree you have verified.

---

## 7. Troubleshooting

- `Run this builder under fakeroot` — always invoke through `build.py`, or use
  `fakeroot python3 tools/build_images.py …`.
- `images exceed A04 super group` — the donor grew; trim apps or re-check the
  group limit for your device.
- `imgkit not found` — fix `IMGKIT` in `build.py`.
- Build is reproducible from scratch: `python3 build.py --clean --force-unpack`.

---

## 8. OTA updater (Settings > Software update)

The BROM updater lives in `SecSettings`:

- `classes6.dex` — `BromUpdatesPage` (glow screen), `BromUpdateDetailsView`
  (changelog + progress), `BromUpdaterWindow` (window flags).
- `classes5.dex` — BROM Settings (unchanged by OTA work).
- `assets/brom/updater.webp` — transparent glow art.
- `res/xml/sec_top_level_settings.xml` — points `top_level_software_update`
  at `com.android.settings.brom.BromUpdatesFragment`.

These members are stored in
`patches/target/<device>/zip/system/system/priv-app/SecSettings/SecSettings.apk/members/`.
`--rebuild` does **not** re-apply patches, so after changing the Java sources
also update `tmp/target/<device>/port/.../SecSettings.apk` (replace members,
`zipalign -p -f 4`, `apksigner sign` with the portsettings key).

### Release flow

> Full walkthrough with examples: [`docs/VERSIONING.md`](VERSIONING.md).

1. Bump `version` (and `version_name` / `maintainer`) in `config.json`.
2. Write the changelog: `ota/notes/<device>/<version>.md`
   (`## What's new` and `## Bugs that have been fixed`, `- item` bullets).
   The first paragraph becomes the subtitle under the version title.
3. `bash run.sh --all-devices --rebuild --zip`
4. Upload both ZIPs to pixeldrain and put the links in `ota/links.json`.
5. `python3 tools/publish.py --version <version>` — reads pixeldrain's API for
   `size` and `sha256`, writes `ota/latest.json` with per-device `notes_url`.
6. Commit `latest.json` + `notes/` to the `brom-ota` repo.

The app reads `latest.json` from
`raw.githubusercontent.com/qoij69/brom-ota/refs/heads/main/latest.json`
with a GitHub API and jsDelivr fallback, picks the entry for
`ro.brom.device` (`a04` / `a04e`, derived from `ro.product.model` when the prop
is missing), compares against `ro.brom.version`, then downloads the ZIP with
`DownloadManager`, verifies SHA-256 (or size), and offers
"Restart and install" (reboot to recovery).
