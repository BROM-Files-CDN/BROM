#!/usr/bin/env python3
"""Convert whole patched APKs/JARs into member-level patch folders.

For every archive in patches/tree that also exists in a baseline tree, this
writes patches/zip/<rel>/members/... plus delete.txt (and a `sign` marker for
APKs), then removes the whole archive from patches/tree.

Usage:
    python3 tools/make_zip_patches.py --baseline <root> [--patches patches]

<root> must have the same layout as patches/tree (system/, vendor/, ...).

qoij was here - BROM
"""
from pathlib import Path
import argparse
import shutil
import sys
import zipfile

ARCHIVE = (".apk", ".jar")


def crc_map(z: zipfile.ZipFile) -> dict:
    return {i.filename: (i.CRC, i.file_size) for i in z.infolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--patches", default="patches")
    a = ap.parse_args()
    patches = Path(a.patches).resolve()
    tree = patches / "tree"
    base_root = Path(a.baseline).resolve()
    zout = patches / "zip"
    zout.mkdir(parents=True, exist_ok=True)

    archives = [p for p in tree.rglob("*") if p.suffix in ARCHIVE and p.is_file()]
    print(f"[zip-patch] {len(archives)} archives in patch tree")
    converted = 0
    for src in archives:
        rel = src.relative_to(tree)
        base = base_root / rel
        if not base.is_file():
            print(f"[zip-patch] new file (kept whole): {rel}")
            continue
        try:
            zs, zb = zipfile.ZipFile(src), zipfile.ZipFile(base)
        except zipfile.BadZipFile:
            print(f"[zip-patch] not a zip, kept whole: {rel}")
            continue
        ms, mb = crc_map(zs), crc_map(zb)
        changed = [n for n, v in ms.items() if mb.get(n) != v]
        deleted = [n for n in mb if n not in ms]
        if not changed and not deleted:
            print(f"[zip-patch] identical: {rel}")
            zs.close(); zb.close(); continue

        out = zout / rel
        if out.exists():
            shutil.rmtree(out)
        mem = out / "members"
        mem.mkdir(parents=True)
        for n in changed:
            dest = mem / n
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(zs.read(n))
        if deleted:
            (out / "delete.txt").write_text("\n".join(deleted) + "\n")
        if src.suffix == ".apk":
            (out / "sign").write_text("")
        zs.close(); zb.close()
        src.unlink()
        converted += 1
        print(f"[zip-patch] {rel}: {len(changed)} changed, {len(deleted)} deleted")
    print(f"[zip-patch] converted {converted} archives -> {zout}")


if __name__ == "__main__":
    main()
