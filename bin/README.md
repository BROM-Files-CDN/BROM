# BROM toolchain (self-contained)

Copied from MIO-Kitchen (Linux x86_64) so builds don't depend on external paths.

| tool | purpose |
|---|---|
| imgkit | unpack/pack super, EROFS, ext4, f2fs |
| lpunpack | wrapper around imgkit (real lpunpack is not shipped) |
| lpmake | build super images |
| extract.erofs / extract.f2fs | extract filesystem trees |
| mkfs.erofs | build EROFS images (used by tools/build_images.py) |
| mke2fs / make_ext4fs / mkfs.f2fs / sload.f2fs / e2fsdroid | other fs tools |
| magiskboot | unpack/repack boot images |
| img2simg, dtc, afptool, cpio, busybox, zstd, brotli, lz4 | helpers |

Notes:
- `mkfs.erofs` here is 1.7.1. Images for this 4.19 kernel must be built with
  `-Elegacy-compress,noinline_data` (already set in tools/build_images.py).
- A34 One UI 8.5 images use EROFS `chunked_file`; use `extract.erofs` (not imgkit) for those.
