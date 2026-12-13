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
# v1.6.0: cùng lúc chạy Fix FW cho One All (nhận diện firmware, sửa quyền/CRLF/config/.pak/đường dẫn thư viện).
# Dùng khi One All không mở được trên firmware mới. Kết quả ở restore.log và /mnt/SDCARD/oneall_restore.log.
for oa in "$ROOT/ONE_ALL" "$ROOT/OneAll" "$(dirname "$ROOT")/Tools"/*/OneAll.pak; do
  [ -f "$oa/scripts/fw.sh" ] || continue
  echo "== Fix FW: $oa" >> "$LOG"
  ONEALL_HOME="$oa" sh "$oa/scripts/fw.sh" fix >> "$LOG" 2>&1
  ONEALL_HOME="$oa" sh "$oa/scripts/fw.sh" check >> "$LOG" 2>&1
  break
done
cp "$LOG" /mnt/SDCARD/oneall_restore.log 2>/dev/null
exit 0
