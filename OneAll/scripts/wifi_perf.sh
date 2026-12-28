#!/bin/sh
# One All - tắt chế độ tiết kiệm pin của Wi-Fi.
# Chip Wi-Fi máy cầm tay có thể "ngủ" giữa các gói tin: sóng đầy vạch mà ping cao, video khựng.
# Muốn giữ mặc định của máy (đỡ tốn pin): thêm dòng WIFI_POWERSAVE=keep vào wifi.conf.
PATH="$PATH:/usr/sbin:/sbin"            # iw / iwconfig thường nằm ở đây
APP="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
LOG="$APP/wifi.log"
NET="${ONEALL_NET_ROOT:-/sys/class/net}"
WIFI_IFACE=""; WIFI_POWERSAVE=""
# shellcheck disable=SC1091
[ -f "$APP/wifi.conf" ] && . "$APP/wifi.conf"
say() { echo "[$(date +%T 2>/dev/null)] tiết kiệm pin Wi-Fi: $*" >> "$LOG" 2>/dev/null; }
[ "$WIFI_POWERSAVE" = keep ] && { say "giữ nguyên (WIFI_POWERSAVE=keep)"; exit 0; }
I="$WIFI_IFACE"
if [ -z "$I" ]; then for d in "$NET"/wlan*; do [ -e "$d" ] && { I="${d##*/}"; break; }; done; fi
[ -n "$I" ] || exit 0
if command -v iw >/dev/null 2>&1 && iw dev "$I" set power_save off >/dev/null 2>&1; then say "đã tắt ($I, iw)"
elif command -v iwconfig >/dev/null 2>&1 && iwconfig "$I" power off >/dev/null 2>&1; then say "đã tắt ($I, iwconfig)"
else say "không tắt được ($I): máy không có iw/iwconfig hoặc driver không hỗ trợ"; fi
exit 0
