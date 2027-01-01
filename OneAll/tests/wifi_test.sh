#!/bin/sh
# Kiểm thử Wi-Fi: (1) đọc trạng thái đúng trên cây sysfs giả, (2) scripts/wifi.sh bật/tắt và
# KHÔNG báo thành công giả khi lệnh không có tác dụng. Không cần thiết bị hay SDL.
# Dùng (từ thư mục OneAll/):  sh tests/wifi_test.sh
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0
check(){ if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "PASS $1"; else FAIL=$((FAIL+1)); echo "FAIL $1"; fi; }

g++ -std=c++17 -Wall -Wextra -I"$ROOT/src" "$ROOT/tests/wifi_cli.cpp" "$ROOT/src/wifi.cpp" -o "$TMP/wifi_cli" || { echo "không build được wifi_cli"; exit 1; }

# --- cây sysfs giả ---
NETR="$TMP/net"; RFR="$TMP/rfkill"
export ONEALL_NET_ROOT="$NETR" ONEALL_RFKILL_ROOT="$RFR" ONEALL_WIRELESS_FILE="$TMP/wireless" ONEALL_BIN="$TMP/wifi_cli"
: > "$TMP/wireless"
reset_net(){ rm -rf "$NETR" "$RFR"; mkdir -p "$NETR" "$RFR"; : > "$TMP/wireless"; }
mk_wlan(){ # $1 flags  $2 operstate  $3 ip(rỗng = không IP)
  mkdir -p "$NETR/wlan0/wireless"
  [ -n "$1" ] && echo "$1" > "$NETR/wlan0/flags"
  [ -n "$2" ] && echo "$2" > "$NETR/wlan0/operstate"
  [ -n "$3" ] && echo "$3" > "$NETR/wlan0/ipv4"
  return 0
}
mk_rf(){ mkdir -p "$RFR/rfkill0"; echo wlan > "$RFR/rfkill0/type"; echo "$1" > "$RFR/rfkill0/soft"; echo "$2" > "$RFR/rfkill0/hard"; }
st(){ "$TMP/wifi_cli" | sed -n 's/^state=//p'; }
fld(){ "$TMP/wifi_cli" | sed -n "s/^$1=//p"; }

