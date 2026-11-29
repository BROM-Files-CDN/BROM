#!/usr/bin/env python3
"""BROM OTA manifest generator.

Reads ota/links.json (pixeldrain links per device), asks pixeldrain for the
file size and SHA-256, and writes ota/latest.json for qoij69/brom-ota.

Usage:
    python3 tools/publish.py --version 1.5
    python3 tools/publish.py --version 1.5 --name "BROM 1.5" --date 2026-11-24

links.json:
    {
      "a04":  "https://pixeldrain.com/u/AbCdEf12",
      "a04e": "https://pixeldrain.com/u/GhIjKl34"
    }
"""

import argparse
import json
import pathlib
import re
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OTA = ROOT / "ota"
LINKS = OTA / "links.json"
RAW = "https://raw.githubusercontent.com/qoij69/brom-ota/refs/heads/main"


def local_meta(version: str, dev: str) -> dict:
    """size + sha256 straight from the built zip (any non-pixeldrain host)."""
    import hashlib
    p = ROOT / "out" / "target" / dev / ("BROM_v%s_%s.zip" % (version, dev))
    if not p.is_file():
        raise SystemExit("missing %s" % p)
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return {"size": p.stat().st_size, "sha256": h.hexdigest(), "name": p.name}


def file_id(link: str) -> str:
    link = link.strip().rstrip("/")
    m = re.search(r"/u/([A-Za-z0-9_-]+)$", link)
    if m:
        return m.group(1)
    m = re.search(r"/api/file/([A-Za-z0-9_-]+)", link)
    if m:
        return m.group(1)
    raise SystemExit("not a pixeldrain link: %s" % link)


def info(fid: str) -> dict:
    url = "https://pixeldrain.com/api/file/%s/info" % fid
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, help="release version, e.g. 1.5")
    ap.add_argument("--name", default=None, help="display name, default 'BROM <version>'")
    ap.add_argument("--date", default=None, help="build date, default today")
    ap.add_argument("--repo", default="qoij69/brom-ota")
    args = ap.parse_args()

    if not LINKS.is_file():
        sys.exit("missing %s (write the pixeldrain links first)" % LINKS)

    links = json.loads(LINKS.read_text())

    devices = {}
    for dev in ("a04", "a04e"):
        link = links.get(dev)
        if not link:
            print("warning: no link for %s" % dev, file=sys.stderr)
            continue
        if "pixeldrain.com" in link:
            fid = file_id(link)
            meta = info(fid)
            url = "https://pixeldrain.com/api/file/%s?download" % fid
            name = meta.get("name") or ("BROM_v%s_%s.zip" % (args.version, dev))
        else:
            meta = local_meta(args.version, dev)
            url = link
            name = meta["name"]
        notes_md = OTA / "notes" / dev / ("%s.md" % args.version)
        if not notes_md.is_file():
            notes_md = OTA / "notes" / ("%s.md" % args.version)
        notes_url = ""
        if notes_md.is_file():
            rel = notes_md.relative_to(OTA).as_posix()
            notes_url = "%s/%s" % (RAW, rel)
        else:
            print("warning: no changelog for %s" % dev, file=sys.stderr)
        devices[dev] = {
            "version": args.version,
            "version_name": args.name or ("BROM %s" % args.version),
            "build": args.date or time.strftime("%Y-%m-%d"),
            "url": url,
            "name": name,
            "size": meta.get("size"),
            "sha256": meta.get("sha256") or meta.get("hash_sha256", ""),
            "notes_url": notes_url,
        }

    if not devices:
        sys.exit("no devices with links")

    manifest = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "devices": devices,
    }
    OTA.mkdir(parents=True, exist_ok=True)
    target = OTA / "latest.json"
    target.write_text(json.dumps(manifest, indent=2) + "\n")

    print("wrote %s" % target)
    for dev, d in devices.items():
        print("  %s v%s  %.2f GB  sha256 %s…" % (
            dev, d["version"], (d["size"] or 0) / 1e9, (d["sha256"] or "")[:16]))
    print()
    print("Publish:")
    print("  1) copy ota/latest.json to the repo root and commit (notes/ only when they changed):")
    print("       cp ota/latest.json ~/brom-ota/")
    print("       cp -r ota/notes ~/brom-ota/")
    print("       cd ~/brom-ota && git add . && git commit -m 'BROM %s' && git push" % args.version)
    print("  2) app reads %s/latest.json" % RAW)


if __name__ == "__main__":
    main()
