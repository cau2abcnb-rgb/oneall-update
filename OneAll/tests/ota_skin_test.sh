#!/bin/sh
# Kiểm thử: cập nhật OTA (scripts/ota.sh, hàm copy_items) KHÔNG làm mất lựa chọn con vật / công tắc chim của người dùng.
# Chạy từ thư mục OneAll/:   sh tests/ota_skin_test.sh      (không cần thiết bị ARM, không cần khóa ký)
cd "$(dirname "$0")/.." || exit 2
T=$(mktemp -d /tmp/oneall_otaskin_XXXXXX); trap 'rm -rf "$T"' EXIT
PASS=0; FAIL=0
check(){ if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "  ok   $1"; else FAIL=$((FAIL+1)); echo "  LỖI  $1"; fi; }
b(){ [ "$1" ] && echo 1 || echo 0; }
# nạp đúng các hàm thật từ ota.sh (is_userdata, copy_items, cleanup_new)
eval "$(sed -n '/^is_userdata()/p;/^copy_items()/,/^cleanup_new()/p' scripts/ota.sh)"
OTA="$T/ota"; mkdir -p "$OTA"

mkpkg(){ # $1 = thư mục gói; $2 = nội dung skin kèm gói (rỗng = không kèm)
  rm -rf "$1"; mkdir -p "$1/chimbay"; echo NEW > "$1/oneall"; echo 2.0.7 > "$1/VERSION"; echo NEW > "$1/chimbay/chimbay"; echo rong > "$1/chimbay/skin.default"
  [ -n "$2" ] && echo "$2" > "$1/chimbay/skin"; return 0; }
mkapp(){ # $1 = thư mục app cũ
  rm -rf "$1"; mkdir -p "$1/chimbay"; echo OLD > "$1/oneall"; echo OLD > "$1/chimbay/chimbay"; echo "x=1" > "$1/settings.conf"; }

echo "== OTA giữ lựa chọn người dùng trong chimbay/"
mkpkg "$T/pkg"; mkapp "$T/a1"; echo phuong > "$T/a1/chimbay/skin"
copy_items "$T/pkg" "$T/a1"
check "chọn Phượng: sau cập nhật vẫn là phượng"        "$(b "$(grep -qx phuong "$T/a1/chimbay/skin" && echo y)")"
check "binary chimbay được thay bằng bản mới"           "$(b "$(grep -qx NEW "$T/a1/chimbay/chimbay" && echo y)")"
check "skin.default của gói được cập nhật"             "$(b "$(grep -qx rong "$T/a1/chimbay/skin.default" && echo y)")"
check "không để sót thư mục tạm"                       "$(b "$([ ! -e "$OTA/chim_user" ] && ls "$T/a1" | grep -vq oneall_new && echo y)")"

mkpkg "$T/pkg"; mkapp "$T/a2"; echo chim > "$T/a2/chimbay/skin"
copy_items "$T/pkg" "$T/a2"
check "chọn Chim (skin=chim): vẫn là chim, không bị skin.default=rong đè" "$(b "$(grep -qx chim "$T/a2/chimbay/skin" && echo y)")"

mkpkg "$T/pkg"; mkapp "$T/a3"                       # người dùng chưa từng chọn
copy_items "$T/pkg" "$T/a3"
check "chưa từng chọn: không tự sinh file skin (dùng skin.default của gói)" "$(b "$([ ! -e "$T/a3/chimbay/skin" ] && echo y)")"

mkpkg "$T/pkg" rong; mkapp "$T/a4"; echo phuong > "$T/a4/chimbay/skin"     # gói kiểu cũ có kèm skin=rong
copy_items "$T/pkg" "$T/a4"
check "gói kiểu cũ kèm skin=rong: lựa chọn của người dùng vẫn thắng"       "$(b "$(grep -qx phuong "$T/a4/chimbay/skin" && echo y)")"

mkpkg "$T/pkg"; mkapp "$T/a5"; : > "$T/a5/chimbay/off"; : > "$T/a5/chimbay/nosweep"
copy_items "$T/pkg" "$T/a5"
check "công tắc off (tắt chim) được giữ"               "$(b "$([ -f "$T/a5/chimbay/off" ] && echo y)")"
check "công tắc nosweep (tắt quét) được giữ"           "$(b "$([ -f "$T/a5/chimbay/nosweep" ] && echo y)")"

mkpkg "$T/pkg"; rm -rf "$T/a6"; mkdir -p "$T/a6"     # cài mới hoàn toàn
copy_items "$T/pkg" "$T/a6"
check "cài mới: có skin.default, không có skin"        "$(b "$([ -f "$T/a6/chimbay/skin.default" ] && [ ! -e "$T/a6/chimbay/skin" ] && echo y)")"

mkpkg "$T/pkg"; mkapp "$T/a7"; echo rong > "$T/a7/chimbay/skin"; echo "x=1" > "$T/a7/settings.conf"
copy_items "$T/pkg" "$T/a7"
check "settings.conf và dữ liệu khác không bị ảnh hưởng" "$(b "$(grep -qx 'x=1' "$T/a7/settings.conf" && echo y)")"
echo; echo "ota_skin_test: $PASS đạt, $FAIL lỗi"; [ "$FAIL" -eq 0 ]
