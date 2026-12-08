#!/bin/sh
# Kiểm thử Fix FW (v1.6.10): nhận diện firmware, kiểm tra, sửa, và vòng tự sửa trong launch.sh. Thư mục thẻ SD giả, không cần ARM.
# Dùng (từ thư mục OneAll/):  sh tests/fw_test.sh
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
check(){ if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "PASS $1"; else FAIL=$((FAIL+1)); echo "FAIL $1 ${3:-}"; fi; }
has(){ printf '%s' "$1" | grep -q -- "$2" && echo 1 || echo 0; }
unset ONEALL_SD ONEALL_HOME ONEALL_APPS_ROOT ONEALL_FWTRY ONEALL_RETRY SDL_RENDER_DRIVER

# world <tên> <thư mục app dưới SD>: dựng thẻ SD giả với One All đã cài
world(){
  W="$TMP/$1"; rm -rf "$W"; SD="$W/SD"; mkdir -p "$W/usr/trimui/lib" "$SD"
  APPREL="${2:-Apps}"; A="$SD/$APPREL/ONE_ALL"; mkdir -p "$A/scripts"
  cp "$ROOT/scripts/fw.sh" "$A/scripts/fw.sh"; cp "$ROOT/launch.sh" "$A/launch.sh"; echo 1.6.10 > "$A/VERSION"
  printf '{\n "label":"x",\n "launch":"launch.sh"\n}\n' > "$A/config.json"
  printf '#!/bin/sh\necho oneall-ok\nexit 0\n' > "$A/oneall"; chmod +x "$A/oneall" "$A/launch.sh" "$A/scripts/fw.sh"
  export ONEALL_SD="$SD" ONEALL_USR="$W/usr/trimui" ONEALL_HOME="$A"
}
fw(){ sh "$A/scripts/fw.sh" "$@" 2>&1; }

# ---- 1. nhận diện
world stock Apps; o="$(fw env)"
check "Stock: nhận diện TrimUI Stock" "$(has "$o" 'FW_ID=stock')" "$o"
check "Stock: kiểu app config.json" "$(has "$o" 'STYLE=config')"
check "Stock: thư mục app = Apps" "$(has "$o" "APPS_ROOT=$SD/Apps")"
echo "1.1.1" > "$W/usr/trimui/version"; o="$(fw env)"
check "Stock: đọc phiên bản" "$(has "$o" 'FW_VER=1.1.1')" "$o"

world crossmix Apps; mkdir -p "$SD/System"; : > "$SD/System/CrossMix-OS_v1.3.0.txt"; o="$(fw env)"
check "CrossMix: nhận diện qua tên file" "$(has "$o" 'FW_ID=crossmix')" "$o"
check "CrossMix: đọc phiên bản 1.3.0" "$(has "$o" 'FW_VER=1.3.0')" "$o"
check "CrossMix: họ stock, config.json" "$(has "$o" 'FW_FAMILY=stock')"

world crossmix2 Apps; echo "Welcome to CrossMix-OS" > "$SD/readme.txt"; o="$(fw env)"
check "CrossMix: nhận diện qua nội dung ghi chú" "$(has "$o" 'FW_ID=crossmix')" "$o"

world stockmix Apps; mkdir -p "$SD/System"; : > "$SD/System/StockMix_v2.0"; o="$(fw env)"
check "StockMix: nhận diện qua tên" "$(has "$o" 'FW_ID=stockmix')" "$o"
world stockmix2 Apps; echo "Stock OS Mix by someone" > "$SD/README.txt"; o="$(fw env)"
check "StockMix: nhận diện 'Stock OS Mix' trong ghi chú" "$(has "$o" 'FW_ID=stockmix')" "$o"

world mixos Apps; : > "$SD/MixOS_1.0.zip.txt"; o="$(fw env)"
check "MixOS: nhận diện qua tên" "$(has "$o" 'FW_ID=mixos')" "$o"

