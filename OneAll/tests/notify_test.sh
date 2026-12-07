#!/bin/sh
# Kiểm thử chế độ THÔNG BÁO cập nhật (ota.sh notify, v1.2.9): One All + các app có update.conf. Dùng curl giả, không cần mạng/ARM.
# Dùng (từ thư mục OneAll/):  sh tests/notify_test.sh
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
check(){ if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "PASS $1"; else FAIL=$((FAIL+1)); echo "FAIL $1"; fi; }
# curl giả: đọc "-o <file>" và URL cuối; trả nội dung $WEB/<tên cuối của URL>; không có file => lỗi 22 (như HTTP 404); WEB_OFF=1 => lỗi 7 (mất mạng)
mkdir -p "$TMP/bin" "$TMP/web"
cat > "$TMP/bin/curl" <<'EOS'
#!/bin/sh
out=""; url=""
while [ $# -gt 0 ]; do case "$1" in -o) out="$2"; shift 2;; -*) shift;; *) url="$1"; shift;; esac; done
[ "${WEB_OFF:-0}" = 1 ] && exit 7
f="$WEB/$(basename "$url")"; [ -f "$f" ] || exit 22
[ -n "$out" ] && cp "$f" "$out" || cat "$f"
EOS
chmod +x "$TMP/bin/curl"
export WEB="$TMP/web"; export PATH="$TMP/bin:$PATH"

new_world(){ # $1 = thư mục gốc; tạo Apps/OneAll (bản 1.2.0) và Apps/TikTokLite (bản 1.0)
  W="$1"; rm -rf "$W"; mkdir -p "$W/Apps/OneAll/scripts" "$W/Apps/OneAll/.ota" "$W/Apps/TikTokLite" "$W/Apps/Other"
  cp "$ROOT/scripts/ota.sh" "$W/Apps/OneAll/scripts/ota.sh"; echo 1.2.0 > "$W/Apps/OneAll/VERSION"
  printf '{\n  "label": "One All",\n  "icon": "icon.png",\n  "iconsel": "icon.png",\n  "launch": "launch.sh"\n}\n' > "$W/Apps/OneAll/config.json"
  : > "$W/Apps/OneAll/icon.png"; : > "$W/Apps/OneAll/icon_update.png"
  printf 'OTA_URL=https://example.com/oneall/latest.txt\n' > "$W/Apps/OneAll/ota.conf"
  echo 1.0 > "$W/Apps/TikTokLite/VERSION"; printf 'UPDATE_URL=https://example.com/tt/tiktok.txt\n' > "$W/Apps/TikTokLite/update.conf"
  echo 3.1 > "$W/Apps/Other/VERSION"   # không có update.conf => không được theo dõi
}
notify(){ ONEALL_SD="$1" ONEALL_APPS_ROOT="$1/Apps" sh "$1/Apps/OneAll/scripts/ota.sh" notify >/dev/null 2>&1; echo $?; }

# N1: có bản One All mới + app có bản mới
W="$TMP/n1"; new_world "$W"; printf 'version=1.2.9\nurl=https://example.com/x.zip\n' > "$WEB/latest.txt"; printf 'version=1.1\nurl=https://example.com/t.zip\n' > "$WEB/tiktok.txt"
rc=$(notify "$W")
check "N1 mã thoát 0" "$([ "$rc" = 0 ] && echo 1 || echo 0)"
check "N1 .ota/available ghi 1.2.9" "$([ "$(cut -d'|' -f1 "$W/Apps/OneAll/.ota/available" 2>/dev/null)" = 1.2.9 ] && echo 1 || echo 0)"
check "N1 icon launcher đổi sang icon_update.png" "$(grep -q '"icon": "icon_update.png"' "$W/Apps/OneAll/config.json" && grep -q '"iconsel": "icon_update.png"' "$W/Apps/OneAll/config.json" && echo 1 || echo 0)"
check "N1 config.json vẫn có launch" "$(grep -q '"launch": "launch.sh"' "$W/Apps/OneAll/config.json" && echo 1 || echo 0)"
check "N1 app TikTokLite có bản mới" "$([ "$(cat "$W/Apps/OneAll/.ota/apps_available" 2>/dev/null)" = 'TikTokLite|1.0|1.1' ] && echo 1 || echo 0)"
check "N1 không cài gì (VERSION vẫn 1.2.0)" "$([ "$(cat "$W/Apps/OneAll/VERSION")" = 1.2.0 ] && echo 1 || echo 0)"
check "N1 app không update.conf không bị theo dõi" "$(grep -q '^Other|' "$W/Apps/OneAll/.ota/apps_available" && echo 0 || echo 1)"

# N2: mất mạng -> giữ thông báo cũ, mã thoát 1
rc=$(WEB_OFF=1 notify "$W")
check "N2 mất mạng: mã thoát 1" "$([ "$rc" = 1 ] && echo 1 || echo 0)"
check "N2 giữ thông báo One All cũ" "$([ -s "$W/Apps/OneAll/.ota/available" ] && echo 1 || echo 0)"
check "N2 giữ thông báo app cũ" "$([ -s "$W/Apps/OneAll/.ota/apps_available" ] && echo 1 || echo 0)"

# N3: app đã tự lên 1.1 (cài tay) rồi mất mạng -> chấm đỏ của app tự biến mất (kiểm tra offline)
echo 1.1 > "$W/Apps/TikTokLite/VERSION"; rc=$(WEB_OFF=1 notify "$W")
check "N3 offline: app đã cập nhật thì bỏ thông báo" "$([ ! -s "$W/Apps/OneAll/.ota/apps_available" ] && echo 1 || echo 0)"

# N4: One All đã là bản mới nhất -> xóa thông báo và trả icon thường
printf 'version=1.2.0\nurl=https://example.com/x.zip\n' > "$WEB/latest.txt"; rc=$(notify "$W")
check "N4 mã thoát 0" "$([ "$rc" = 0 ] && echo 1 || echo 0)"
check "N4 xóa .ota/available" "$([ ! -e "$W/Apps/OneAll/.ota/available" ] && echo 1 || echo 0)"
check "N4 trả icon về icon.png" "$(grep -q '"icon": "icon.png"' "$W/Apps/OneAll/config.json" && grep -q '"iconsel": "icon.png"' "$W/Apps/OneAll/config.json" && echo 1 || echo 0)"

# N5: không cấu hình nguồn nào -> mã thoát 3
W="$TMP/n5"; new_world "$W"; rm -f "$W/Apps/OneAll/ota.conf" "$W/Apps/TikTokLite/update.conf"; rc=$(notify "$W")
check "N5 không có nguồn nào: mã thoát 3" "$([ "$rc" = 3 ] && echo 1 || echo 0)"

# N6: apps_update.conf (khai báo tập trung, không sửa thư mục app) + manifest không mới hơn
W="$TMP/n6"; new_world "$W"; rm -f "$W/Apps/TikTokLite/update.conf" "$W/Apps/OneAll/ota.conf"
printf '# ví dụ\nTikTokLite=https://example.com/tt/tiktok.txt\n' > "$W/Apps/OneAll/apps_update.conf"; printf 'version=1.0\n' > "$WEB/tiktok.txt"
rc=$(notify "$W"); check "N6 apps_update.conf: bản bằng nhau => không chấm đỏ" "$([ "$rc" = 0 ] && [ ! -s "$W/Apps/OneAll/.ota/apps_available" ] && echo 1 || echo 0)"
printf 'version=1.0.1\n' > "$WEB/tiktok.txt"; rc=$(notify "$W")
check "N6 apps_update.conf: 1.0.1 > 1.0 => có chấm đỏ" "$([ "$(cat "$W/Apps/OneAll/.ota/apps_available")" = 'TikTokLite|1.0|1.0.1' ] && echo 1 || echo 0)"

# N7: bản trùng bad_version (từng lỗi, đã hoàn tác) không được báo
W="$TMP/n7"; new_world "$W"; printf 'version=1.2.9\n' > "$WEB/latest.txt"; echo 1.2.9 > "$W/Apps/OneAll/.ota/bad_version"; rm -f "$W/Apps/TikTokLite/update.conf"
rc=$(notify "$W"); check "N7 bad_version không được thông báo" "$([ ! -e "$W/Apps/OneAll/.ota/available" ] && echo 1 || echo 0)"

# N8: notify nhường khi đang có cập nhật/kiểm tra tay (khóa .ota/lock)
W="$TMP/n8"; new_world "$W"; printf 'version=1.2.9\n' > "$WEB/latest.txt"; mkdir "$W/Apps/OneAll/.ota/lock"; rc=$(notify "$W")
check "N8 có khóa của kiểm tra tay: notify thoát im lặng, không ghi gì" "$([ "$rc" = 0 ] && [ ! -e "$W/Apps/OneAll/.ota/available" ] && echo 1 || echo 0)"

echo "---- $PASS PASS, $FAIL FAIL"; [ "$FAIL" = 0 ]
