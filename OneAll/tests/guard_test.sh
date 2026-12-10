#!/bin/sh
# Kiểm thử Tổng quản (scripts/guard.sh): quét lỗi app/log/hệ thống, báo cáo, ack, và gọi AI (ask/chat) qua máy chủ giả.
# Chạy: sh tests/guard_test.sh   (cần python3 cho máy chủ AI giả)
cd "$(dirname "$0")/.." || exit 1
ROOT=$(pwd); T=$(mktemp -d); PASS=0; FAIL=0
ok(){ PASS=$((PASS+1)); }
bad(){ FAIL=$((FAIL+1)); echo "FAIL: $1"; }
ck(){ if [ "$1" = 0 ]; then ok; else bad "$2"; fi; }
has(){ grep -q -- "$2" "$1" 2>/dev/null; ck $? "$3"; }
hasnt(){ ! grep -q -- "$2" "$1" 2>/dev/null; ck $? "$3"; }
H="$T/H"; A="$T/Apps"; mkdir -p "$H" "$A/Crashy" "$A/Good" "$A/NoLaunch"
cp -r scripts "$H/scripts"; echo 9.9.9 > "$H/VERSION"
printf '{"label":"Crashy","launch":"launch.sh"}' > "$A/Crashy/config.json"; echo 'echo hi' > "$A/Crashy/launch.sh"
printf '{"label":"Good","launch":"launch.sh"}' > "$A/Good/config.json"; echo 'echo ok' > "$A/Good/launch.sh"
printf '{"label":"NoLaunch","launch":"missing.sh"}' > "$A/NoLaunch/config.json"
printf 'start\nTraceback (most recent call last):\n  File "/x/main.py", line 42, in run\n    boom()\nValueError: hong roi\n' > "$A/Good/app.log"
export ONEALL_SD="$T" ONEALL_APPS_ROOT="$A"
G="$H/.guard"; mkdir -p "$G"; NOW=$(date +%s)
echo "$NOW|Crashy|Crashy|0|11|3|$A/Crashy" > "$G/events.log"
echo "$NOW|Good|Good|0|0|60|$A/Good" >> "$G/events.log"
echo "$NOW|Bad127|Bad127|139|0|50|$A/Good" >> "$G/events.log"
sh "$H/scripts/guard.sh" scan; ck $? "scan chạy được"
S1=$(cat "$G/summary"); NAME=$(cut -d'|' -f3 < "$G/summary"); REP="$G/$NAME"
[ -f "$REP" ]; ck $? "có file báo cáo $NAME"
case "$NAME" in BaoCaoLoi_*.txt) ok;; *) bad "tên file báo cáo: $NAME";; esac
has "$REP" "Tên file báo cáo: $NAME" "báo cáo ghi đúng tên file ở cuối"
has "$REP" "SIGSEGV" "crash tín hiệu 11 được nhận ra"
has "$REP" "Crashy" "báo đúng tên app crash"
has "$REP" "hong roi" "Traceback: nêu đúng dòng lỗi Python"
has "$REP" "main.py" "Traceback: nêu đúng file"
has "$REP" "line 42" "Traceback: nêu đúng dòng"
has "$REP" "missing.sh" "app thiếu launch script được báo"
has "$REP" "NoLaunch" "báo đúng tên app thiếu launch"
has "$REP" "139\|SIGSEGV - lỗi" "mã 139 (128+11) được hiểu là crash"
E1=$(cut -d'|' -f1 < "$G/summary"); [ "$E1" -ge 3 ]; ck $? "đếm được >=3 lỗi (có $E1)"
# v1.8.1: alert.tsv cho chim báo lỗi (tối đa 3 dòng, cột 1 = E, cột 2 = nguồn, cột 3 = mô tả)
[ -s "$G/alert.tsv" ]; ck $? "có .guard/alert.tsv cho chim báo lỗi"
[ "$(wc -l < "$G/alert.tsv" | tr -d ' ')" -le 3 ]; ck $? "alert.tsv tối đa 3 dòng"
[ "$(cut -f1 "$G/alert.tsv" | sort -u)" = "E" ]; ck $? "alert.tsv chỉ chứa lỗi mức E"
has "$G/alert.tsv" "Crashy" "alert.tsv nêu tên app crash"
[ "$(awk -F'\t' 'NF<3{n++} END{print n+0}' "$G/alert.tsv")" = 0 ]; ck $? "alert.tsv mỗi dòng đủ >=3 cột tab"
# quét lại khi không đổi: không đẻ thêm file báo cáo
sh "$H/scripts/guard.sh" scan; N2=$(cut -d'|' -f3 < "$G/summary"); [ "$N2" = "$NAME" ]; ck $? "quét lại không đổi thì giữ nguyên file báo cáo"
# ack: lỗi cũ không báo lại
sleep 1; sh "$H/scripts/guard.sh" ack; [ "$(cut -d'|' -f1,2 < "$G/summary")" = "0|0" ]; ck $? "ack đưa số lỗi về 0"
[ ! -s "$G/alert.tsv" ]; ck $? "ack xóa alert.tsv: chim không báo lại lỗi đã xem"
sh "$H/scripts/guard.sh" scan
N3=$(cut -d'|' -f3 < "$G/summary")
hasnt "$G/$N3" "SIGSEGV" "sau ack không báo lại crash cũ"
hasnt "$G/$N3" "hong roi" "sau ack không báo lại lỗi log cũ"
# lỗi mới sau ack được báo
sleep 1; echo "$(date +%s)|Crashy|Crashy|0|9|2|$A/Crashy" >> "$G/events.log"
sh "$H/scripts/guard.sh" scan; N4=$(cut -d'|' -f3 < "$G/summary")
has "$G/$N4" "SIGKILL" "lỗi mới sau ack được báo (SIGKILL = hết RAM)"
# ---- AI giả
printf '%s\n' 'import http.server,json,sys' 'class H(http.server.BaseHTTPRequestHandler):' \
 '  def do_POST(s):' '    n=int(s.headers.get("content-length",0));b=s.rfile.read(n);open(sys.argv[2],"wb").write(b)' \
 '    if s.headers.get("x-api-key")!="K123":' '      s.send_response(401);s.end_headers();s.wfile.write(b"{\"error\":{\"message\":\"invalid x-api-key\"}}");return' \
 '    d=json.loads(b);r="Tra loi %d: \"on\" ổn"%len(d["messages"])' '    s.send_response(200);s.send_header("content-type","application/json");s.end_headers()' \
 '    s.wfile.write(json.dumps({"content":[{"type":"text","text":r}]}).encode())' '  def log_message(*a):pass' \
 'http.server.HTTPServer(("127.0.0.1",int(sys.argv[1])),H).serve_forever()' > "$T/mock.py"
