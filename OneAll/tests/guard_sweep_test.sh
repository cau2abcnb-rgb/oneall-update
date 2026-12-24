#!/bin/sh
# Kiểm thử "guard.sh sweep" (v1.9.4): chim đậu ở menu máy quét THẬT mọi thẻ app/game, đếm đúng, bật cờ away CUỐI CÙNG.
# Chạy: sh tests/guard_sweep_test.sh
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd); T=$(mktemp -d); PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); }
bad(){ FAIL=$((FAIL+1)); echo "FAIL: $1"; }
ck(){ if [ "$1" = 0 ]; then ok; else bad "$2"; fi; }
eq(){ [ "$1" = "$2" ]; ck $? "$3 (được '$1', cần '$2')"; }
H="$T/H"; A="$T/Apps"; mkdir -p "$H" "$A/Good" "$A/NoLaunch" "$A/Crashy" "$A/.hiddendir" "$A/NoConfig" "$A/Good2"
cp -r scripts "$H/scripts"; echo 9.9.9 > "$H/VERSION"
mk(){ printf '{"label":"%s","launch":"%s"}' "$1" "$2" > "$A/$1/config.json"; }
mk Good launch.sh; echo 'echo ok' > "$A/Good/launch.sh"; chmod +x "$A/Good/launch.sh"
mk Good2 launch.sh; echo 'echo ok' > "$A/Good2/launch.sh"; chmod +x "$A/Good2/launch.sh"
mk NoLaunch missing.sh
mk Crashy launch.sh; echo 'echo c' > "$A/Crashy/launch.sh"; chmod +x "$A/Crashy/launch.sh"
printf '{"label":"x","launch":"launch.sh"}' > "$A/.hiddendir/config.json"     # thư mục ẩn: không phải thẻ
echo 'khong co config' > "$A/NoConfig/readme.txt"                              # không có config.json: không phải thẻ
export ONEALL_SD="$T" ONEALL_APPS_ROOT="$A"; unset ONEALL_PAK_ROOT
G="$H/.guard"; mkdir -p "$G"; NOW=$(date +%s)
echo "$NOW|Crashy|Crashy|0|11|3|$A/Crashy" > "$G/events.log"

# 1) sweep đếm đúng 4 thẻ (Good, Good2, NoLaunch, Crashy), 2 thẻ lỗi (NoLaunch, Crashy)
sh "$H/scripts/guard.sh" sweep; ck $? "sweep chạy được"
[ -f "$G/away" ]; ck $? "có cờ away sau khi quét xong"
[ -f "$G/sweep.stat" ]; ck $? "có sweep.stat"
ST=$(cat "$G/sweep.stat")
eq "$(echo "$ST" | cut -d'|' -f2)" 4 "số thẻ đã quét (không đếm thư mục ẩn, thư mục không có config.json)"
eq "$(echo "$ST" | cut -d'|' -f3)" 2 "số thẻ có lỗi"
END=$(echo "$ST" | cut -d'|' -f1); [ "$END" -ge "$NOW" ] && [ "$END" -le $((NOW+120)) ]; ck $? "sweep.stat ghi giờ xong hợp lệ"
[ "$(cut -f2 "$G/prey.away" | sort | tr '\n' ' ')" = "Crashy NoLaunch " ]; ck $? "prey.away chỉ gồm 2 thẻ lỗi: $(cut -f2 "$G/prey.away" | tr '\n' ' ')"
grep -q "SIGSEGV" "$G/prey.away"; ck $? "prey.away nêu đúng lỗi crash"
[ ! -f "$G/sweep.run" ]; ck $? "dọn khóa sweep.run sau khi xong"
[ ! -f "$G/bad.tmp" ]; ck $? "dọn file tạm"

# 2) đang có lượt quét khác chạy (khóa còn mới): thoát mã 3, KHÔNG bật cờ, không đổi kết quả
rm -f "$G/away"; echo "$(date +%s)" > "$G/sweep.run"
sh "$H/scripts/guard.sh" sweep; eq $? 3 "đang quét thì thoát mã 3"
[ ! -f "$G/away" ]; ck $? "không bật cờ away khi bị khóa"
# khóa cũ (>120 giây) bị bỏ qua
echo $(( $(date +%s) - 500 )) > "$G/sweep.run"
sh "$H/scripts/guard.sh" sweep; ck $? "khóa cũ không chặn"
[ -f "$G/away" ]; ck $? "khóa cũ: vẫn quét xong và bật cờ"

