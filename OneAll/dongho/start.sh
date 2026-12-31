#!/bin/sh
# Chạy màn hình chờ/khóa nền. Tắt hẳn: tạo file "off" trong thư mục này rồi khởi động lại.
cd "$(dirname "$0")" || exit 0
[ -f off ] && exit 0
chmod +x ./dongho 2>/dev/null
# Vừa cập nhật: dừng bản khóa/thời tiết cũ còn chạy (không đụng khi đang khóa)
v=$(head -n1 ../VERSION 2>/dev/null)
if [ "$v" != "$(cat /tmp/oneall_dongho.ver 2>/dev/null)" ] && [ ! -f /tmp/oneall_dongho.stopped ]; then
  killall dongho 2>/dev/null && sleep 1
  [ -f /tmp/oneall_weather.pid ] && kill "$(cat /tmp/oneall_weather.pid)" 2>/dev/null
  rm -f /tmp/oneall_weather.pid
  echo "$v" > /tmp/oneall_dongho.ver
fi
# Múi giờ: máy không đặt thì dùng giờ Việt Nam (GMT+7)
z=$(date +%z 2>/dev/null)
case "$z" in ""|+0000) export TZ="<+07>-7";; *) export TZ="<${z%??}>$([ "${z%????}" = + ] && echo - || echo +)$(echo "$z" | cut -c2-3):$(echo "$z" | cut -c4-5)";; esac
# Chỉnh giờ chuẩn qua mạng (cần Wi-Fi), thử lại mỗi phút trong 30 phút đầu
(
  i=0
  while [ $i -lt 30 ]; do
    if ntpd -n -q -p pool.ntp.org || ntpdate pool.ntp.org; then hwclock -w -u; echo "da chinh gio: $(date)"; break; fi
    i=$((i+1)); sleep 60
  done
) >ntp.log 2>&1 </dev/null &
sh ./weather.sh >/dev/null 2>&1 </dev/null &
[ "$(wc -c < dongho.log 2>/dev/null || echo 0)" -gt 100000 ] && : > dongho.log
# nếu dongho thoát bất thường thì luôn đánh thức lại menu
( ./dongho >>dongho.log 2>&1 </dev/null; killall -CONT MainUI oneall chimbay 2>/dev/null; [ -f /tmp/oneall_dongho.stopped ] && kill -CONT $(cat /tmp/oneall_dongho.stopped) 2>/dev/null ) >/dev/null 2>&1 &