PORT=$((20000+$$%20000)); python3 -I "$T/mock.py" "$PORT" "$T/last.json" >/dev/null 2>&1 & MP=$!
sleep 1
sh "$H/scripts/guard.sh" ask "$G/$N4"; [ $? = 4 ]; ck $? "ask không có key -> mã 4"
printf 'GUARD_AI_KEY=BAD\nGUARD_AI_URL=http://127.0.0.1:%s/v1/messages\n' "$PORT" > "$H/guard.conf"
sh "$H/scripts/guard.sh" ask "$G/$N4"; [ $? = 6 ]; ck $? "ask sai key -> mã 6"; has "$G/ai_error" "invalid x-api-key" "ai_error nêu lý do"
sed -i 's/BAD/K123/' "$H/guard.conf"
sh "$H/scripts/guard.sh" ask "$G/$N4"; ck $? "ask đúng key chạy được"
has "$G/$N4.ai.txt" "ổn" "ask giải mã được ký tự \\uXXXX thành chữ có dấu"
hasnt "$T/last.json" "K123" "khóa AI không bị đưa vào nội dung gửi đi"
printf 'Chao "chim"\nxuong dong' > "$G/chat_in.txt"
sh "$H/scripts/guard.sh" chat; ck $? "chat chạy được"; has "$G/chat_out.txt" "Tra loi 3" "chat gửi 3 tin (mở đầu + câu hỏi)"
printf 'cau hai' > "$G/chat_in.txt"; sh "$H/scripts/guard.sh" chat; has "$G/chat_out.txt" "Tra loi 5" "chat nhớ lịch sử"
[ "$(wc -l < "$G/chat.tsv")" = 4 ]; ck $? "chat.tsv có 4 dòng"
sh "$H/scripts/guard.sh" chatreset; [ ! -f "$G/chat.tsv" ]; ck $? "chatreset xóa lịch sử"
kill "$MP" 2>/dev/null; rm -rf "$T"
echo "guard_test: $PASS đạt, $FAIL lỗi"; [ "$FAIL" = 0 ]
