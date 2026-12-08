#!/bin/sh
set -eu
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
[ -x "$APP_DIR/oneall" ] || { echo "Chưa có binary oneall; hãy cross-compile cho ARM64 trước." >&2; exit 1; }
chmod 755 "$APP_DIR/launch.sh"
[ -f "$APP_DIR/config.json" ] || { echo "Thiếu config.json" >&2; exit 1; }
# Tự nhận diện firmware và lưu hồ sơ (an toàn chạy lại; không đổi gì nếu đã khớp).
[ -f "$APP_DIR/scripts/fw.sh" ] && sh "$APP_DIR/scripts/fw.sh" auto || true
echo "One All sẵn sàng tại: $APP_DIR"
echo "Không cài daemon, không sửa init system, sysctl, swap hay firmware."