# ===== Phần 1: đọc trạng thái =====
reset_net;                                  check "S0 không có wlan -> 0 (không thấy)"      "$([ "$(st)" = 0 ] && echo 1 || echo 0)"
reset_net; mk_rf 1 0;                       check "S0b không wlan nhưng rfkill chặn -> TẮT"   "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1002 down "";          check "S1 interface down -> TẮT"                 "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 down "";          check "S2 up nhưng chưa có mạng -> BẬT chưa kết nối" "$([ "$(st)" = 2 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up "";            check "S3 có sóng, chưa IP -> 3"                  "$([ "$(st)" = 3 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up 192.168.1.5; echo "wlan0: 0000   70.  -55.  -256" > "$TMP/wireless"
check "S4 đã kết nối -> 4"                  "$([ "$(st)" = 4 ] && echo 1 || echo 0)"
check "S4 báo đúng IP"                      "$([ "$(fld ip)" = 192.168.1.5 ] && echo 1 || echo 0)"
check "S4 báo đúng dBm"                     "$([ "$(fld dbm)" = -55 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 down 192.168.1.5; check "S5 IP cũ còn sót nhưng rớt mạng -> KHÔNG báo kết nối" "$([ "$(st)" = 2 ] && [ -z "$(fld ip)" ] && echo 1 || echo 0)"
# rfkill báo chặn nhưng giao diện đang up + có sóng + có IP => rfkill báo sai/cũ, TIN kết nối thật (lỗi "máy đang kết nối mà báo TẮT")
reset_net; mk_wlan 0x1003 up 192.168.1.5; mk_rf 1 0; check "S6 rfkill soft báo chặn nhưng đang kết nối thật -> 4 (không báo TẮT)" "$([ "$(st)" = 4 ] && [ "$(fld rfkill_conflict)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 down ""; mk_rf 1 0;           check "S6b rfkill soft chặn, không có sóng/IP -> TẮT"            "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up ""; mk_rf 1 0;             check "S6c rfkill soft chặn, có sóng nhưng không IP -> TẮT"       "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up 192.168.1.5; mk_rf 0 1; check "S7 rfkill hard báo chặn nhưng đang kết nối thật -> 4" "$([ "$(st)" = 4 ] && [ "$(fld hard)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1002 down ""; mk_rf 0 1;           check "S7b rfkill hard + interface down -> TẮT + hard=1"          "$([ "$(st)" = 1 ] && [ "$(fld hard)" = 1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up 169.254.3.4;               check "S12 chỉ có IP link-local 169.254 -> chưa có IP (3)"       "$([ "$(st)" = 3 ] && [ -z "$(fld ip)" ] && echo 1 || echo 0)"
reset_net; mkdir -p "$NETR/wlan0/wireless" "$NETR/wlan1/wireless"; echo 0x1002 > "$NETR/wlan0/flags"; echo down > "$NETR/wlan0/operstate"; echo 0x1003 > "$NETR/wlan1/flags"; echo up > "$NETR/wlan1/operstate"; echo 10.1.1.9 > "$NETR/wlan1/ipv4"
check "S13 nhiều wlan: chọn giao diện đang kết nối (wlan1), không dừng ở wlan0 tắt" "$([ "$(st)" = 4 ] && [ "$(fld iface)" = wlan1 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 up 192.168.1.5;               check "S14 xuất bằng chứng thô để chẩn đoán (raw_operstate=up)"  "$([ "$(fld raw_operstate)" = up ] && [ "$(fld raw_flags)" = 0x1003 ] && echo 1 || echo 0)"
reset_net; mk_wlan "" "" "";                check "S8 không đọc được gì -> KHÔNG ĐOÁN (5)"    "$([ "$(st)" = 5 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 unknown 10.0.0.2; echo 1 > "$NETR/wlan0/carrier"; check "S9 driver báo unknown + carrier 1 + IP -> kết nối" "$([ "$(st)" = 4 ] && echo 1 || echo 0)"
reset_net; mk_wlan 0x1003 unknown 10.0.0.2; echo 0 > "$NETR/wlan0/carrier"; check "S10 unknown + carrier 0 -> không kết nối"       "$([ "$(st)" = 2 ] && echo 1 || echo 0)"
reset_net; mkdir -p "$NETR/p2p0/wireless" "$NETR/wlan0/wireless"; echo 0x1002 > "$NETR/wlan0/flags"; echo down > "$NETR/wlan0/operstate"; echo 0x1003 > "$NETR/p2p0/flags"; echo up > "$NETR/p2p0/operstate"
check "S11 ưu tiên wlan0, bỏ qua p2p0"      "$([ "$(fld iface)" = wlan0 ] && [ "$(st)" = 1 ] && echo 1 || echo 0)"

# ===== Phần 2: scripts/wifi.sh =====
# Lệnh `ip` giả: sửa cây sysfs giả. FAKE_IP_BROKEN=1 -> lệnh "chạy" nhưng không có tác dụng (để thử báo lỗi trung thực).
mkdir -p "$TMP/bin"
cat > "$TMP/bin/ip" <<'IPEOF'
#!/bin/sh
[ "${FAKE_IP_BROKEN:-0}" = 1 ] && exit 0
case "$1 $2" in
  "link set")
    d="$ONEALL_NET_ROOT/$3"; [ -d "$d" ] || { echo "Cannot find device $3" >&2; exit 1; }
    if [ "$4" = up ]; then echo 0x1003 > "$d/flags"
      if [ -f "$d/.autoconnect" ]; then echo up > "$d/operstate"; echo 192.168.1.9 > "$d/ipv4"; else echo down > "$d/operstate"; fi
    else echo 0x1002 > "$d/flags"; echo down > "$d/operstate"; rm -f "$d/ipv4"; fi;;
  "addr flush") rm -f "$ONEALL_NET_ROOT/$4/ipv4";;
