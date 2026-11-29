# BROM 1.7 — bug triage

Status legend: **ready** (code done, needs test) · **investigate** (needs device
logs) · **risky** (may need root / trade-offs)

| # | Report | Area | First hypothesis | Plan |
|---|--------|------|------------------|------|
| 1 | Front camera broken (A04e confirmed) | vendor / camera HAL | A04e front sensor config missing or wrong in `vendor/etc/camera/*`; A04 vendor pinned separately | compare `vendor/etc/camera` + `libexifa`/`libSAG` from A04e stock; `logcat -b all | grep -i camera` while opening front cam |
| 2 | Live blur missing | framework props | SurfaceFlinger background blur disabled; One UI expects `ro.surface_flinger.supports_background_blur=1` and `persist.sys.sf.native_mode` | add props, check `dumpsys SurfaceFlinger | grep -i blur`, verify recents/quick panel blur |
| 3 | SD card not working (all devices) | kernel / vold | exFAT/FAT driver or vold missing in the port; Samsung uses `sdfat` | `dmesg` + `logcat -b all | grep -i -E "vold|exfat|mmc"` on insert; check `/vendor/lib/modules` + `init` mount services |
| 4 | Play Integrity keybox in BROM Settings | GMS / attestation | Needs keybox + spoofed fingerprint; normally Zygisk-based (needs root) | build a BROM Settings page that reports integrity status and applies prop-level spoof (model/fingerprint); document that a keybox needs root unless we bundle one in the system image and hook DroidGuard (out of scope for now) |
| 5 | HD video stutter (Gallery, YouTube) | codec / GPU | PowerVR + HEVC 10-bit or AV1; or thermal throttling | `dumpsys media.codec`, check `media_codecs*.xml` for HEVC profile levels; test 1080p60 H.264 vs HEVC; consider forcing SW decode for HEVC |
| 6 | Clipboard broken | Samsung services | Samsung clipboard provider/overlay removed by debloat or missing in port | `pm list packages | grep -i clipboard`, check `ClipboardService`/`clipboarduiagent`, restore if missing |
| 7 | MTP bugged with USB OTG | USB gadget | OTG + MTP can't share the same controller config; our `init.mt6765.usb.rc` rework | inspect `dumpsys usb`, `getprop sys.usb.config`; add OTG/MTP coexistence rule or a switch |
| 8 | Google Photos unlimited backup | spoof | Photos checks `ro.product.model`/fingerprint against a Pixel allow-list | tie to #4: optional prop spoof (device = Pixel) behind a BROM toggle, with the usual side effects |
| 9 | Some stock apps crash after install | missing deps | debloat list or missing shared libs/permissions after re-sign | collect `logcat` crash stacks, map to removed packages, prune the debloat map |
| 10 | Samsung AI flow loops "account already added" | account services | Knox/Samsung account plugin missing, or Settings `AiSettings` assumes stock package set | logcat while reproducing; check `com.samsung.android.settings.*` AI activities and `SamsungAccount` services |
| 11 | OTA notification + Settings row + local install | our updater | — | **code written**: `BromOtaNotifier` (notification when an update is found) and `BromLocalUpdate` (kebab → *Install local update* → pick `BROM_v*.zip` in Download → flash). Settings-row "update available" state still to do |

## Order

1. #11 (ours, testable now)
2. #6, #2 (small, high impact, low risk)
3. #3, #7 (storage / USB, needs kernel+vold investigation)
4. #1 (A04e camera, vendor diff)
5. #5 (media, profiling)
6. #9, #10 (crash triage from logs)
7. #4, #8 (integrity/spoof, decide policy)

## Diagnostics to capture (per item)

```bash
adb logcat -b all -d > /tmp/boot.log        # after reproducing
adb shell dmesg > /tmp/dmesg.log            # SD card / USB
adb shell dumpsys media.codec > /tmp/codec.txt
adb shell dumpsys SurfaceFlinger | grep -i blur
adb shell pm list packages | sort > /tmp/pkgs.txt
```
