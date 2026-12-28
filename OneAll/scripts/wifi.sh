#!/bin/sh
# One All - bật/tắt Wi-Fi cho TrimUI Brick (Stock OS).
# Dùng:  wifi.sh status | on | off | toggle
# Nguyên tắc: thực hiện lệnh rồi ĐỌC LẠI trạng thái thật từ kernel (oneall --wifi-status).
# Chỉ báo "đã bật/đã tắt" khi kernel xác nhận; nếu không đạt thì báo LỖI, không báo thành công giả.
# Firmware khác cách làm: đặt WIFI_ON_CMD / WIFI_OFF_CMD trong wifi.conf (xem wifi.conf.example).
APP="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
LOG="$APP/wifi.log"
RESULT="$APP/wifi.result"
BIN="${ONEALL_BIN:-$APP/oneall}"
RFK="${ONEALL_RFKILL_ROOT:-/sys/class/rfkill}"
export LD_LIBRARY_PATH="/usr/trimui/lib:/usr/lib:/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

# Cấu hình tùy chọn của người dùng (cùng mức tin cậy như launch.sh trong thư mục app)
WIFI_ON_CMD=""; WIFI_OFF_CMD=""; WIFI_IFACE=""; WIFI_WPA_CONF=""; WIFI_MODULE=""
WIFI_TIMEOUT_ON="${WIFI_TIMEOUT_ON:-15}"; WIFI_TIMEOUT_OFF="${WIFI_TIMEOUT_OFF:-8}"
# shellcheck disable=SC1091
[ -f "$APP/wifi.conf" ] && . "$APP/wifi.conf"

say() { echo "[$(date +%T 2>/dev/null)] $*" >> "$LOG"; }
fin() { echo "$*" > "$RESULT"; say "KET QUA: $*"; }
trim_log() { [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 100000 ] && : > "$LOG"; }
run() { say "chạy: $*"; "$@" >> "$LOG" 2>&1; }

# --- đọc trạng thái thật (một nguồn duy nhất: binary oneall) ---
status_raw() { "$BIN" --wifi-status 2>>"$LOG"; }
field() { status_raw | sed -n "s/^$1=//p" | head -n 1; }
state() { s=$(field state); case "$s" in [0-5]) echo "$s";; *) echo 9;; esac; }
text() { field text; }
iface() { i=$(field iface); [ -n "$WIFI_IFACE" ] && i="$WIFI_IFACE"; echo "${i:-wlan0}"; }

wait_state() { # $1 = mô tả điều kiện: "on" (>=2 và <=4) | "off" (=1 hoặc =0), $2 = giây tối đa
  n=0
  while [ "$n" -lt "$2" ]; do
    s=$(state)
    case "$1:$s" in on:2|on:3|on:4|off:1|off:0) return 0;; esac
    sleep 1; n=$((n + 1))
  done
  s=$(state)
  case "$1:$s" in on:2|on:3|on:4|off:1|off:0) return 0;; esac
  return 1
}
wait_connected() { n=0; while [ "$n" -lt "$1" ]; do [ "$(state)" = 4 ] && return 0; sleep 1; n=$((n + 1)); done; [ "$(state)" = 4 ]; }

