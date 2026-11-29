#!/system/bin/sh
# Applies the optional debloat selection written by the BROM AROMA installer.
# The read-only system image is never touched: apps are disabled for user 0.
[ -f /cache/brom_debloat.map ] || exit 0
[ -f /cache/brom_debloat.prop ] || exit 0

while IFS="$(printf '\t')" read -r key pkg; do
  [ -n "$key" ] || continue
  [ -n "$pkg" ] || continue
  case "$key" in \#*) continue ;; esac
  if grep -q "^${key}=1$" /cache/brom_debloat.prop 2>/dev/null; then
    pm disable-user --user 0 "$pkg" >/dev/null 2>&1
  fi
done < /cache/brom_debloat.map

mv /cache/brom_debloat.prop /cache/brom_debloat.applied 2>/dev/null
mv /cache/brom_debloat.map /cache/brom_debloat.map.applied 2>/dev/null
