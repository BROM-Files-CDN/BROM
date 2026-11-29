#!/usr/bin/env python3
"""Re-sign every APK in a port tree with the BROM platform key (UN1CA model).

Requires the framework signature bypass (services.jar "Allow custom platform
signature") or the ROM will not boot (shared UID mismatch).

Usage: python3 tools/resign.py <port-tree> [--dry-run]
"""
from pathlib import Path
import os, subprocess, sys

KS = os.environ.get("BROM_KEYSTORE", str(Path(__file__).resolve().parents[1] / "keys" / "portsettings.keystore"))
ALIAS = os.environ.get("BROM_KEYSTORE_ALIAS", "ps")
PASS = os.environ.get("BROM_KEYSTORE_PASS", "android")
# Samsung platform certificate (CN=Samsung Cert). Only apps signed with this
# may be re-signed; Google/vendor-signed apps must keep their original cert or
# Google Play services rejects them (GoogleCertificatesRslt / GSF auth).
SAMSUNG_PLATFORM = "34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42"
BROM = "4bfab5b84a01cf0f84cb72ba51f0c5d7e9755559af5c90c7059082621f35b4ce"

def main():
    root = Path(sys.argv[1]).resolve()
    dry = "--dry-run" in sys.argv

    # Re-signing changes SELinux seinfo, so the custom cert MUST be mapped to
    # platform in plat_mac_permissions.xml or system providers get app_data_file
    # (with MLS categories) and system_server cannot create their data dirs.
    mac = root / "system/system/etc/selinux/plat_mac_permissions.xml"
    der = subprocess.check_output(
        ["keytool", "-exportcert", "-keystore", KS, "-alias", ALIAS,
         "-storepass", PASS], stderr=subprocess.DEVNULL)
    cert = der.hex()
    if not mac.is_file() or cert not in mac.read_text():
        sys.exit("[resign] ERROR: platform cert is not mapped in "
                 f"{mac}; boot would fail (run make_minimal_patches or add it)")
    print("[resign] platform seinfo mapping OK", flush=True)
    # Samsung/EROFS: v4 (.idsig) cannot be fs-verity measured on this image and
    # makes PackageManager reject every APK ("Failed to collect certificates ... v4").
    for old in root.rglob("*.idsig"):
        old.unlink()
    apks = [p for p in root.rglob("*.apk") if p.is_file()]
    print(f"[resign] {len(apks)} apks", flush=True)
    def signer(apk):
        out = subprocess.run(["apksigner", "verify", "--print-certs", str(apk)],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            if "Signer #1 certificate SHA-256 digest:" in line:
                return line.split(":", 1)[1].strip().lower()
        return None
    ok = fail = skip = 0
    for i, apk in enumerate(sorted(apks), 1):
        if i % 50 == 0: print(f"[resign] [{i}/{len(apks)}]", flush=True)
        if dry: continue
        cur = signer(apk)
        if cur not in (SAMSUNG_PLATFORM, BROM):
            skip += 1
            continue
        aligned = apk.with_suffix(".aligned.apk")
        try:
            subprocess.run(["zipalign","-p","-f","4",str(apk),str(aligned)], check=True,
                           capture_output=True)
            aligned.replace(apk)
            subprocess.run(["apksigner","sign","--ks",KS,"--ks-key-alias",ALIAS,
                            "--ks-pass",f"pass:{PASS}","--key-pass",f"pass:{PASS}",
                            "--v4-signing-enabled", "false",
                            str(apk)], check=True, capture_output=True)
            ok += 1
        except subprocess.CalledProcessError as e:
            fail += 1
            print(f"[resign] FAIL {apk.relative_to(root)}: {e}", flush=True)
    print(f"[resign] signed={ok} failed={fail} skipped_non_platform={skip}")

if __name__ == "__main__":
    main()
