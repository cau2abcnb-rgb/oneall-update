#!/bin/sh
# Kiểm thử v1.8.3 Tổng quản: chỉ báo lỗi MỚI trong log (không báo lại lỗi cũ), bỏ dòng echo/thử lại của curl và mất mạng.
# Chạy: sh tests/guard_fresh_test.sh
cd "$(dirname "$0")/.." || exit 1
T=$(mktemp -d); PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); }
bad(){ FAIL=$((FAIL+1)); echo "FAIL: $1"; }
ck(){ if [ "$1" = 0 ]; then ok; else bad "$2"; fi; }
H="$T/H"; A="$T/Apps"; mkdir -p "$H" "$A/Good"
cp -r scripts "$H/scripts"; echo 9.9.9 > "$H/VERSION"
printf '{"label":"Good","launch":"launch.sh"}' > "$A/Good/config.json"; echo 'echo ok' > "$A/Good/launch.sh"
printf 'start\nTraceback (most recent call last):\n  File "/x/a.py", line 1, in run\nValueError: loi cu\n' > "$A/Good/app.log"
export ONEALL_SD="$T" ONEALL_APPS_ROOT="$A"
G="$H/.guard"; mkdir -p "$G"; : > "$G/events.log"

# Lần 1: lỗi cũ trong log -> được báo
sh "$H/scripts/guard.sh" scan; ck $? "scan 1 chạy được"
REP1=$(ls -t "$G"/BaoCaoLoi_*.txt 2>/dev/null | head -n1)
[ -n "$REP1" ] && grep -q "loi cu" "$REP1"; ck $? "lần 1: lỗi trong log được báo"

# Lần 2: không có dòng mới -> KHÔNG báo lại lỗi cũ
sh "$H/scripts/guard.sh" scan; ck $? "scan 2 chạy được"
E2=$(cut -d'|' -f1 < "$G/summary")
[ "$E2" = 0 ]; ck $? "lần 2 (không có lỗi mới): số lỗi phải là 0, có '$E2'"

# Lần 3: thêm dòng echo/thử lại của curl + mất mạng -> KHÔNG được tính là lỗi
printf 'curl: (22) The requested URL returned error: 404\nThu Dec 10 12:32:17 +07 2026 tải lỗi (curl, secure, keep) rc=60: x\nnotify: không tải được manifest (không phân giải được tên miền (chưa có mạng/Wi-Fi?))\n' >> "$A/Good/app.log"
sh "$H/scripts/guard.sh" scan; ck $? "scan 3 chạy được"
E3=$(cut -d'|' -f1 < "$G/summary")
[ "$E3" = 0 ]; ck $? "dòng curl/thử lại/mất mạng không được tính là lỗi, có '$E3'"

# Lần 4: lỗi Python MỚI -> được báo, lỗi cũ không quay lại
printf 'Traceback (most recent call last):\n  File "/x/b.py", line 2, in go\nValueError: loi moi\n' >> "$A/Good/app.log"
sh "$H/scripts/guard.sh" scan; ck $? "scan 4 chạy được"
REP4=$(ls -t "$G"/BaoCaoLoi_*.txt 2>/dev/null | head -n1)
[ -n "$REP4" ] && grep -q "loi moi" "$REP4"; ck $? "lần 4: lỗi mới được báo"
[ -n "$REP4" ] && ! grep -q "loi cu" "$REP4"; ck $? "lần 4: lỗi cũ không được báo lại"

rm -rf "$T"
echo "--- guard_fresh_test: $PASS đạt, $FAIL lỗi"
[ "$FAIL" = 0 ]
