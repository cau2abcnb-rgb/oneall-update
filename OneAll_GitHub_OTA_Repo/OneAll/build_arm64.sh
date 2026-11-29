#!/bin/bash
# Biên dịch One All cho TrimUI Brick (aarch64). Chạy TRONG Ubuntu 20.04 (glibc 2.31) với quyền root.
# Cách dùng trên PC có Docker (từ thư mục chứa OneAll/):
#   docker run --rm -v "$PWD":/work -w /work/OneAll ubuntu:20.04 bash build_arm64.sh
set -eu
export DEBIAN_FRONTEND=noninteractive
dpkg --add-architecture arm64
sed -i -E 's/^deb (http)/deb [arch=amd64] \1/' /etc/apt/sources.list
cat > /etc/apt/sources.list.d/arm64.list <<'L'
deb [arch=arm64] http://ports.ubuntu.com/ubuntu-ports focal main universe
deb [arch=arm64] http://ports.ubuntu.com/ubuntu-ports focal-updates main universe
L
apt-get update -qq
apt-get install -y -qq g++-aarch64-linux-gnu make pkg-config libsdl2-dev:arm64
export PKG_CONFIG_LIBDIR=/usr/lib/aarch64-linux-gnu/pkgconfig:/usr/share/pkgconfig
export PKG_CONFIG_SYSROOT_DIR=/
make clean
make CROSS_COMPILE=aarch64-linux-gnu- LDLIBS="-static-libstdc++ -static-libgcc"
aarch64-linux-gnu-strip --strip-unneeded oneall
file oneall
echo "--- phien ban glibc can thiet (ban cu: toi da 2.27) ---"
aarch64-linux-gnu-objdump -T oneall | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -3
chmod 755 oneall
echo "XONG: OneAll/oneall da duoc tao. Chep de len Apps/ONE_ALL/ tren the SD."