world nextui Tools/tg5040; rm -rf "$SD/Tools/tg5040/ONE_ALL"; A="$SD/Tools/tg5040/OneAll.pak"; mkdir -p "$A/scripts" "$SD/.system/tg5040"
cp "$ROOT/scripts/fw.sh" "$A/scripts/"; cp "$ROOT/launch.sh" "$A/"; echo 1.6.10 > "$A/VERSION"; printf '#!/bin/sh\nexit 0\n' > "$A/oneall"; chmod +x "$A/oneall" "$A/launch.sh"
echo "NextUI v6.5.0" > "$SD/.system/version.txt"; export ONEALL_HOME="$A"; o="$(fw env)"
check "NextUI: nhận diện" "$(has "$o" 'FW_ID=nextui')" "$o"
check "NextUI: phiên bản từ version.txt" "$(has "$o" 'FW_VER=NextUI v6.5.0')" "$o"
check "NextUI: kiểu app .pak" "$(has "$o" 'STYLE=pak')"
check "NextUI: SD suy ra từ vị trí .pak" "$(has "$o" "SD=$SD")" "$o"

world minui Tools/tg5040; A="$SD/Tools/tg5040/OneAll.pak"; mkdir -p "$A/scripts" "$SD/.system"; cp "$ROOT/scripts/fw.sh" "$A/scripts/"; echo "MinUI-20240101-0" > "$SD/.system/version.txt"; export ONEALL_HOME="$A"
o="$(fw env)"; check "MinUI: nhận diện MinUI (không nhầm NextUI)" "$(has "$o" 'FW_ID=minui')" "$o"

world spruce App; mkdir -p "$SD/spruce"; echo "4.1.0" > "$SD/spruce/spruce"; o="$(fw env)"
check "SpruceOS: nhận diện" "$(has "$o" 'FW_ID=spruce')" "$o"
check "SpruceOS: phiên bản" "$(has "$o" 'FW_VER=4.1.0')" "$o"
check "SpruceOS: thư mục app = App (số ít)" "$(has "$o" "APPS_ROOT=$SD/App")" "$o"

world unknown Apps; rm -rf "$W/usr"; export ONEALL_USR="$W/none"; mv "$SD/Apps/ONE_ALL" "$SD/Zed"; rm -rf "$SD/Apps"; A="$SD/Zed"; export ONEALL_HOME="$A"
o="$(fw env)"; check "Không rõ: FW_ID=unknown, không crash" "$(has "$o" 'FW_ID=unknown')" "$o"
o="$(fw detect)"; check "Không rõ: hướng dẫn gửi báo cáo" "$(has "$o" 'oneall_fw_report.txt')"

# ---- 2. kiểm tra + sửa: Stock, file bị CRLF, mất quyền chạy, mất config.json
world fix Apps
printf '#!/bin/sh\r\necho hi\r\n' > "$A/launch.sh"; chmod -x "$A/launch.sh" "$A/oneall"; rm -f "$A/config.json"
o="$(fw check)"
check "check: báo CRLF" "$(has "$o" 'launch.sh có ký tự CR')" "$o"
check "check: báo thiếu config.json" "$(has "$o" 'config.json thiếu')" "$o"
check "check: báo oneall thiếu quyền" "$(has "$o" 'oneall thiếu quyền chạy')"
o="$(fw fix)"
check "fix: xóa CR" "$(has "$o" 'xóa ký tự CR trong launch.sh')" "$o"
[ "$(grep -c "$(printf '\r')" "$A/launch.sh")" = 0 ] && check "fix: file launch.sh sạch CR (xác nhận)" 1 || check "fix: file launch.sh sạch CR (xác nhận)" 0
check "fix: chmod +x oneall" "$([ -x "$A/oneall" ] && echo 1 || echo 0)"
check "fix: chmod +x launch.sh" "$([ -x "$A/launch.sh" ] && echo 1 || echo 0)"
check "fix: tạo lại config.json có launch" "$(grep -q '"launch"' "$A/config.json" && echo 1 || echo 0)"
check "fix: ghi .fw/env.sh với thư mục app" "$(grep -q "ONEALL_APPS_ROOT=\"$SD/Apps\"" "$A/.fw/env.sh" && echo 1 || echo 0)"
o="$(fw fix)"
[ "$(has "$o" 'xóa ký tự CR')" = 0 ] && check "fix: lần 2 không còn CR" 1 || check "fix: lần 2 không còn CR" 0
o="$(fw check)"; check "check sau fix: không còn [LỖI] về CRLF/config" "$([ "$(has "$o" 'có ký tự CR')" = 0 ] && [ "$(has "$o" 'config.json thiếu')" = 0 ] && echo 1 || echo 0)" "$o"

