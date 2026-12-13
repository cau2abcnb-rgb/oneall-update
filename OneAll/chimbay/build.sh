#!/bin/sh
# Dịch chimbay cho TrimUI Brick (aarch64, tĩnh, không phụ thuộc thư viện). Cần: pip install ziglang
# Chạy từ bất kỳ đâu:  sh chimbay/build.sh   -> ghi đè chimbay/chimbay
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ZIG="${ZIG:-python3 -m ziglang}"
$ZIG cc -target aarch64-linux-musl -O2 -static -s -Wall -Wextra -Wno-misleading-indentation \
  -o "$HERE/chimbay.new" "$HERE/chimbay.c" -lm
mv -f "$HERE/chimbay.new" "$HERE/chimbay"
chmod +x "$HERE/chimbay"
file "$HERE/chimbay" 2>/dev/null || true