esac
exit 0
IPEOF
chmod +x "$TMP/bin/ip"
PATH="$TMP/bin:$PATH"; export PATH
export WIFI_TIMEOUT_ON=3 WIFI_TIMEOUT_OFF=2
new_app(){ A="$TMP/app$1"; rm -rf "$A"; mkdir -p "$A/scripts"; cp "$ROOT/scripts/wifi.sh" "$A/scripts/wifi.sh"; echo "$A"; }
res(){ cat "$1/wifi.result" 2>/dev/null; }

# v2.8.6: driver báo tín hiệu theo phần trăm hoặc dBm không dấu
reset_net; mk_wlan 0x1003 up 192.168.1.5; echo "wlan0: 0000  100.  100.  0" > "$TMP/wireless"
check "V1 sóng 100% = -50 dBm (đủ 4 vạch)" "$([ "$(fld dbm)" = -50 ] && echo 1 || echo 0)"
echo "wlan0: 0000  70.  201.  0" > "$TMP/wireless"
check "V2 dBm không dấu 201 = -55"          "$([ "$(fld dbm)" = -55 ] && echo 1 || echo 0)"
# v2.8.6: tắt tiết kiệm pin Wi-Fi
P="$TMP/perf"; mkdir -p "$P/scripts" "$TMP/iwbin"; cp "$ROOT/scripts/wifi_perf.sh" "$P/scripts/"
printf '#!/bin/sh\necho "$@" >> "%s/iw.args"\n' "$TMP" > "$TMP/iwbin/iw"; chmod +x "$TMP/iwbin/iw"
PATH="$TMP/iwbin:$PATH" sh "$P/scripts/wifi_perf.sh"
check "V3 gọi iw tắt power_save"            "$(grep -qx 'dev wlan0 set power_save off' "$TMP/iw.args" && echo 1 || echo 0)"
rm -f "$TMP/iw.args"; echo "WIFI_POWERSAVE=keep" > "$P/wifi.conf"; PATH="$TMP/iwbin:$PATH" sh "$P/scripts/wifi_perf.sh"
check "V4 WIFI_POWERSAVE=keep thì không đụng" "$([ ! -e "$TMP/iw.args" ] && echo 1 || echo 0)"

