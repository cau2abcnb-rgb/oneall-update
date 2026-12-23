#!/bin/sh
# One All - Tắt máy / khởi động lại bằng lệnh có sẵn của Stock OS.
# Dùng: power.sh shutdown | reboot
# Thoát 0 nếu một lệnh chạy được; thoát 1 nếu không lệnh nào chạy được
# hoặc máy vẫn chạy sau 20 giây (One All sẽ mở lại và báo lỗi).
APP="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
LOG="$APP/power.log"
MODE="$1"
say() { echo "[$(date +%T 2>/dev/null)] $*" >> "$LOG"; }
finish() {
  cp "$LOG" /mnt/SDCARD/oneall_power.log 2>/dev/null
  exit "$1"
}
: > "$LOG"
case "$MODE" in
  shutdown|reboot) ;;
  *) say "Chế độ không hợp lệ: '$MODE'"; finish 2 ;;
esac
say "Bắt đầu: $MODE"
sync
say "Đã sync dữ liệu"

# Thử lần lượt các lệnh; lệnh không tồn tại trên máy sẽ bị bỏ qua.
try() {
  say "Thử: $*"
  if "$@" >> "$LOG" 2>&1; then
    say "Lệnh được chấp nhận: $*"
    return 0
  fi
  say "Lệnh lỗi hoặc không có: $*"
  return 1
}

if [ "$MODE" = shutdown ]; then
  try poweroff || try /sbin/poweroff || try shutdown -h now || try halt && OK=1
else
  try reboot || try /sbin/reboot || try shutdown -r now && OK=1
fi

if [ "${OK:-0}" != 1 ]; then
  say "KET QUA: không lệnh nào chạy được cho '$MODE'"
  finish 1
fi

# Nếu lệnh được chấp nhận, máy sẽ tắt/khởi động trong vài giây.
sleep 20
say "KET QUA: máy vẫn đang chạy sau 20 giây; lệnh '$MODE' có thể không có tác dụng"
finish 1
