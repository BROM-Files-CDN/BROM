#!/usr/bin/env python3
"""Generate the BROM port patch set from a known-good port tree.

Compares a reference tree (the verified working port, e.g.
/home/qoij/MIO-Kitchen/super_result) with a freshly composed baseline
(donor system/system_ext/product + stock vendor/odm) and writes:

    patches/overlay.tar.zst       files added or modified by the port
    patches/overlay_deletions.txt paths removed by the port
    patches/overlay_manifest.txt  human readable summary

Run this only when the port recipe changes; build.py consumes the results.

Usage:
    python3 tools/make_overlay.py <reference-tree>

qoij was here - BROM
"""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TMP = ROOT / "tmp"
PATCH = ROOT / "patches"

BASELINE = {
    "system": TMP / "donor" / "system",
    "system_ext": TMP / "donor" / "system_ext",
    "product": TMP / "donor" / "product",
    "vendor": TMP / "stock" / "vendor",
    "odm": TMP / "stock" / "odm",
}


def digest(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def same(ref: Path, base: Path) -> bool:
    if ref.is_symlink() or base.is_symlink():
        return ref.is_symlink() and base.is_symlink() and os.readlink(ref) == os.readlink(base)
    if ref.stat().st_size != base.stat().st_size:
        return False
    return digest(ref) == digest(base)


def main() -> None:
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    ref_root = Path(sys.argv[1]).resolve()
    if not ref_root.is_dir():
        raise SystemExit(f"reference tree not found: {ref_root}")
    for part, path in BASELINE.items():
        if not path.is_dir():
            raise SystemExit(f"missing baseline {part}: {path}\n"
                             "Run build.py once (or unpack) before generating the overlay.")
    PATCH.mkdir(parents=True, exist_ok=True)

    added, changed, deleted = [], [], []
    manifest = []

    for part, base_root in BASELINE.items():
        ref_root_part = ref_root / part
        if not ref_root_part.is_dir():
            raise SystemExit(f"reference tree has no {part}/")

        for dirpath, dirnames, filenames in os.walk(ref_root_part):
            rel_dir = Path(dirpath).relative_to(ref_root_part)
            base_dir = base_root / rel_dir
            for name in filenames:
                ref = Path(dirpath) / name
                base = base_dir / name
                rel = Path(part) / rel_dir / name
                if not base.exists() and not base.is_symlink():
                    added.append(rel)
                elif (base.is_dir()):
                    changed.append(rel)
                elif not same(ref, base):
                    changed.append(rel)

        for dirpath, dirnames, filenames in os.walk(base_root):
            rel_dir = Path(dirpath).relative_to(base_root)
            for name in filenames:
                base = Path(dirpath) / name
                ref = ref_root_part / rel_dir / name
                if not ref.exists() and not ref.is_symlink():
                    deleted.append(str(Path(part) / rel_dir / name))

    with tempfile.NamedTemporaryFile("w", delete=False) as listing:
        for rel in sorted(set(added) | set(changed)):
            listing.write(str(rel) + "\n")
        listing_path = listing.name

    overlay = PATCH / "overlay.tar.zst"
    if overlay.exists():
        overlay.unlink()
    subprocess.run(["tar", "--zstd", "-cf", str(overlay), "-C", str(ref_root),
                    "--files-from", listing_path], check=True)
    os.unlink(listing_path)

    (PATCH / "overlay_deletions.txt").write_text(
        "# paths removed by the BROM port (relative to the port tree root)\n"
        + "\n".join(sorted(set(deleted))) + "\n")

    manifest = [
        f"reference : {ref_root}",
        f"added     : {len(set(added))}",
        f"changed   : {len(set(changed))}",
        f"deleted   : {len(set(deleted))}",
        f"overlay   : {overlay} ({overlay.stat().st_size / 1e6:.1f} MB)",
        "",
        "Patch categories covered by this overlay:",
        "  - device identity (a04 / SM-A045F / a04xx)",
        "  - A04 framework, media and VNDK files merged into the donor system",
        "  - vendor/odm contract files kept from stock",
        "  - binary fixes: vold, libgui.so, SamsungCamera, media codecs",
        "  - SELinux policy (plat_sepolicy.cil, file_contexts)",
        "  - init.rc / vendor USB rc / boot hooks",
        "  - Galaxy AI apps + native libs (+ libmidas stub)",
        "  - debloat, credits and BROM properties",
    ]
    (PATCH / "overlay_manifest.txt").write_text("\n".join(manifest) + "\n")
    print("\n".join(manifest))


if __name__ == "__main__":
    main()