# W1: tắt khi đang kết nối
reset_net; mk_wlan 0x1003 up 192.168.1.5; touch "$NETR/wlan0/.autoconnect"; A=$(new_app 1)
sh "$A/scripts/wifi.sh" off
check "W1 tắt: trạng thái thật = TẮT"       "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
check "W1 tắt: kết quả 'Đã TẮT'"            "$(res "$A" | grep -q '^Đã TẮT' && echo 1 || echo 0)"
# W2: bật lại -> kết nối
A=$(new_app 2); sh "$A/scripts/wifi.sh" on
check "W2 bật: trạng thái thật = đã kết nối" "$([ "$(st)" = 4 ] && echo 1 || echo 0)"
check "W2 bật: kết quả 'Đã BẬT ... kết nối'" "$(res "$A" | grep -q '^Đã BẬT Wi-Fi và kết nối' && echo 1 || echo 0)"
# W3: bật khi chưa có mạng đã lưu -> báo đúng "chưa kết nối", không nói đã kết nối
reset_net; mk_wlan 0x1002 down ""; A=$(new_app 3); sh "$A/scripts/wifi.sh" on
check "W3 bật không có mạng: state=2"       "$([ "$(st)" = 2 ] && echo 1 || echo 0)"
check "W3 không báo kết nối giả"            "$(res "$A" | grep -q 'chưa kết nối' && ! res "$A" | grep -q 'và kết nối' && echo 1 || echo 0)"
# W4: toggle đang bật -> tắt; đang tắt -> bật
A=$(new_app 4); sh "$A/scripts/wifi.sh" toggle
check "W4 toggle khi BẬT -> TẮT"            "$([ "$(st)" = 1 ] && echo 1 || echo 0)"
touch "$NETR/wlan0/.autoconnect"; A=$(new_app 5); sh "$A/scripts/wifi.sh" toggle
check "W5 toggle khi TẮT -> BẬT"            "$([ "$(st)" = 4 ] && echo 1 || echo 0)"
# W6: rfkill soft chặn -> bật phải gỡ chặn
reset_net; mk_wlan 0x1002 down ""; mk_rf 1 0; touch "$NETR/wlan0/.autoconnect"; A=$(new_app 6); sh "$A/scripts/wifi.sh" on
check "W6 gỡ rfkill soft rồi bật được"      "$([ "$(st)" = 4 ] && [ "$(cat "$RFR/rfkill0/soft")" = 0 ] && echo 1 || echo 0)"
# W7: khóa phần cứng -> báo LỖI rõ ràng
reset_net; mk_wlan 0x1002 down ""; mk_rf 0 1; A=$(new_app 7); sh "$A/scripts/wifi.sh" on
check "W7 hard block: báo Lỗi + nêu công tắc phần cứng" "$(res "$A" | grep -q '^Lỗi.*phần cứng' && [ "$(st)" = 1 ] && echo 1 || echo 0)"
# W8: TRUNG THỰC — lệnh không có tác dụng thì phải báo Lỗi (không báo đã tắt/đã bật)
reset_net; mk_wlan 0x1003 up 192.168.1.5; A=$(new_app 8); FAKE_IP_BROKEN=1 sh "$A/scripts/wifi.sh" off
check "W8 tắt không có tác dụng -> báo Lỗi, không báo thành công" "$(res "$A" | grep -q '^Lỗi' && ! res "$A" | grep -q '^Đã TẮT' && echo 1 || echo 0)"
reset_net; mk_wlan 0x1002 down ""; A=$(new_app 9); FAKE_IP_BROKEN=1 sh "$A/scripts/wifi.sh" on
check "W9 bật không có tác dụng -> báo Lỗi" "$(res "$A" | grep -q '^Lỗi' && ! res "$A" | grep -q '^Đã BẬT' && echo 1 || echo 0)"
# W10: WIFI_OFF_CMD/WIFI_ON_CMD trong wifi.conf được dùng, và vẫn được xác minh bằng trạng thái thật
reset_net; mk_wlan 0x1003 up 192.168.1.5; A=$(new_app 10)
printf 'WIFI_OFF_CMD="echo 0x1002 > %s/wlan0/flags; echo down > %s/wlan0/operstate; rm -f %s/wlan0/ipv4"\n' "$NETR" "$NETR" "$NETR" > "$A/wifi.conf"
sh "$A/scripts/wifi.sh" off
check "W10 WIFI_OFF_CMD tùy chỉnh được dùng và xác minh" "$([ "$(st)" = 1 ] && res "$A" | grep -q '^Đã TẮT' && echo 1 || echo 0)"
# W11: không có binary đọc trạng thái -> không đoán
reset_net; mk_wlan 0x1003 up 192.168.1.5; A=$(new_app 11); ONEALL_BIN=/nonexistent sh "$A/scripts/wifi.sh" toggle
check "W11 không đọc được trạng thái -> báo Lỗi, không hành động" "$(res "$A" | grep -q '^Lỗi' && [ "$(st)" = 4 ] && echo 1 || echo 0)"

echo "--- Kết quả: $PASS đạt, $FAIL lỗi ---"
[ "$FAIL" -eq 0 ]
