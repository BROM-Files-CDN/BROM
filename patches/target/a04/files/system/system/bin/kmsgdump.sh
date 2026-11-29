#!/system/bin/sh
out="${1:-/data/local/tmp/kmsg.txt}"
dmesg > "$out" 2>/dev/null
chmod 644 "$out" 2>/dev/null
