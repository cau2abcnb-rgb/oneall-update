#!/bin/sh
# Kiểm thử MỒI cho chim (v1.8.8): guard.sh ghi .guard/prey.tsv chỉ khi có lỗi thật của app/game; không có lỗi thì không có mồi.
cd "$(dirname "$0")/.." || exit 1
T=$(mktemp -d); PASS=0; FAIL=0
ck(){ if [ "$1" = 0 ]; then PASS=$((PASS+1)); else FAIL=$((FAIL+1)); echo "FAIL: $2"; fi; }
setup(){ H="$T/H$1"; A="$T/A$1"; rm -rf "$H" "$A"; mkdir -p "$H" "$A/Good"; cp -r scripts "$H/scripts"; echo 9.9.9 > "$H/VERSION"; mkdir -p "$H/.guard"
  printf '{"label":"Good","launch":"launch.sh"}' > "$A/Good/config.json"; echo 'echo ok' > "$A/Good/launch.sh"; chmod +x "$A/Good/launch.sh"
  export ONEALL_SD="$T" ONEALL_APPS_ROOT="$A"; }
# 1) có lỗi game (crash) -> có mồi, nêu đúng tên app
setup 1; mkdir -p "$A/Crashy"; printf '{"label":"Crashy","launch":"launch.sh"}' > "$A/Crashy/config.json"; echo 'x' > "$A/Crashy/launch.sh"
NOW=$(date +%s); echo "$NOW|Crashy|Crashy|0|11|3|$A/Crashy" > "$H/.guard/events.log"
sh "$H/scripts/guard.sh" scan; ck $? "scan chạy được (có lỗi)"
[ -s "$H/.guard/prey.tsv" ]; ck $? "có lỗi game -> có prey.tsv"
grep -q 'Crashy' "$H/.guard/prey.tsv"; ck $? "mồi nêu đúng tên app lỗi"
[ "$(cut -f2 "$H/.guard/prey.tsv" | head -n1)" = Crashy ]; ck $? "cột 2 mồi là tên thư mục game (để tô đỏ đúng thẻ)"
[ "$(cut -f1 "$H/.guard/prey.tsv" | head -n1)" = E ]; ck $? "crash là mức E"
[ "$(wc -l < "$H/.guard/prey.tsv" | tr -d ' ')" -le 20 ]; ck $? "mồi tối đa 20 dòng"
# 2) lỗi log trong app (Python Traceback) cũng là mồi
setup 2; printf 'Traceback (most recent call last):\n  File "/x/main.py", line 9, in run\nValueError: hong\n' > "$A/Good/app.log"
sh "$H/scripts/guard.sh" scan; grep -q 'Log: Good\|App: Good\|Good' "$H/.guard/prey.tsv" 2>/dev/null; ck $? "lỗi log app là mồi"
# 3) không có lỗi game -> KHÔNG có mồi, không săn
setup 3; sh "$H/scripts/guard.sh" scan; [ ! -e "$H/.guard/prey.tsv" ]; ck $? "không có lỗi -> không có prey.tsv"
# 4) lỗi hệ thống (không phải game) không được làm mồi: giả lập prey cũ, quét sạch lỗi game -> prey bị xóa
setup 4; printf '1|x|y|0|0|0|-\n' > "$H/.guard/prey.tsv"; sh "$H/scripts/guard.sh" scan; [ ! -e "$H/.guard/prey.tsv" ]; ck $? "prey cũ bị xóa khi hết lỗi game"
# 5) game thiếu file khởi chạy -> vào mồi với thư mục đúng
setup 5; mkdir -p "$A/NoLaunch"; printf '{"label":"NoLaunch","launch":"missing.sh"}' > "$A/NoLaunch/config.json"
sh "$H/scripts/guard.sh" scan; [ "$(cut -f1,2 "$H/.guard/prey.tsv" | head -n1)" = "$(printf 'E\tNoLaunch')" ]; ck $? "game thiếu launch -> mồi E thư mục NoLaunch"
echo "--- guard_prey_test: $PASS đạt, $FAIL lỗi"; rm -rf "$T"; [ "$FAIL" = 0 ]