# ---- 3. NextUI: tạo OneAll.pak, thư mục Tools/<máy>
world nx Tools/tg5040; rm -rf "$SD/Tools/tg5040/ONE_ALL"; mkdir -p "$SD/.system/tg5040" "$SD/Apps/ONE_ALL/scripts"
A="$SD/Apps/ONE_ALL"; cp "$ROOT/scripts/fw.sh" "$A/scripts/"; cp "$ROOT/launch.sh" "$A/"; echo 1.6.10 > "$A/VERSION"; : > "$A/oneall"; chmod +x "$A/oneall" "$A/launch.sh"
echo "NextUI v6" > "$SD/.system/version.txt"; export ONEALL_HOME="$A"
o="$(fw check)"; check "NextUI check: báo thiếu OneAll.pak" "$(has "$o" 'chưa có OneAll.pak')" "$o"
o="$(fw fix)"; check "NextUI fix: tạo Tools/tg5040/OneAll.pak/launch.sh" "$([ -x "$SD/Tools/tg5040/OneAll.pak/launch.sh" ] && echo 1 || echo 0)" "$o"
check "NextUI fix: pak trỏ đúng launch.sh của One All" "$(grep -q "$A/launch.sh" "$SD/Tools/tg5040/OneAll.pak/launch.sh" && echo 1 || echo 0)"
o="$(fw check)"; check "NextUI check sau fix: có OneAll.pak" "$(has "$o" 'có Tools/tg5040/OneAll.pak/launch.sh')" "$o"

# ---- 4. thư viện SDL: tìm được ở thư mục firmware
world lib Apps; mkdir -p "$SD/.system/tg5040/lib"; : > "$SD/.system/tg5040/lib/libSDL2-2.0.so.0"; : > "$W/usr/trimui/lib/libSDL2-2.0.so.0"
o="$(fw env)"; check "SDL: thấy libSDL2 trong lib của firmware" "$(has "$o" 'SDL_DIRS=.*trimui/lib')" "$o"
fw fix >/dev/null; check "SDL: fix ghi ONEALL_LD_EXTRA" "$(grep -q 'ONEALL_LD_EXTRA=' "$A/.fw/env.sh" && echo 1 || echo 0)"

# ---- 5. launch.sh tự khớp thư mục app/thẻ SD (không cố định /mnt/SDCARD/Apps)
for rel in Apps App; do
  world launch_$rel $rel; unset ONEALL_SD ONEALL_APPS_ROOT
  cat > "$A/oneall" <<'EOS'
#!/bin/sh
[ "${1:-}" = "--wifi-status" ] && exit 0
echo "APPS_ROOT=$ONEALL_APPS_ROOT SD=$ONEALL_SD"
exit 0
EOS
  chmod +x "$A/oneall"; sh "$A/launch.sh" >/dev/null 2>&1
  check "launch.sh ($rel): ONEALL_APPS_ROOT = thư mục chứa One All" "$(grep -q "APPS_ROOT=$SD/$rel " "$A/oneall.log" && echo 1 || echo 0)" "$(cat "$A/oneall.log")"
  check "launch.sh ($rel): ONEALL_SD suy ra đúng" "$(grep -q "SD=$SD\$" "$A/oneall.log" && echo 1 || echo 0)"
  check "launch.sh ($rel): bản sao log ghi vào gốc thẻ SD đúng" "$([ -f "$SD/oneall_debug.log" ] && echo 1 || echo 0)"
done