# 3) tất cả thẻ tốt: 0 lỗi, prey.away bị xóa (không để lại số liệu cũ), vẫn đếm đúng số thẻ
rm -rf "$A/NoLaunch" "$A/Crashy"; rm -f "$G/events.log" "$G/prey.tsv" "$G/away"
sh "$H/scripts/guard.sh" sweep; ck $? "sweep lần 3 chạy được"
ST=$(cat "$G/sweep.stat")
eq "$(echo "$ST" | cut -d'|' -f2)" 2 "còn 2 thẻ"
eq "$(echo "$ST" | cut -d'|' -f3)" 0 "không thẻ nào lỗi"
[ ! -f "$G/prey.away" ]; ck $? "không lỗi thì không còn prey.away"
[ -f "$G/away" ]; ck $? "vẫn có cờ away để chim báo 'không thấy lỗi'"

# 4) sweep xóa cờ away cũ lúc bắt đầu: cờ cũ không thể đi cùng số liệu của lượt đang quét dở
echo "$(date +%s)" > "$G/sweep.run"; : > "$G/away"
sh "$H/scripts/guard.sh" sweep; rm -f "$G/sweep.run"
[ -f "$G/away" ]; ck $? "bị khóa thì cờ cũ giữ nguyên (lượt này không đụng vào)"

# 5) thư mục Apps không tồn tại: không bịa số liệu
rm -rf "$A"; rm -f "$G/away" "$G/sweep.stat"
sh "$H/scripts/guard.sh" sweep
eq "$(cut -d'|' -f2 "$G/sweep.stat" 2>/dev/null)" 0 "không có Apps thì số thẻ đã quét = 0"

# 6) v1.9.5: chim TỰ SỬA lỗi nhỏ (BOM, sai hoa/thường tên launch) và báo qua fixed_away.txt + trường thứ 6 của sweep.stat; lỗi khó thì để nguyên
A="$T/Apps"; mkdir -p "$A/Bom" "$A/Case" "$A/Hard"; rm -f "$G/fixed.log" "$G/fixed_new.txt" "$G/fixed_away.txt" "$G/prey.tsv"
mk(){ printf '{"label":"%s","launch":"%s"}' "$1" "$2" > "$A/$1/config.json"; }
mk Bom launch.sh; printf '\357\273\277#!/bin/sh\r\necho bom\r\n' > "$A/Bom/launch.sh"; chmod +x "$A/Bom/launch.sh"
mk Case Launch.sh; echo 'echo ok' > "$A/Case/launch.sh"; chmod +x "$A/Case/launch.sh"
mk Hard nothing.sh
rm -f "$G/away" "$G/sweep.run"
sh "$H/scripts/guard.sh" sweep; ck $? "sweep lần 6 chạy được"
[ "$(head -c3 "$A/Bom/launch.sh" | od -An -tx1 | tr -d ' \n')" != efbbbf ]; ck $? "đã bỏ BOM"
! grep -q "$(printf '\r')" "$A/Bom/launch.sh"; ck $? "đã bỏ CRLF cùng lúc với BOM"
[ -f "$A/Bom/launch.sh.oneall.bak" ]; ck $? "sao lưu bản gốc có BOM"
sh -n "$A/Bom/launch.sh"; ck $? "launch.sh sau sửa chạy được"
grep -q '"launch": "launch.sh"' "$A/Case/config.json"; ck $? "đã sửa tên launch trong config.json"
[ -f "$A/Case/config.json.oneall.bak" ]; ck $? "sao lưu config.json"
[ ! -e "$A/Hard/nothing.sh" ]; ck $? "lỗi khó: không tự bịa file"
eq "$(cut -d'|' -f6 "$G/sweep.stat")" 2 "sweep.stat ghi đúng 2 lỗi đã tự sửa"
eq "$(cut -d'|' -f3 "$G/sweep.stat")" 1 "chỉ còn 1 thẻ lỗi khó (Hard)"
[ "$(cut -f2 "$G/prey.away")" = Hard ]; ck $? "prey.away chỉ còn thẻ Hard (hai thẻ đã sửa không còn bị tính là lỗi)"
[ "$(grep -c . "$G/fixed_away.txt")" = 2 ]; ck $? "fixed_away.txt có 2 dòng"
[ ! -f "$G/fixed_new.txt" ]; ck $? "fixed_new.txt đã chuyển sang fixed_away.txt (One All không báo trùng)"

rm -rf "$T"
echo "guard_sweep_test: $PASS đạt, $FAIL lỗi"
[ "$FAIL" = 0 ]
