#!/bin/sh
# One All - thả chim bay ra menu máy (mục Apps) NGAY KHI BẬT MÁY.
# Đặt ở <thẻ SD>/System/starts/03_oneall_chim.sh. Tự tìm One All trên thẻ (Apps/<tên>, App/<tên>, Tools/<máy>/<tên>.pak) nên không phụ thuộc
# tên thư mục. launch.sh của One All cũng tự chép file này vào đó mỗi lần mở/thoát. Tắt chim: tạo file chimbay/off (xem chimbay/start.sh).
SD="$(CDPATH= cd -- "$(dirname -- "$0")/../.." 2>/dev/null && pwd)"
[ -d "$SD/Apps" ] || [ -d "$SD/App" ] || [ -d "$SD/Tools" ] || SD=/mnt/SDCARD
for s in "$SD"/Apps/*/chimbay/start.sh "$SD"/App/*/chimbay/start.sh "$SD"/Tools/*/*.pak/chimbay/start.sh; do
  if [ -f "$s" ]; then sh "$s" >/dev/null 2>&1; break; fi
done
exit 0