# ---- 6. vòng tự sửa: One All thoát sớm, chỉ chạy được khi vẽ phần mềm
world ladder Apps; unset ONEALL_SD ONEALL_APPS_ROOT SDL_RENDER_DRIVER
cat > "$A/oneall" <<'EOS'
#!/bin/sh
[ "${1:-}" = "--wifi-status" ] && exit 0
if [ "${SDL_RENDER_DRIVER:-}" = software ]; then echo "ve-phan-mem-ok"; exit 0; fi
echo "khong tao duoc cua so"; exit 2
EOS
chmod +x "$A/oneall"; sh "$A/launch.sh" >/dev/null 2>&1; rc=$?
check "ladder: cuối cùng chạy được (rc=0)" "$([ $rc = 0 ] && echo 1 || echo 0)" "rc=$rc"
check "ladder: log ghi 2 lần tự Fix FW" "$([ "$(grep -c 'tự Fix FW lần' "$A/oneall.log")" = 2 ] && echo 1 || echo 0)" "$(cat "$A/oneall.log")"
check "ladder: lần cuối vẽ phần mềm" "$(grep -q 've-phan-mem-ok' "$A/oneall.log" && echo 1 || echo 0)"
check "ladder: cấu hình thử được xác nhận (# confirmed)" "$(grep -q '^# confirmed' "$A/.fw/env.sh" && echo 1 || echo 0)" "$(cat "$A/.fw/env.sh")"
check "ladder: lần mở sau dùng ngay SDL_RENDER_DRIVER=software" "$(rm -f "$A/oneall.log.1"; sh "$A/launch.sh" >/dev/null 2>&1; grep -q 've-phan-mem-ok' "$A/oneall.log" && echo 1 || echo 0)"

# ---- 7. thất bại hoàn toàn: dừng sau 2 lần, ghi báo cáo, bỏ cấu hình thử
world giveup Apps; unset ONEALL_SD ONEALL_APPS_ROOT SDL_RENDER_DRIVER
printf '#!/bin/sh\n[ "${1:-}" = "--wifi-status" ] && exit 0\necho hong; exit 3\n' > "$A/oneall"; chmod +x "$A/oneall"
sh "$A/launch.sh" >/dev/null 2>&1; rc=$?
check "giveup: trả mã lỗi gốc (3), không lặp vô hạn" "$([ $rc = 3 ] && echo 1 || echo 0)" "rc=$rc"
check "giveup: ghi oneall_fw_report.txt" "$([ -s "$SD/oneall_fw_report.txt" ] && echo 1 || echo 0)"
check "giveup: không giữ cấu hình thử" "$(grep -q 'SDL_RENDER_DRIVER' "$A/.fw/env.sh" 2>/dev/null && echo 0 || echo 1)"
check "giveup: báo cáo có mục oneall.log" "$(grep -q 'oneall.log' "$SD/oneall_fw_report.txt" && echo 1 || echo 0)"

# ---- 8. thoát sớm NHƯNG thành công (B ngay) hoặc lệnh phụ: KHÔNG kích hoạt vòng sửa
world quick Apps; unset ONEALL_SD ONEALL_APPS_ROOT
printf '#!/bin/sh\n[ "${1:-}" = "--wifi-status" ] && exit 0\nexit 0\n' > "$A/oneall"; chmod +x "$A/oneall"
sh "$A/launch.sh" >/dev/null 2>&1
check "thoát rc=0 nhanh: không chạy Fix FW" "$(grep -q 'tự Fix FW' "$A/oneall.log" && echo 0 || echo 1)"
check "thoát rc=0 nhanh: không có cấu hình thử (# trial)" "$(grep -q '^# trial' "$A/.fw/env.sh" 2>/dev/null && echo 0 || echo 1)"

# ---- 9. ONE_ALL_RESTORE chạy Fix FW cho One All
world rest Apps; mkdir -p "$SD/Apps/ONE_ALL_RESTORE"; cp "$ROOT/../ONE_ALL_RESTORE/launch.sh" "$SD/Apps/ONE_ALL_RESTORE/" 2>/dev/null
printf '#!/bin/sh\r\nexit 0\r\n' > "$A/launch.sh"; chmod -x "$A/launch.sh"
if [ -f "$SD/Apps/ONE_ALL_RESTORE/launch.sh" ]; then
  sh "$SD/Apps/ONE_ALL_RESTORE/launch.sh" >/dev/null 2>&1
  check "RESTORE: đã chạy Fix FW (xóa CR trong launch.sh của One All)" "$([ "$(grep -c "$(printf '\r')" "$A/launch.sh")" = 0 ] && echo 1 || echo 0)"
  check "RESTORE: restore.log có phần Fix FW" "$(grep -q 'Fix FW' "$SD/Apps/ONE_ALL_RESTORE/restore.log" && echo 1 || echo 0)"
