#!/bin/sh
# Dịch chimbay cho TrimUI Brick (aarch64, tĩnh). Cần: pip install ziglang
# Chạy từ bất kỳ đâu:  sh chimbay/build.sh   -> ghi đè chimbay/chimbay
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
ZIG="${ZIG:-python3 -m ziglang}"
T="-target aarch64-linux-musl -O2"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
$ZIG cc $T -Wall -Wextra -Wno-misleading-indentation -Wno-unused-function -c "$HERE/chimbay.c" -o "$TMP/chimbay.o"
$ZIG c++ $T -std=c++17 -c "$HERE/pngload.cpp" -o "$TMP/pngload.o"
$ZIG c++ $T -std=c++17 -c "$HERE/../src/pngdec.cpp" -o "$TMP/pngdec.o"
$ZIG c++ -target aarch64-linux-musl -static -s -o "$HERE/chimbay" "$TMP/chimbay.o" "$TMP/pngload.o" "$TMP/pngdec.o" -lm
chmod +x "$HERE/chimbay"
file "$HERE/chimbay" 2>/dev/null || true
