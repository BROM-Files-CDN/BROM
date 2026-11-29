#!/usr/bin/env python3
"""BROM cleanup - remove temporary build data.

Deletes tmp/ (unpacked supers, composed port tree, zip staging).
Everything in out/ and archive/ is kept.

Usage:
    python3 cleanup.py            # clean tmp/
    python3 cleanup.py --all      # also remove out/images and out/*.zip
    python3 cleanup.py --dry-run  # show what would be removed

qoij was here - BROM
"""
from pathlib import Path
import argparse
import shutil

ROOT = Path(__file__).resolve().parent
TMP = ROOT / "tmp"
OUT = ROOT / "out"


def size(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        try:
            if p.is_file() and not p.is_symlink():
                total += p.stat().st_size
        except OSError:
            pass
    return total


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="also remove build outputs in out/")
    ap.add_argument("--dry-run", action="store_true", help="only report")
    args = ap.parse_args()

    targets = []
    if TMP.exists():
        targets.append(TMP)
    if args.all and OUT.exists():
        targets += [p for p in (OUT / "images",) if p.exists()]
        targets += list(OUT.glob("*.zip"))

    if not targets:
        print("[brom] nothing to clean")
        return

    freed = 0
    for target in targets:
        if not target.exists():
            continue
        n = size(target)
        freed += n
        print(f"[brom] {'would remove' if args.dry_run else 'removing'} "
              f"{target.relative_to(ROOT)} ({n / 1e9:.2f} GB)")
        if not args.dry_run:
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()

    verb = "would free" if args.dry_run else "freed"
    print(f"[brom] {verb} {freed / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