else echo "BỎ QUA: không thấy ../ONE_ALL_RESTORE (chạy trong cây repo đầy đủ)"; fi

# ---- 10. tools.sh có lệnh fw*
world tl Apps; cp "$ROOT/scripts/tools.sh" "$A/scripts/"
for c in fwdetect fwcheck fwfix fwreport; do o="$(sh "$A/scripts/tools.sh" $c 2>&1)"; check "tools.sh $c chạy được" "$([ -n "$o" ] && [ "$(has "$o" 'Lệnh không hợp lệ')" = 0 ] && echo 1 || echo 0)" "$o"; done

# ---- 11. v1.6.1: One All là chính Tools/<máy>/OneAll.pak: Fix KHÔNG được ghi đè launch.sh thật
world selfpak Tools/tg5040; rm -rf "$SD/Apps"; A="$SD/Tools/tg5040/OneAll.pak"; mkdir -p "$A/scripts" "$SD/.system/tg5040"
cp "$ROOT/scripts/fw.sh" "$A/scripts/"; cp "$ROOT/launch.sh" "$A/"; echo 1.6.10 > "$A/VERSION"; printf '#!/bin/sh\n[ "${1:-}" = "--wifi-status" ] && exit 0\necho oneall-ok\nexit 0\n' > "$A/oneall"; chmod +x "$A/oneall" "$A/launch.sh" "$A/scripts/fw.sh"
echo "NextUI v6" > "$SD/.system/version.txt"; export ONEALL_HOME="$A"; unset ONEALL_APPS_ROOT
L0="$(md5sum < "$A/launch.sh")"; fw fix >/dev/null
check "selfpak: fix không ghi đè launch.sh thật" "$([ "$(md5sum < "$A/launch.sh")" = "$L0" ] && echo 1 || echo 0)"
check "selfpak: launch.sh vẫn là One All (không phải shim)" "$(grep -q 'pak do fw.sh tạo' "$A/launch.sh" && echo 0 || echo 1)"
sh "$A/launch.sh" >/dev/null 2>&1; check "selfpak: One All vẫn chạy được sau Fix (ghi trong oneall.log)" "$(grep -q oneall-ok "$A/oneall.log" && echo 1 || echo 0)" "$(cat "$A/oneall.log")"
printf '#!/bin/sh\n[ "${1:-}" = "--wifi-status" ] && exit 0\necho "PAK=$ONEALL_PAK_ROOT"\nexit 0\n' > "$A/oneall"; chmod +x "$A/oneall"
rm -f "$A/oneall.log"; sh "$A/launch.sh" >/dev/null 2>&1
check "selfpak: ONEALL_PAK_ROOT thật = Tools/tg5040 (đo bằng chạy)" "$(grep -qF "PAK=$SD/Tools/tg5040" "$A/oneall.log" && echo 1 || echo 0)" "$(cat "$A/oneall.log")"

