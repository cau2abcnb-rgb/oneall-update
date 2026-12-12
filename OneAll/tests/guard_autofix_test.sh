#!/bin/sh
# Kiểm thử TỰ SỬA của Tổng quản (scripts/guard.sh, v1.8.8): bỏ CRLF + cấp quyền chạy cho launch script, luôn sao lưu,
# không ghi đè backup cũ, không đụng file lạ, GUARD_AUTOFIX=0 thì tắt. Chạy: sh tests/guard_autofix_test.sh
cd "$(dirname "$0")/.." || exit 1
T=$(mktemp -d); PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); }
bad(){ FAIL=$((FAIL+1)); echo "FAIL: $1"; }
ck(){ if [ "$1" = 0 ]; then ok; else bad "$2"; fi; }
has(){ grep -q -- "$2" "$1" 2>/dev/null; ck $? "$3"; }
hasnt(){ ! grep -q -- "$2" "$1" 2>/dev/null; ck $? "$3"; }
CR=$(printf '\r')
mk(){ H="$T/H$1"; A="$T/A$1"; rm -rf "$H" "$A"; mkdir -p "$H" "$A"; cp -r scripts "$H/scripts"; echo 9.9.9 > "$H/VERSION"; G="$H/.guard"; mkdir -p "$G"
  for a in CrlfApp ExecApp BakApp GoodApp PathApp; do mkdir -p "$A/$a"; printf '{"label":"%s","launch":"launch.sh"}' "$a" > "$A/$a/config.json"; done
  printf 'echo hi\r\necho bye\r\n' > "$A/CrlfApp/launch.sh"; chmod 644 "$A/CrlfApp/launch.sh"
  printf 'echo ok\n' > "$A/ExecApp/launch.sh"; chmod 644 "$A/ExecApp/launch.sh"
  printf 'echo bak\r\n' > "$A/BakApp/launch.sh"; printf 'ban sao cu cua nguoi dung\r\n' > "$A/BakApp/launch.sh.oneall.bak"
  printf 'echo good\n' > "$A/GoodApp/launch.sh"; chmod 755 "$A/GoodApp/launch.sh"
  printf '{"label":"PathApp","launch":"../escape.sh"}' > "$A/PathApp/config.json"; printf 'echo x\r\n' > "$T/escape.sh"
  export ONEALL_SD="$T" ONEALL_APPS_ROOT="$A"; }

# ---- 1) mặc định BẬT
mk 1; sh "$H/scripts/guard.sh" scan; ck $? "scan chạy được"
[ "$(sh "$A/CrlfApp/launch.sh" | tr '\n' ' ')" = "hi bye " ]; ck $? "CrlfApp chạy ra đúng 'hi bye' (không còn ký tự CR)"
hasnt "$A/CrlfApp/launch.sh" "$CR" "CrlfApp không còn CR"
[ -x "$A/CrlfApp/launch.sh" ]; ck $? "CrlfApp có quyền chạy"
[ -f "$A/CrlfApp/launch.sh.oneall.bak" ]; ck $? "CrlfApp có backup .oneall.bak"
has "$A/CrlfApp/launch.sh.oneall.bak" "$CR" "backup giữ nguyên bản gốc (còn CR)"
[ -x "$A/ExecApp/launch.sh" ]; ck $? "ExecApp được cấp quyền chạy"
[ ! -e "$A/ExecApp/launch.sh.oneall.bak" ]; ck $? "ExecApp (chỉ thiếu quyền) không tạo backup thừa"
[ "$(cat "$A/ExecApp/launch.sh")" = "echo ok" ]; ck $? "ExecApp nội dung không đổi"
has "$A/BakApp/launch.sh" "$CR" "BakApp KHÔNG bị sửa khi đã có backup"
[ "$(cat "$A/BakApp/launch.sh.oneall.bak")" = "ban sao cu cua nguoi dung$CR" ]; ck $? "backup cũ của người dùng không bị ghi đè"
[ ! -e "$A/GoodApp/launch.sh.oneall.bak" ]; ck $? "GoodApp (không lỗi) không bị đụng"
has "$T/escape.sh" "$CR" "launch trỏ ra ngoài thư mục app (../) không bị sửa"
REP="$H/.guard/$(cut -d'|' -f3 < "$H/.guard/summary")"
has "$REP" "\[ĐÃ TỰ SỬA\] Tự sửa: CrlfApp" "báo cáo có mục ĐÃ TỰ SỬA cho CrlfApp"
has "$REP" "\[ĐÃ TỰ SỬA\] Tự sửa: ExecApp" "báo cáo có mục ĐÃ TỰ SỬA cho ExecApp"
has "$REP" "KHÔNG tự ghi đè" "báo cáo cảnh báo BakApp không bị ghi đè"
has "$REP" "mục đã tự sửa" "dòng tóm tắt nêu số mục đã tự sửa"
[ -s "$H/.guard/fixed_new.txt" ]; ck $? "có fixed_new.txt cho chim báo"
[ "$(wc -l < "$H/.guard/fixed.log" | tr -d ' ')" = 3 ]; ck $? "fixed.log ghi đúng 3 lần sửa (CRLF Crlf, quyền Exec, quyền Bak)"
[ -x "$A/BakApp/launch.sh" ]; ck $? "BakApp vẫn được cấp quyền chạy (lỗi riêng, an toàn) dù CRLF giữ nguyên"
# ---- 2) quét lần hai: không sửa lại, không báo lại
rm -f "$H/.guard/fixed_new.txt"; sh "$H/scripts/guard.sh" scan
[ ! -e "$H/.guard/fixed_new.txt" ]; ck $? "quét lần 2 không báo sửa lại"
[ "$(wc -l < "$H/.guard/fixed.log" | tr -d ' ')" = 3 ]; ck $? "fixed.log không thêm dòng ở lần 2"
# ---- 3) tắt bằng guard.conf
mk 3; printf 'GUARD_AUTOFIX=0\n' > "$H/guard.conf"; sh "$H/scripts/guard.sh" scan
has "$A/CrlfApp/launch.sh" "$CR" "GUARD_AUTOFIX=0: không sửa CRLF"
[ ! -x "$A/ExecApp/launch.sh" ]; ck $? "GUARD_AUTOFIX=0: không cấp quyền chạy"
[ ! -e "$H/.guard/fixed_new.txt" ]; ck $? "GUARD_AUTOFIX=0: không có thông báo sửa"
echo "--- guard_autofix_test: $PASS đạt, $FAIL lỗi"; rm -rf "$T"; [ "$FAIL" = 0 ]
