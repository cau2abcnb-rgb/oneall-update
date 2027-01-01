#!/bin/sh
# Kiem thu launch.sh cua Nghe nhac o che do nen (v1.8.0): stop dung tien trinh, khoa chong chay hai dich vu nen. Khong can mpv/python that.
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
T="$(mktemp -d)"; trap 'rm -rf "$T"; kill $SP $LP 2>/dev/null' EXIT
mkdir -p "$T/Relax/Music/data" "$T/Relax/GiaiTri"
cp "$ROOT/Relax/Music/launch.sh" "$T/Relax/Music/"
APP="$T/Relax/Music"; PASS=0; FAIL=0
ok(){ echo "PASS $*"; PASS=$((PASS+1)); }
bad(){ echo "FAIL $*"; FAIL=$((FAIL+1)); }

# 1) stop: tien trinh 'ui.py' dang song bi dung va pid duoc doc dung
python3 -c "import time;time.sleep(60)" ui.py >/dev/null 2>&1 &
SP=$!; echo "$SP" > "$APP/data/player.pid"
sleep 0.3
sh "$APP/launch.sh" stop; RC=$?
sleep 0.3
[ "$RC" = 0 ] && ok "stop thoat 0" || bad "stop thoat $RC"
kill -0 "$SP" 2>/dev/null && bad "stop: tien trinh van song" || ok "stop: da dung tien trinh ui.py"

# 2) stop: pid cua tien trinh KHONG phai ui.py thi khong duoc kill
sleep 60 & LP=$!; echo "$LP" > "$APP/data/player.pid"
sh "$APP/launch.sh" stop
kill -0 "$LP" 2>/dev/null && ok "stop: khong kill tien trinh la (pid khong phai ui.py)" || bad "stop: kill nham tien trinh khac"
kill "$LP" 2>/dev/null

# 3) stop: pid hong / khong co file -> khong loi
echo "abc" > "$APP/data/player.pid"; sh "$APP/launch.sh" stop && ok "stop: pid hong khong loi" || bad "stop: pid hong bi loi"
rm -f "$APP/data/player.pid"; sh "$APP/launch.sh" stop && ok "stop: khong co pid khong loi" || bad "stop: khong co pid bi loi"

# 4) bg: da co dich vu nen dang chay (khoa /tmp/music_bg.pid) thi thoat im lang, khong bat cai thu hai
sleep 60 & SP=$!
OLD=""; [ -f /tmp/music_bg.pid ] && OLD="$(cat /tmp/music_bg.pid)"
echo "$SP" > /tmp/music_bg.pid
timeout 10 sh "$APP/launch.sh" bg; RC=$?
[ "$RC" = 0 ] && ok "bg: da co dich vu nen -> thoat 0 ngay" || bad "bg: thoat $RC"
[ "$(cat /tmp/music_bg.pid)" = "$SP" ] && ok "bg: khong ghi de khoa cua dich vu dang chay" || bad "bg: ghi de khoa"
[ ! -f "$APP/music_bg.log" ] && ok "bg: khong ghi log khi bi chan boi khoa" || bad "bg: da chay tiep du co khoa"
kill $SP 2>/dev/null; rm -f /tmp/music_bg.pid; [ -n "$OLD" ] && echo "$OLD" > /tmp/music_bg.pid

echo "--- music_bg_sh_test: $PASS dat, $FAIL loi"; [ "$FAIL" = 0 ]