# ---- 12. auto: lần đầu tạo hồ sơ, lần sau không làm gì, đổi firmware thì làm lại
world auto Apps; rm -f "$A/.fw/fingerprint"; rm -rf "$A/.fw"
o="$(fw auto)"; check "auto lần đầu: tạo env.sh" "$([ -f "$A/.fw/env.sh" ] && echo 1 || echo 0)"
check "auto lần đầu: ghi vân tay" "$([ -s "$A/.fw/fingerprint" ] && echo 1 || echo 0)"
check "auto lần đầu: có thông báo tự nhận diện" "$(has "$o" 'tự nhận diện')" "$o"
o="$(fw auto)"; check "auto lần sau (không đổi): im lặng, không Fix" "$([ -z "$o" ] && echo 1 || echo 0)" "$o"
echo "1.2.0" > "$W/usr/trimui/version"; o="$(fw auto)"; check "auto: đổi phiên bản firmware thì Fix lại" "$(has "$o" 'tự nhận diện')" "$o"
check "auto: vân tay có phiên bản mới" "$(grep -qF '|1.2.0|' "$A/.fw/fingerprint" && echo 1 || echo 0)" "$(cat "$A/.fw/fingerprint")"
rm -f "$A/config.json"; fw auto >/dev/null; check "auto: khôi phục config.json khi hồ sơ đã có nhưng thiếu file" "$(grep -q '"launch"' "$A/config.json" 2>/dev/null && echo 1 || echo 0)"
# giữ cấu hình đã xác nhận khi Fix lại
printf '# confirmed\nexport SDL_RENDER_DRIVER=software\n' >> "$A/.fw/env.sh"; rm -f "$A/.fw/fingerprint"; fw auto >/dev/null
check "auto: giữ '# confirmed' khi Fix lại" "$(grep -q '^# confirmed' "$A/.fw/env.sh" && echo 1 || echo 0)"

# ---- 13. SpruceOS nhận diện không cần thư mục spruce/ (App/ + .config/)
world spruce2 App; rm -rf "$SD/spruce"; mkdir -p "$SD/.config"; o="$(fw env)"
check "SpruceOS: nhận diện qua App/ + .config/" "$(has "$o" 'FW_ID=spruce')" "$o"
check "SpruceOS: Stock (Apps/) không bị nhầm" "$(world s3 Apps; o="$(fw env)"; has "$o" 'FW_ID=stock')"

# ---- 14. NextUI được chính NextUI khởi chạy (PLATFORM + SDCARD_PATH) dù không có .system/version.txt
world nxenv Tools/h700; rm -rf "$SD/.system"; A="$SD/Tools/h700/OneAll.pak"; mkdir -p "$A/scripts"; cp "$ROOT/scripts/fw.sh" "$A/scripts/"; export ONEALL_HOME="$A" PLATFORM=h700 SDCARD_PATH="$SD"
o="$(fw env)"; check "NextUI env: nhận diện qua PLATFORM/SDCARD_PATH" "$(has "$o" 'FW_ID=minui')" "$o"
check "NextUI env: nền tảng h700 (không rơi về tg5040)" "$(has "$o" 'FW_FAMILY=minui')" "$o"
unset PLATFORM SDCARD_PATH

# ---- 15. Stock Mix: báo rõ là chưa xác minh (chỉ đổi tên hiển thị, cách chạy giống Stock)
world smix Apps; mkdir -p "$SD/System"; : > "$SD/System/StockMix_v2.0"; o="$(fw detect)"
check "StockMix: ghi rõ CHƯA xác minh" "$(has "$o" 'CHƯA xác minh')" "$o"
check "StockMix: vẫn dùng kiểu config.json như Stock" "$(has "$(fw env)" 'STYLE=config')"

# ---- 16. tab Ứng dụng: NextUI ONEALL_PAK_ROOT được khai báo trong launch.sh
check "launch.sh: có ONEALL_PAK_ROOT cho Tools/<máy>/X.pak" "$(grep -q 'ONEALL_PAK_ROOT=' "$ROOT/launch.sh" && echo 1 || echo 0)"

# ---- 17. v1.6.2: dấu CrossMix thật trong /usr/trimui/crossmix-version.txt (thấy trên máy thật)
world cmv Apps; echo "CrossMix-OS v1.4.0" > "$W/usr/trimui/crossmix-version.txt"; o="$(fw env)"
check "CrossMix: nhận diện qua /usr/trimui/crossmix-version.txt" "$(has "$o" 'FW_ID=crossmix')" "$o"
check "CrossMix: đọc phiên bản từ file marker" "$(has "$o" 'FW_VER=CrossMix-OS v1.4.0')" "$o"
check "check: thiếu getconf không còn báo CẢNH BÁO glibc" "$(grep -q 'THÔNG TIN\] không phải glibc' "$ROOT/scripts/fw.sh" && echo 1 || echo 0)"

echo; echo "--- fw_test: $PASS đạt, $FAIL lỗi"
[ "$FAIL" -eq 0 ]
