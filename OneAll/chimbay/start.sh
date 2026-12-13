#!/bin/sh
# Bật chim ở mục Apps của menu máy: bay vòng 10-15 giây rồi đậu trên ô One All 30 giây (chỉ hiện khi thấy ô đó). Tắt hẳn: tạo file tên "off" trong thư mục này.
cd "$(dirname "$0")" || exit 0
[ -f off ] && exit 0
chmod +x ./chimbay 2>/dev/null
killall chimbay 2>/dev/null
mkdir -p ../.guard
if command -v setsid >/dev/null 2>&1; then setsid ./chimbay >chimbay.log 2>&1 </dev/null &
else nohup ./chimbay >chimbay.log 2>&1 </dev/null & fi
