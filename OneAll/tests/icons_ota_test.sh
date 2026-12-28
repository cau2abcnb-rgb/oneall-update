#!/bin/sh
# Kiểm thử (v1.3.0): khi OTA cài bản mới, file icon người dùng thả vào icons/ được GIỮ LẠI,
# còn icons/default/ và các file gói mới được cập nhật. Chạy thẳng hàm copy_items lấy từ scripts/ota.sh.
# Dùng (từ thư mục OneAll/):  sh tests/icons_ota_test.sh
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
check(){ if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "PASS $1"; else FAIL=$((FAIL+1)); echo "FAIL $1"; fi; }

# Lấy đúng is_userdata và copy_items từ ota.sh (không sao chép logic)
sed -n '/^is_userdata(){/p' "$ROOT/scripts/ota.sh" > "$TMP/fn.sh"
sed -n '/^copy_items(){/,/^cleanup_new(){/p' "$ROOT/scripts/ota.sh" | sed '$d' >> "$TMP/fn.sh"
grep -q '^copy_items(){' "$TMP/fn.sh" || { echo "FAIL không tìm thấy copy_items trong ota.sh"; exit 1; }
cleanup_new(){ for p in "$1"/*.oneall_new; do [ -e "$p" ] && rm -rf "$p"; done; }

# Gói mới (nguồn)
PKG="$TMP/pkg"; mkdir -p "$PKG/icons/default"
echo "README mới" > "$PKG/icons/README.txt"
echo "game mới" > "$PKG/icons/default/game.png"
echo "binary mới" > "$PKG/oneall"
echo "2.0" > "$PKG/VERSION"

# Máy đang cài (đích): có icon người dùng
APP="$TMP/app"; mkdir -p "$APP/icons/default" "$APP/.ota"
echo "README cũ" > "$APP/icons/README.txt"
echo "game cũ" > "$APP/icons/default/game.png"
echo "icon riêng RetroArch" > "$APP/icons/RetroArch.png"
echo "icon nhóm tự chọn" > "$APP/icons/nhom-game.png"
echo "binary cũ" > "$APP/oneall"
echo "1.3.0" > "$APP/VERSION"
echo "lang=vi" > "$APP/settings.conf"
OTA="$APP/.ota"
. "$TMP/fn.sh"

copy_items "$PKG" "$APP"; rc=$?
check "T1 copy_items thành công" "$([ "$rc" = 0 ] && echo 1 || echo 0)"
check "T2 icon riêng RetroArch.png được giữ nguyên nội dung" "$([ "$(cat "$APP/icons/RetroArch.png" 2>/dev/null)" = "icon riêng RetroArch" ] && echo 1 || echo 0)"
check "T3 icons/nhom-game.png do người dùng chọn được giữ" "$([ "$(cat "$APP/icons/nhom-game.png" 2>/dev/null)" = "icon nhóm tự chọn" ] && echo 1 || echo 0)"
check "T4 icons/default/game.png được cập nhật lên bản mới" "$([ "$(cat "$APP/icons/default/game.png")" = "game mới" ] && echo 1 || echo 0)"
check "T5 README của gói mới thay bản cũ (không bị giữ lại)" "$([ "$(cat "$APP/icons/README.txt")" = "README mới" ] && echo 1 || echo 0)"
check "T6 binary và VERSION được cập nhật" "$([ "$(cat "$APP/oneall")" = "binary mới" ] && [ "$(cat "$APP/VERSION")" = 2.0 ] && echo 1 || echo 0)"
check "T7 settings.conf (dữ liệu người dùng) không bị đụng" "$([ "$(cat "$APP/settings.conf")" = "lang=vi" ] && echo 1 || echo 0)"
check "T8 không còn file tạm .oneall_new hay thư mục .icons_user thừa" "$([ -z "$(ls -A "$APP" | grep -E 'oneall_new$')" ] && [ ! -d "$OTA/icons_user" ] && echo 1 || echo 0)"

echo "--- Kết quả: $PASS đạt, $FAIL lỗi"
[ "$FAIL" = 0 ]
