#!/bin/sh
# Kiểm tra bản phát hành One All (chạy được trên máy tính lẫn trong GitHub Actions, không cần thiết bị ARM).
#   sh tools/check_release.sh [--tag v1.4.1]        kiểm tra mã nguồn: phiên bản đồng nhất, file cần có, cú pháp
#   sh tools/check_release.sh --zip oneall_update.zip   kiểm tra gói OTA đã đóng: cấu trúc, ELF AArch64, phiên bản trong binary, dung lượng
# Thoát 0 nếu đạt, 1 nếu có lỗi.
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TAG=""; ZIP=""
while [ $# -gt 0 ]; do case "$1" in --tag) TAG="$2"; shift 2;; --zip) ZIP="$2"; shift 2;; *) echo "tham số lạ: $1"; exit 1;; esac; done
FAIL=0
WARN=0
ok(){ echo "  ok   $*"; }
bad(){ echo "  LỖI  $*"; FAIL=$((FAIL+1)); }
warn(){ echo "  CẢNH BÁO  $*"; WARN=$((WARN+1)); }
VER=$(head -n1 "$ROOT/VERSION" 2>/dev/null | tr -d ' \r\n')
echo "$VER" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' && ok "VERSION = $VER" || { bad "VERSION không hợp lệ: '$VER'"; exit 1; }

if [ -z "$ZIP" ]; then
  echo "== Phiên bản đồng nhất"
  H=$(sed -n 's/^#define ONEALL_VERSION "\(.*\)"/\1/p' "$ROOT/src/common.hpp" | head -n1)
  [ "$H" = "$VER" ] && ok "src/common.hpp = $H" || bad "src/common.hpp ($H) khác VERSION ($VER)"
  C=$(sed -n 's/.*"label"[^"]*"[^"]*v\([0-9.]*\)".*/\1/p' "$ROOT/config.json" | head -n1)
  [ "$C" = "$VER" ] && ok "config.json label = v$C" || bad "config.json label (v$C) khác VERSION ($VER)"
  head -n1 "$ROOT/README.md" | grep -q "v$VER" && ok "README.md tiêu đề v$VER" || bad "README.md dòng đầu không ghi v$VER"
  grep -q "^## v$VER\([ ]\|$\)" "$ROOT/CHANGELOG.md" && ok "CHANGELOG có mục v$VER" || bad "CHANGELOG.md thiếu mục '## v$VER'"
  [ "$(grep -c "^## v$VER\([ ]\|$\)" "$ROOT/CHANGELOG.md")" -le 1 ] && ok "CHANGELOG chỉ có 1 mục v$VER" || bad "CHANGELOG có nhiều hơn 1 mục v$VER (ghi chú phát hành sẽ thiếu)"
  if [ -n "$TAG" ]; then [ "${TAG#v}" = "$VER" ] && ok "tag $TAG khớp VERSION" || bad "tag $TAG khác VERSION ($VER)"; fi

  echo "== File cần có"
  for f in launch.sh config.json icon.png build_zig.sh build/sdl_symbols.txt src/main.cpp src/ui_guard.cpp src/birdflight.hpp tests/bird_alert_test.cpp assets/bird/bird_talk.png scripts/ota.sh scripts/guard.sh guard.conf.example assets/bird/bird_happy.png assets/bird/bird_sad.png assets/bird/bird_bored.png assets/bird/bird_think.png assets/bird/bird_blink.png scripts/relax.sh scripts/fw.sh dongho/dongho.cpp dongho/clockface.hpp dongho/weathericon.hpp dongho/start.sh dongho/weather.sh dongho/build.sh assets/DejaVuSans-Bold.ttf \
           Relax/RetroBooks/launch.sh Relax/RetroBooks/main.py Relax/RetroBooks/python/bin/python3 Relax/RetroBooks/font.ttf Relax/TikTokLite/launch.sh Relax/TikTokLite/api.py Relax/TikTokLite/ui.py Relax/TikTokLite/.relax_stamp Relax/TikTokLite/VERSION \
           Relax/TikTokLite/bin/mpv Relax/TikTokLite/pylib/pygame/__init__.py Relax/TikTokLite/pylib/PIL/__init__.py \
           Relax/TikTokLite/fonts/Roboto-Regular.ttf Relax/TikTokLite/TikTok_Cau2abc/launch.sh Relax/TikTokLite/TikTok_Cau2abc/bricktok.elf Relax/TikTokLite/TikTok_Cau2abc/bricktok-resolver Relax/TikTokLite/TikTok_Cau2abc/bricktok-resolver.sha256 Relax/GiaiTri/launch.sh Relax/GiaiTri/ui.py Relax/GiaiTri/lang.py Relax/GiaiTri/archsearch.py Relax/GiaiTri/ytapi.py Relax/GiaiTri/ytplay.py Relax/GiaiTri/relay.py Relax/GiaiTri/sources.json Relax/GiaiTri/mpv.conf; do
    [ -e "$ROOT/$f" ] && ok "$f" || bad "thiếu $f"; done
  for m in happy blink sad bored think talk; do for k in rong phuong; do [ -f "$ROOT/assets/bird/${k}_$m.png" ] && ok "assets/bird/${k}_$m.png" || bad "thiếu assets/bird/${k}_$m.png (biểu cảm rồng/phượng)"; done; done
  for f in chimbay/skin.default tools/make_bird_skins.py tools/make_phuong_from_image.py tests/skin_test.sh tests/skin_app_test.cpp tests/ota_skin_test.sh; do [ -e "$ROOT/$f" ] && ok "có $f" || bad "thiếu $f"; done
  [ ! -e "$ROOT/chimbay/skin" ] && ok "chimbay/skin không nằm trong mã nguồn" || bad "chimbay/skin không được nằm trong gói (xóa file lựa chọn của người dùng)"

  echo "== TikTok Cau2abc đi kèm TikTok Lite"
  NX="$ROOT/Relax/TikTokLite/TikTok_Cau2abc"
  sh -n "$NX/launch.sh" 2>/dev/null && ok "Cau2abc launch.sh cú pháp sh" || bad "Cau2abc launch.sh lỗi cú pháp"
  grep -q 'BT_DATA_DIR' "$NX/launch.sh" && grep -q 'start-action' "$NX/launch.sh" && ok "Cau2abc launch.sh đã vá (BT_DATA_DIR + start-action)" || bad "Cau2abc launch.sh chưa vá (thiếu BT_DATA_DIR/start-action)"
  [ "$(sha256sum "$NX/bricktok-resolver" | cut -d' ' -f1)" = "$(cut -d' ' -f1 "$NX/bricktok-resolver.sha256")" ] && ok "bricktok-resolver khớp sha256" || bad "bricktok-resolver KHÔNG khớp sha256"
  [ -d "$NX/userdata" ] && bad "Cau2abc có thư mục userdata (dữ liệu người dùng)" || ok "Cau2abc không chứa userdata"
  echo "== Cú pháp"
  for s in launch.sh install.sh uninstall.sh scripts/*.sh dongho/*.sh Relax/TikTokLite/launch.sh Relax/GiaiTri/launch.sh; do
    [ -f "$ROOT/$s" ] || continue; sh -n "$ROOT/$s" 2>/dev/null && ok "sh -n $s" || bad "cú pháp lỗi: $s"; done
  if command -v python3 >/dev/null 2>&1; then
    for p in "$ROOT"/Relax/TikTokLite/*.py "$ROOT"/Relax/GiaiTri/*.py; do
      python3 -c "import ast,sys; ast.parse(open(sys.argv[1],encoding='utf-8').read())" "$p" 2>/dev/null && ok "python $(basename "$p")" || bad "python lỗi cú pháp: $p"; done
  fi
  echo "== Stamp TikTokLite"
  grep -Eq '^relax-[0-9]+$' "$ROOT/Relax/TikTokLite/.relax_stamp" && ok ".relax_stamp = $(cat "$ROOT/Relax/TikTokLite/.relax_stamp")" || bad ".relax_stamp sai định dạng"
else
  echo "== Gói $ZIP"
  [ -s "$ZIP" ] || { bad "không có file $ZIP"; exit 1; }
  SIZE=$(wc -c < "$ZIP" | tr -d ' ')
  if [ "$SIZE" -ge 150000000 ]; then bad "gói $SIZE byte vượt giới hạn tải 150 MB của ota.sh (máy sẽ không cập nhật được qua OTA)"
  elif [ "$SIZE" -gt 140000000 ]; then warn "gói $SIZE byte còn dưới giới hạn tải 150 MB của ota.sh nhưng đã sát (khuyến nghị <= 140 MB): thêm nội dung nữa sẽ vượt"
  else ok "dung lượng $SIZE byte (giới hạn tải của One All 150 MB)"; fi
  unzip -tq "$ZIP" >/dev/null 2>&1 && ok "unzip -t sạch" || bad "gói zip hỏng"
  T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; unzip -q "$ZIP" -d "$T" || { bad "không giải nén được"; exit 1; }
  P="$T/OneAll"; [ -d "$P" ] || { bad "thiếu thư mục gốc OneAll/ trong gói"; exit 1; }
  for f in oneall launch.sh VERSION config.json scripts/ota.sh scripts/relax.sh Relax/TikTokLite/launch.sh Relax/TikTokLite/bin/mpv Relax/TikTokLite/pylib/pygame/__init__.py Relax/GiaiTri/launch.sh Relax/GiaiTri/ui.py; do
    [ -e "$P/$f" ] && ok "có $f" || bad "gói thiếu $f"; done
  [ "$(head -n1 "$P/VERSION" | tr -d ' \r\n')" = "$VER" ] && ok "VERSION trong gói = $VER" || bad "VERSION trong gói khác $VER"
  # binary: ELF, AArch64 (e_machine 0xb7), mang đúng số phiên bản (bắt lỗi quên build: binary cũ 1.2.8 vẫn nằm trong cây mã nguồn)
  M=$(od -An -tx1 -j0 -N4 "$P/oneall" | tr -d ' \n'); A=$(od -An -tx1 -j18 -N1 "$P/oneall" | tr -d ' \n')
  [ "$M" = "7f454c46" ] && [ "$A" = "b7" ] && ok "oneall là ELF AArch64" || bad "oneall không phải ELF AArch64"
  grep -aq "One All - v$VER" "$P/oneall" && ok "binary ghi đúng 'One All - v$VER'" || bad "binary KHÔNG chứa 'One All - v$VER' (binary cũ, chưa build lại?)"
  [ -x "$P/oneall" ] && ok "oneall có quyền chạy" || bad "oneall thiếu quyền chạy"
  [ -x "$P/Relax/TikTokLite/bin/mpv" ] && ok "mpv có quyền chạy" || bad "bin/mpv thiếu quyền chạy"
  { [ ! -e "$P/chimbay/skin" ] && [ -f "$P/chimbay/skin.default" ]; } && ok "gói kèm chimbay/skin.default, không kèm chimbay/skin" || bad "gói kèm chimbay/skin hoặc thiếu chimbay/skin.default (chép đè sẽ reset con vật đã chọn)"
  for x in launch.sh bricktok.elf bricktok-resolver; do [ -x "$P/Relax/TikTokLite/TikTok_Cau2abc/$x" ] && ok "Cau2abc $x có quyền chạy" || bad "Cau2abc $x thiếu quyền chạy"; done
  if find "$P" \( -name __pycache__ -o -name '*.pyc' -o -name '*.log' -o -name .zigbuild -o -name 'ota.conf' -o -name 'guard.conf' -o -name '.guard' -o -name 'wifi.conf' -o -name 'settings.conf' -o -name '*.key' \) | grep -q .; then
    bad "gói chứa file không nên có (pycache/log/cấu hình riêng/khóa)"; find "$P" \( -name __pycache__ -o -name '*.pyc' -o -name '*.log' -o -name '*.key' \) | head -5
  else ok "không có file rác/khóa/cấu hình riêng"; fi
  [ -d "$P/Relax/TikTokLite/cache" ] && bad "gói chứa Relax/TikTokLite/cache" || ok "không có cache TikTok"
fi
echo
[ "$FAIL" -eq 0 ] && { echo "KẾT QUẢ: đạt$([ "$WARN" -gt 0 ] && echo " (có $WARN cảnh báo)")"; exit 0; } || { echo "KẾT QUẢ: $FAIL lỗi"; exit 1; }
