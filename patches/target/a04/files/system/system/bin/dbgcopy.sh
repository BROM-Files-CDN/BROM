#!/system/bin/sh
sleep 150
mkdir -p /data/local/tmp/dbg
for f in /data/anr/*; do [ -f "$f" ] && cp -f "$f" /data/local/tmp/dbg/ 2>/dev/null; done
cp -f /data/misc/audit/audit.log /data/local/tmp/dbg/ 2>/dev/null
dmesg > /data/local/tmp/dbg/kmsg.txt 2>/dev/null
chmod -R 644 /data/local/tmp/dbg 2>/dev/null
chmod 755 /data/local/tmp/dbg 2>/dev/null
