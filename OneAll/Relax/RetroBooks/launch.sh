#!/bin/sh
case "$0" in
    */*) cd "${0%/*}" || exit 1 ;;
esac
APP_DIR="$(pwd)"

[ -x "$APP_DIR/python/bin/python3" ] || chmod +x "$APP_DIR/python/bin/"* 2>/dev/null

export LD_LIBRARY_PATH="$APP_DIR/python/lib:$APP_DIR:$LD_LIBRARY_PATH:/usr/trimui/lib:/mnt/SDCARD/System/lib"
export PYSDL2_DLL_PATH="/usr/trimui/lib"
export SDL_NOMOUSE=1

cd "$APP_DIR"

# Du lieu nguoi dung nam trong data/. Lan dau: lay tien do doc tu RetroBooks ban rieng trong Apps/ (neu co).
mkdir -p "$APP_DIR/data"
rm -f "$APP_DIR/crash_python.log"   # lỗi cũ không bị báo lại ở lần chạy sau
OLD_SAVES="${ONEALL_SD:-/mnt/SDCARD}/Apps/RetroBooks/saves.json"
[ ! -f "$APP_DIR/data/saves.json" ] && [ -f "$OLD_SAVES" ] && cp "$OLD_SAVES" "$APP_DIR/data/saves.json"

PY=""
# 1. Bundled Python in App (Direct Instant Boot)
if [ -f "$APP_DIR/python/bin/python3" ]; then
    PY="$APP_DIR/python/bin/python3"
    export PYTHONHOME="$APP_DIR/python"
    export PYTHONPATH="$APP_DIR/python/lib/python3.11:$APP_DIR/vendor:$APP_DIR"
elif [ -f "/mnt/SDCARD/System/bin/python3" ]; then
    PY="/mnt/SDCARD/System/bin/python3"
elif [ -f "/usr/bin/python3" ]; then
    PY="/usr/bin/python3"
else
    PY=$(command -v python3)
fi

if [ -z "$PY" ]; then
    echo "Cannot find a valid Python3 interpreter" > "$APP_DIR/data/crash.log"
    exit 1
fi

exec "$PY" main.py > "$APP_DIR/data/crash.log" 2>&1


