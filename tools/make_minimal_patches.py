#!/usr/bin/env python3
"""Convert patches/tree into minimal patches/files + patches/edits (no duplicate blobs).

For every file in patches/tree:
  * identical to the stock-derived baseline  -> dropped
  * text and a small unified diff exists     -> patches/edits/<rel>.patch
  * otherwise (binaries, big text changes)   -> patches/files/<rel>

Usage: python3 tools/make_minimal_patches.py
"""
from pathlib import Path
import hashlib, os, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "patches/tree"
FILES = ROOT / "patches/files"
EDITS = ROOT / "patches/edits"
DONOR = ROOT / "tmp/donor"                 # A05s trees (system, system_ext, product)
STOCK = Path("/home/qoij/BROM85/tmp/stock") # A04 vendor/odm trees
MAX_PATCH_RATIO = 0.35                      # patch must be <35% of file size

def log(m): print(f"[minimal] {m}", flush=True)
def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(4 << 20), b""): h.update(c)
    return h.hexdigest()

def base_for(rel: Path) -> Path | None:
    part = rel.parts[0]
    rest = Path(*rel.parts[1:])
    if part in ("system", "system_ext", "product"):
        root = DONOR / part
    elif part in ("vendor", "odm"):
        root = STOCK / part
    else:
        return None
    for cand in (root / rest, root / part / rest):
        if cand.is_file() or cand.is_symlink():
            return cand
    return None

def main():
    if not TREE.is_dir():
        sys.exit("patches/tree missing")
    for d in (FILES, EDITS):
        if d.exists(): shutil.rmtree(d)
    FILES.mkdir(parents=True); EDITS.mkdir(parents=True)
    dropped = kept = edits = 0
    allp=[p for p in sorted(TREE.rglob("*")) if p.is_file() and not p.is_symlink()]
    nf=len(allp)
    for i, p in enumerate(allp, 1):
        if i % 500 == 0: print(f"[minimal] [{i}/{nf}]", flush=True)
        rel = p.relative_to(TREE)
        base = base_for(rel)
        if base is None:
            dst = FILES / rel; dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dst); kept += 1
            continue
        try:
            if p.stat().st_size == base.stat().st_size and md5(p) == md5(base):
                dropped += 1
                continue
        except OSError:
            pass
        data = p.read_bytes()[:4096]
        is_text = b"\x00" not in data
        if is_text:
            try:
                diff = subprocess.run(["diff", "-u", str(base), str(p)],
                                      capture_output=True, text=True).stdout
            except Exception:
                diff = ""
            if diff and len(diff) < max(1024, int(p.stat().st_size * MAX_PATCH_RATIO)):
                dst = EDITS / (str(rel) + ".patch")
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(diff)
                edits += 1
                continue
        dst = FILES / rel; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dst); kept += 1
    # deletions
    dels = ROOT / "patches/overlay_deletions.txt"
    if dels.is_file():
        shutil.copy2(dels, ROOT / "patches/tree_deletions.txt")
    log(f"dropped(identical)={dropped} edits={edits} files={kept}")
    log(f"files size={sum(f.stat().st_size for f in FILES.rglob('*') if f.is_file())/1e6:.1f} MB")

if __name__ == "__main__":
    main()
