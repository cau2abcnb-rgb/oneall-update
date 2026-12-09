#!/bin/sh
# Biên dịch One All cho TrimUI Brick (aarch64) bằng Zig.
# Yêu cầu: pip install ziglang ; gói libsdl2-dev (để lấy header SDL2).
# Cách dùng (từ thư mục OneAll/):  sh build_zig.sh
# Kết quả: .zigbuild/oneall. Script tự kiểm tra: không phụ thuộc libstdc++, glibc <= 2.27.
set -eu
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
OUT="${OUT:-$ROOT/.zigbuild}"
ZIG="${ZIG:-python3 -m ziglang}"  # đặt PYTHONPATH nếu ziglang cài ở thư mục khác
TARGET="aarch64-linux-gnu.2.27"
SDLINC="${SDLINC:-/usr/include/SDL2}"
rm -rf "$OUT"; mkdir -p "$OUT/stub" "$OUT/obj"

# 1) Stub libSDL2 chỉ để link (máy thật dùng libSDL2 của firmware).
{
  echo "/* stub để link; không dùng khi chạy */"
  while read -r s; do [ -n "$s" ] && echo "void $s(void){}"; done < "$ROOT/build/sdl_symbols.txt"
} > "$OUT/stub/stub.c"
$ZIG cc -shared -fPIC -target "$TARGET" -Wl,-soname,libSDL2-2.0.so.0 \
    -o "$OUT/stub/libSDL2-2.0.so.0" "$OUT/stub/stub.c"

# 2) Header SDL2. Trên Ubuntu đa kiến trúc, SDL_config.h là wrapper trỏ tới cấu hình x86_64
#    và SDL_cpuinfo.h kéo immintrin.h (không có trên aarch64). Tạo bản sao đã vá cho cross build.
if [ -f "$SDLINC/SDL_config.h" ] && grep -q '_real_SDL_config' "$SDLINC/SDL_config.h"; then
  REAL="$(ls -d /usr/include/*-linux-gnu/SDL2 2>/dev/null | head -n1)"
  rm -rf "$OUT/sdlinc"; mkdir -p "$OUT/sdlinc"; cp -r "$SDLINC" "$OUT/sdlinc/SDL2"
  cp "$REAL/_real_SDL_config.h" "$OUT/sdlinc/SDL2/_real_SDL_config.h"
  cp "$REAL/SDL_config.h" "$OUT/sdlinc/SDL2/SDL_config.h" 2>/dev/null || true
  sed -i 's|^#include <immintrin.h>|/* immintrin bỏ qua khi cross-build */|' "$OUT/sdlinc/SDL2/SDL_cpuinfo.h"
  INC="-I$OUT/sdlinc -I$OUT/sdlinc/SDL2"
else
  INC="-I$SDLINC"
fi

# 3) Biên dịch
CFLAGS="-target $TARGET -O2"
OBJS=""
for f in main ui ui_extra ui_settings ui_wifi ui_bg ui_bird ui_ai bird_logic guard wifi verify app_manager system_monitor pngdec jpegdec imagefile iconstyle i18n; do
  $ZIG c++ $CFLAGS -std=c++17 -Wall -Wextra -I"$ROOT/src" $INC -c "$ROOT/src/$f.cpp" -o "$OUT/obj/$f.o"
  OBJS="$OBJS $OUT/obj/$f.o"
done
for f in monocypher monocypher-ed25519; do
  $ZIG cc $CFLAGS -I"$ROOT/src/third_party" -c "$ROOT/src/third_party/$f.c" -o "$OUT/obj/$f.o"
  OBJS="$OBJS $OUT/obj/$f.o"
done

# 4) Link (dynamic SDL2 từ stub, các phần còn lại tĩnh theo mặc định của Zig)
$ZIG c++ -target "$TARGET" -O2 -s -o "$OUT/oneall" $OBJS "$OUT/stub/libSDL2-2.0.so.0"

# 5) Kiểm tra phụ thuộc theo đúng cam kết trong README
NEEDED="$(readelf -d "$OUT/oneall" | grep NEEDED || true)"
GLIBC_MAX="$(readelf -sW --dyn-syms "$OUT/oneall" | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -n1)"
echo "$NEEDED"
echo "GLIBC tối đa: $GLIBC_MAX"
if readelf -sW --dyn-syms "$OUT/oneall" | grep -q GLIBCXX; then echo "LỖI: phụ thuộc libstdc++"; exit 1; fi
MINOR="$(echo "$GLIBC_MAX" | sed "s/^GLIBC_2\.\([0-9]*\).*/\1/")"
if [ -z "$MINOR" ] || [ "$MINOR" -gt 27 ]; then echo "LỖI: glibc $GLIBC_MAX > 2.27"; exit 1; fi
file "$OUT/oneall"
echo "XONG: $OUT/oneall (chưa chạy trên thiết bị thật)"