proc_running() { # $1 = tên tiến trình
  for c in /proc/[0-9]*/comm; do
    [ -r "$c" ] || continue
    [ "$(cat "$c" 2>/dev/null)" = "$1" ] && return 0
  done
  return 1
}
kill_procs() { # $1 = tên tiến trình
  for c in /proc/[0-9]*/comm; do
    [ -r "$c" ] || continue
    if [ "$(cat "$c" 2>/dev/null)" = "$1" ]; then
      pid=${c#/proc/}; pid=${pid%/comm}
      say "dừng $1 (pid $pid)"; kill "$pid" 2>/dev/null
    fi
  done
}
set_link() { # $1 = iface, $2 = up|down
  if command -v ip >/dev/null 2>&1; then run ip link set "$1" "$2"
  elif command -v ifconfig >/dev/null 2>&1; then run ifconfig "$1" "$2"
  else say "Máy không có lệnh ip/ifconfig"; return 1; fi
}
rfkill_set() { # $1 = 0 (gỡ chặn) | 1 (chặn mềm) — chỉ với radio loại wlan
  for d in "$RFK"/rfkill*; do
    [ -d "$d" ] || continue
    [ "$(cat "$d/type" 2>/dev/null)" = wlan ] || continue
    [ -w "$d/soft" ] && { echo "$1" > "$d/soft" 2>>"$LOG"; say "rfkill $(basename "$d") soft=$1"; }
  done
}
find_wpa_conf() {
  [ -n "$WIFI_WPA_CONF" ] && [ -f "$WIFI_WPA_CONF" ] && { echo "$WIFI_WPA_CONF"; return; }
  for f in /etc/wifi/wpa_supplicant.conf /etc/wpa_supplicant.conf /misc/wifi/wpa_supplicant.conf \
           /mnt/UDISK/wpa_supplicant.conf /mnt/UDISK/wifi/wpa_supplicant.conf /tmp/wpa_supplicant.conf; do
    [ -f "$f" ] && { echo "$f"; return; }
  done
}

do_on() {
  say "== BẬT Wi-Fi"
  I=$(iface)
  rfkill_set 0
  if [ -n "$WIFI_ON_CMD" ]; then
    say "dùng WIFI_ON_CMD từ wifi.conf"; sh -c "$WIFI_ON_CMD" >> "$LOG" 2>&1
  else
    [ -n "$WIFI_MODULE" ] && [ "$(state)" = 0 ] && run modprobe "$WIFI_MODULE"
    I=$(iface)
    set_link "$I" up
    if ! proc_running wpa_supplicant && command -v wpa_supplicant >/dev/null 2>&1; then
      C=$(find_wpa_conf)
      if [ -n "$C" ]; then run wpa_supplicant -B -i "$I" -c "$C"; else say "Không thấy wpa_supplicant.conf, bỏ qua bước kết nối"; fi
    fi
  fi
  if ! wait_state on "$WIFI_TIMEOUT_ON"; then
    H=$(field hard)
    if [ "$H" = 1 ]; then fin "Lỗi: Wi-Fi bị KHÓA bằng công tắc phần cứng, không bật được bằng phần mềm"
    else fin "Lỗi: không bật được Wi-Fi ($(text)). Xem wifi.log; có thể đặt WIFI_ON_CMD trong wifi.conf"; fi
    return 1
  fi
  wait_connected "$WIFI_TIMEOUT_ON" >/dev/null 2>&1
  if [ "$(state)" = 3 ] && [ -z "$WIFI_ON_CMD" ] && command -v udhcpc >/dev/null 2>&1 && ! proc_running udhcpc; then
    run udhcpc -i "$(iface)" -n -q -t 3 -T 2
  fi
  [ -f "$APP/scripts/wifi_perf.sh" ] && sh "$APP/scripts/wifi_perf.sh" >/dev/null 2>&1
  case "$(state)" in
    4) fin "Đã BẬT Wi-Fi và kết nối: $(text)";;
    3) fin "Đã BẬT Wi-Fi, có sóng nhưng chưa có IP";;
    2) fin "Đã BẬT Wi-Fi, chưa kết nối mạng nào (kiểm tra mạng đã lưu)";;
    *) fin "Lỗi: trạng thái sau khi bật không rõ ($(text))"; return 1;;
  esac
}

do_off() {
  say "== TẮT Wi-Fi"
  I=$(iface)
  if [ -n "$WIFI_OFF_CMD" ]; then
    say "dùng WIFI_OFF_CMD từ wifi.conf"; sh -c "$WIFI_OFF_CMD" >> "$LOG" 2>&1
  else
    kill_procs udhcpc; kill_procs dhcpcd; kill_procs wpa_supplicant
    sleep 1
    command -v ip >/dev/null 2>&1 && run ip addr flush dev "$I"
    set_link "$I" down
  fi
  if wait_state off "$WIFI_TIMEOUT_OFF"; then
    fin "Đã TẮT Wi-Fi"
  else
    fin "Lỗi: Wi-Fi vẫn đang BẬT ($(text)). Xem wifi.log; có thể đặt WIFI_OFF_CMD trong wifi.conf"
    return 1
  fi
}

trim_log
rm -f "$RESULT"
case "$1" in
  status) status_raw;;
  on) do_on;;
  off) do_off;;
  toggle)
    case "$(state)" in
      2|3|4) do_off;;
      1|0|5) do_on;;
      *) fin "Lỗi: không chạy được oneall --wifi-status nên không biết trạng thái Wi-Fi"; exit 1;;
    esac;;
  *) echo "Dùng: wifi.sh status|on|off|toggle"; exit 2;;
esac
