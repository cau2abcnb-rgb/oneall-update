#!/bin/sh
# One All - Khôi phục mặc định (lối thoát khẩn cấp). Thuần shell, không cần binary oneall.
# App này KHÔNG bao giờ bị One All ẩn. Chạy là hiện lại mọi app đã ẩn ra launcher gốc.
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ROOT="$(dirname "$APP_DIR")"
LOG="$APP_DIR/restore.log"
: > "$LOG"
echo "== Khoi phuc $(date 2>/dev/null) root=$ROOT" >> "$LOG"
ok=0; skip=0
for d in "$ROOT"/*/; do
  d="${d%/}"
  [ -d "$d" ] || continue
  h="$d/config.json.oneall_hidden"; c="$d/config.json"
  [ -f "$h" ] || continue
  if [ -e "$c" ]; then
    echo "BO QUA (config.json da ton tai, giu ca hai): $d" >> "$LOG"; skip=$((skip+1))
  elif mv "$h" "$c" 2>>"$LOG"; then
    echo "OK: $d" >> "$LOG"; ok=$((ok+1))
  else
    echo "LOI: $d" >> "$LOG"; skip=$((skip+1))
  fi
done
sync
echo "Da khoi phuc $ok app; bo qua $skip" >> "$LOG"
cp "$LOG" /mnt/SDCARD/oneall_restore.log 2>/dev/null
exit 0
