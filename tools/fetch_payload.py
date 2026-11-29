#!/usr/bin/env python3
"""Fetch the BROM binary payload (files too large for git).

Downloads the payload tarball referenced by payload.json, verifies its SHA-256,
and extracts the four >100 MB files that are kept out of git:

    patches/target/a04/vendor.img
    patches/target/a04/system_ext.img
    patches/target/a04e/system_ext.img
    patches/target/a04/files/.../SamSungCamera.apk

Usage:
    python3 tools/fetch_payload.py            # download if any file is missing
    python3 tools/fetch_payload.py --force    # re-download + re-extract

qoij was here - BROM
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "payload.json"
CACHE = ROOT / "payload"


def log(m): print(f"[payload] {m}", flush=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def all_present(files) -> bool:
    return all((ROOT / f).is_file() for f in files)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="re-download even if present")
    a = ap.parse_args()

    cfg = json.loads(MANIFEST.read_text())
    files = cfg["files"]
    if not a.force and all_present(files):
        log("payload already present (use --force to re-fetch)")
        return

    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / cfg["archive"]
    if not archive.is_file() or a.force:
        log(f"downloading {cfg['url']}")
        subprocess.run(["curl", "-L", "--fail", "-o", str(archive), cfg["url"]],
                       check=True)
    got = sha256(archive)
    if got != cfg["sha256"]:
        sys.exit(f"[payload] sha256 mismatch:\n  want {cfg['sha256']}\n  got  {got}")
    log("sha256 ok")

    log("extracting...")
    with tarfile.open(archive) as tf:
        # only extract the files we know about, at the repo root
        members = [m for m in tf.getmembers() if m.name in files]
        tf.extractall(ROOT, members=members)
    for f in files:
        p = ROOT / f
        if not p.is_file():
            sys.exit(f"[payload] missing after extract: {f}")
        log(f"  {f}  ({p.stat().st_size/1048576:.1f} MB)")


if __name__ == "__main__":
    main()
