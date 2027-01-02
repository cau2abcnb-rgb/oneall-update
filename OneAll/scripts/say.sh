#!/bin/sh
# Đọc to tệp $1 (chạy nền, câu mới thay câu cũ). Lỗi ghi ở .guard/say.log
A="$(cd "$(dirname "$0")/.." && pwd)"; R="$A/Relax/RetroBooks"; G="$A/.guard"; mkdir -p "$G"
[ -f "$G/say.pid" ] && grep -q say.py "/proc/$(cat "$G/say.pid")/cmdline" 2>/dev/null && kill "$(cat "$G/say.pid")" 2>/dev/null
export LD_LIBRARY_PATH="$R/python/lib:$R:$LD_LIBRARY_PATH:/usr/trimui/lib:/mnt/SDCARD/System/lib"
export PYSDL2_DLL_PATH="${PYSDL2_DLL_PATH:-/usr/trimui/lib}" PYTHONHOME="$R/python" PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$R/python/lib/python3.11:$R/vendor:$R"
"$R/python/bin/python3" "$R/say.py" "$1" >"$G/say.log" 2>&1 </dev/null &
echo $! > "$G/say.pid"
