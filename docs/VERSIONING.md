# Changing the version

Everything that identifies a release lives in **`config.json`** at the repo
root. You never edit `build.py` to bump a version — change `config.json`.

```json
{
  "version": "1.6",
  "version_name": "BROM 1.6",
  "maintainer": "qoij"
}
```

| key | what it is | where it ends up |
|---|---|---|
| `version` | numeric/codename string (`1.7`) | `ro.brom.version`, filenames (`BROM_v1.7_a04.zip`), OTA checks |
| `version_name` | human label (`BROM 1.7`) | `ro.brom.version_name` |
| `maintainer` | your handle | `ro.brom.maintainer` |

`build.py` reads `config.json` at startup and falls back to its built-in
defaults if the file or a key is missing. Missing or invalid JSON makes the
build abort with a clear message, so a typo won't silently ship the old name.

## Cutting a release, step by step

1. **Bump the version** in `config.json`:

   ```json
   { "version": "1.7", "version_name": "BROM 1.7", "maintainer": "qoij" }
   ```

2. **Write the changelog** for each device:
   `ota/notes/<device>/<version>.md` — e.g. `ota/notes/a04/1.7.md` and
   `ota/notes/a04e/1.7.md`. Use `## What's new` and
   `## Bugs that have been fixed` with `-` bullets. The first paragraph under
   the title becomes the subtitle in the updater.

3. **Build** the zips (clean for a real release so nothing is stale):

   ```bash
   ./run.sh --all-devices --clean --zip
   ```

   Output: `out/target/a04/BROM_v1.7_a04.zip` and
   `out/target/a04e/BROM_v1.7_a04e.zip`.

4. **Upload + publish** the OTA metadata:

   ```bash
   bin/hf-venv/bin/python tools/upload_hf.py --version 1.7 --publish
   ```

   This uploads both zips to the Hugging Face dataset, verifies each download,
   and regenerates `ota/latest.json` (size + sha256 + changelog URL) using the
   new `config.json` version.

5. **Push the manifest** to the OTA repo (separate from the build repo):

   ```bash
   cp ota/latest.json ~/brom-ota/
   cd ~/brom-ota && git add -A && git commit -m "BROM 1.7" && git push
   ```

6. **Commit the build repo** so the new `config.json` + changelogs are saved:

   ```bash
   git add config.json ota/notes && git commit -m "BROM 1.7" && git push
   ```

The on-device updater reads `latest.json` from the `brom-ota` repo, compares
`ro.brom.version` against the new value, and offers the update if it is newer.

## Notes

- `version` drives the ZIP filename and the OTA "is newer?" check, so keep it
  strictly increasing (or the updater will never fire).
- `version_name` is cosmetic — safe to change freely (e.g. `"BROM 1.7 RC1"`).
- Hosting alternatives (Cloudflare R2, pixeldrain) are documented in
  `docs/R2.md` and `docs/HF.md`; the `--version` flag is the same.
