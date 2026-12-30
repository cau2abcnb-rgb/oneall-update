#!/bin/sh
# Biên dịch chương trình màn hình chờ (aarch64, tĩnh). Cần: pip install ziglang
set -eu
cd "$(dirname -- "$0")/.."
${ZIG:-python3 -m ziglang} c++ -target aarch64-linux-musl -static -O2 -s -std=c++17 -o dongho/dongho dongho/dongho.cpp src/imagefile.cpp src/pngdec.cpp src/jpegdec.cpp
