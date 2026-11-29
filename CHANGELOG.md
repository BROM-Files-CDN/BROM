# BROM changelog

Version history for the One UI 7 port of the Galaxy A04 / A04e. Per-device
release notes live in `ota/notes/<device>/<version>.md`; this is the overview.

| version | date | summary |
|---|---|---|
| **1.6** | 2026-11-25 | OTA updater downloads, installs and cleans up on its own |
| 1.5 | — | Updater page + media fixes (1080p playback, camera recording, Recents) |
| 1.2 | — | First working build (archived) |

## 1.6 — current

- Progress fills the update button while the package downloads
- Reopening *Software update* resumes the download where it left off
- Updates download silently; "Install now" reboots, flashes and boots back
- The update package is removed from `Download/` after a successful flash
- Fixed: progress/changelog overlap, download resume, leftover ZIP

## 1.5

- *Software update* in Settings opens the BROM updater
- Update checks, changelogs and downloads inside the updater
- Fixed 1080p H.264/HEVC playback, camera video recording, blank Recents
  previews, and the codec XML that broke hardware decoding

## Upcoming (see `docs/BUGS-1.7.md`)

1.7 / 1.8 are triaged but not released: front-camera (A04e), live blur, SD card
handling, Play Integrity keybox, MTP+OTG, and Samsung AI account flows.
