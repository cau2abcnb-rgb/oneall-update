#!/bin/sh
cd "$(dirname "$0")" || exit 1
rm -f stop
chmod +x ffmpeg 2>/dev/null
PY=$PWD/../Relax/RetroBooks/python
chmod +x "$PY"/bin/* 2>/dev/null
PYTHONHOME=$PY LD_LIBRARY_PATH=$PY/lib:$LD_LIBRARY_PATH PYTHONDONTWRITEBYTECODE=1 exec "$PY/bin/python3" cast.py >cast.log 2>&1
