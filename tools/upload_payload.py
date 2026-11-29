#!/usr/bin/env python3
"""Build and upload the BROM binary payload tarball to Hugging Face.

Packages the >100 MB files listed in payload.json into a single tarball,
computes its SHA-256, uploads it to the dataset, and writes the checksum back
into payload.json (which tools/fetch_payload.py reads).

Run with the venv that has huggingface_hub:

    bin/hf-venv/bin/python tools/upload_payload.py

Token: $HF_TOKEN or an interactive prompt (input hidden).

qoij was here - BROM
"""
from pathlib import Path
import argparse
import getpass
import hashlib
import json
import os
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "payload.json"
CACHE = ROOT / "payload"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-upload", action="store_true",
                    help="build + hash the tarball but skip uploading")
    args = ap.parse_args()

    cfg = json.loads(MANIFEST.read_text())
    files = cfg["files"]
    missing = [f for f in files if not (ROOT / f).is_file()]
    if missing:
        sys.exit("missing payload file(s):\n  " + "\n  ".join(missing))

    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / cfg["archive"]

    print("building %s from %d file(s)" % (archive.name, len(files)))
    with tarfile.open(archive, "w") as tf:
        for f in files:
            print("  +", f)
            tf.add(ROOT / f, arcname=f)

    sha = sha256_of(archive)
    print("sha256 %s  (%.1f MB)" % (sha, archive.stat().st_size / 1048576))

    if args.no_upload:
        print("skipping upload (--no-upload)")
        return

    try:
        from huggingface_hub import HfApi
    except ImportError:
        sys.exit("huggingface_hub missing - run with bin/hf-venv/bin/python")

    tok = os.environ.get("HF_TOKEN", "").strip()
    if not tok:
        print("Hugging Face access token (write scope):")
        tok = getpass.getpass("  > ").strip()
    if not tok:
        sys.exit("no token given")

    api = HfApi(token=tok)
    dataset = cfg["dataset"]
    print("checking dataset %s …" % dataset)
    api.create_repo(dataset, repo_type="dataset", exist_ok=True)

    print("uploading %s …" % archive.name)
    api.upload_file(path_or_fileobj=str(archive), path_in_repo=archive.name,
                    repo_id=dataset, repo_type="dataset",
                    commit_message="BROM payload %s" % cfg["version"])

    cfg["sha256"] = sha
    cfg["url"] = ("https://huggingface.co/datasets/%s/resolve/main/%s?download=true"
                  % (dataset, cfg["archive"]))
    MANIFEST.write_text(json.dumps(cfg, indent=2) + "\n")
    print("payload.json updated")
    print("Next: git add payload.json && git commit -m 'payload <version>' && git push")


if __name__ == "__main__":
    main()
