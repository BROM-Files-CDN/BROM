#!/usr/bin/env python3
"""Upload the built BROM ZIPs to Hugging Face and publish the OTA manifest.

Uses the huggingface_hub client (LFS/Xet), so multi-GB files work and the
download URL is a plain CDN link that supports HTTP Range requests.

Run it with the venv that has huggingface_hub installed:

    BROM/bin/hf-venv/bin/python tools/upload_hf.py --version 1.6 --publish

Config: ota/hf.json

    {
      "repo": "qoij69/brom-ota",
      "repo_type": "dataset"
    }

Token: $HF_TOKEN or an interactive prompt (input hidden).
"""

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "target"
OTA = ROOT / "ota"
CONF = OTA / "hf.json"


def human(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return "%.1f %s" % (n, unit)
        n /= 1024
    return "%.1f GB" % n


def sha256_of(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def config() -> dict:
    if not CONF.is_file():
        sys.exit("missing %s (see docs/HF.md)" % CONF)
    conf = json.loads(CONF.read_text())
    if not conf.get("repo"):
        sys.exit("%s needs a repo id, e.g. \"qoij69/brom-ota\"" % CONF)
    conf.setdefault("repo_type", "dataset")
    return conf


def token() -> str:
    tok = os.environ.get("HF_TOKEN", "").strip()
    if tok:
        return tok
    import getpass
    print("Hugging Face access token (write scope, input is hidden):")
    tok = getpass.getpass("  > ").strip()
    if not tok:
        sys.exit("no token given")
    return tok


def resolve_url(conf: dict, name: str) -> str:
    repo = conf["repo"]
    kind = conf["repo_type"]
    base = "https://huggingface.co"
    if kind == "dataset":
        base += "/datasets"
    elif kind == "space":
        base += "/spaces"
    return "%s/%s/resolve/main/%s?download=true" % (base, repo, name)


def verify(conf: dict, path: pathlib.Path) -> str:
    url = resolve_url(conf, path.name)
    print("  verifying…", end=" ", flush=True)
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            length = int(resp.headers.get("Content-Length") or 0)
            status = resp.status
    except Exception as exc:
        sys.exit("  HEAD failed: %s" % exc)
    if status != 200:
        sys.exit("  HTTP %s on %s" % (status, url))
    local = path.stat().st_size
    if length and length != local:
        sys.exit("size mismatch: local %d, remote %d" % (local, length))
    print("ok (%s)" % human(length or local))
    return url


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--device", action="append", choices=["a04", "a04e"])
    ap.add_argument("--private", action="store_true",
                    help="create the repo private (downloads then need a token)")
    args = ap.parse_args()

    try:
        from huggingface_hub import HfApi
    except ImportError:
        sys.exit("huggingface_hub missing - run this with bin/hf-venv/bin/python")

    conf = config()
    tok = token()
    api = HfApi(token=tok)

    files = {}
    for dev in (args.device or ["a04", "a04e"]):
        zips = sorted((OUT / dev).glob("BROM_v%s_%s.zip" % (args.version, dev)))
        if not zips:
            sys.exit("missing %s/BROM_v%s_%s.zip" % (OUT / dev, args.version, dev))
        files[dev] = zips[-1]

    total = sum(p.stat().st_size for p in files.values())
    print("BROM %s — %d file(s), %s total" % (args.version, len(files), human(total)))
    for dev, p in files.items():
        print("  %-4s %s" % (dev, p))
    print()

    print("checking repo %s (%s)…" % (conf["repo"], conf["repo_type"]), end=" ", flush=True)
    try:
        api.create_repo(conf["repo"], repo_type=conf["repo_type"],
                        private=args.private, exist_ok=True)
    except Exception as exc:
        sys.exit("\n  cannot create/access repo: %s" % exc)
    print("ok")

    links = {}
    if (OTA / "links.json").is_file():
        try:
            links = json.loads((OTA / "links.json").read_text())
        except json.JSONDecodeError:
            links = {}

    print()
    for dev, path in files.items():
        size = path.stat().st_size
        print("uploading %s (%s)" % (path.name, human(size)))
        api.upload_file(
            path_or_fileobj=str(path),
            path_in_repo=path.name,
            repo_id=conf["repo"],
            repo_type=conf["repo_type"],
            commit_message="BROM %s %s" % (args.version, dev),
        )
        links[dev] = verify(conf, path)

    (OTA / "links.json").write_text(json.dumps(links, indent=2) + "\n")
    print()
    print("Links")
    for dev, url in links.items():
        print("  %-4s %s" % (dev, url))
    print("  links.json written")

    if args.publish:
        print()
        subprocess.run([sys.executable, str(ROOT / "tools" / "publish.py"),
                        "--version", args.version], check=True)
        print()
        print("Next: commit ota/latest.json + ota/notes to qoij69/brom-ota")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\naborted")
