#!/bin/sh
# AThu - One All - launcher cho TrimUI Brick (Stock / CrossMix / StockMix / NextUI / SpruceOS). v1.6.0: tự khớp firmware (xem scripts/fw.sh; mỗi lần mở chỉ đọc dấu vân tay, đổi thì tự Fix FW)
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$APP_DIR" || exit 1
LOG="$APP_DIR/oneall.log"
killall chimbay 2>/dev/null   # chủ nhân vào app: chim về tổ
# Gốc thẻ SD và thư mục app suy ra từ vị trí One All (Apps/ của Stock, App/ của SpruceOS, Tools/<máy>/X.pak của NextUI), không còn cố định /mnt/SDCARD/Apps.
if [ -z "${ONEALL_SD:-}" ]; then
  case "$APP_DIR" in
    */Tools/*/*.pak) ONEALL_SD="${APP_DIR%%/Tools/*}";;
    */Apps/*|*/App/*) ONEALL_SD="${APP_DIR%%/App*/*}";;
    *) ONEALL_SD=/mnt/SDCARD;;
  esac
fi
export ONEALL_SD
export PYTHONDONTWRITEBYTECODE=1
rm -rf "$APP_DIR/Relax/__pycache__"   # rác Python, từng bị báo nhầm là app thiếu launch.sh
# Chiếu tivi: đã từng chọn tivi thì mở One All là tự dò và nối lại (tắt: tạo file cast/noauto)
if [ -s "$APP_DIR/cast/tv.last" ] && [ ! -f "$APP_DIR/cast/noauto" ]; then
  p=$(cat "$APP_DIR/cast/cast.pid" 2>/dev/null)
  grep -q cast.py "/proc/${p:-0}/cmdline" 2>/dev/null || setsid sh "$APP_DIR/cast/start.sh" >/dev/null 2>&1 </dev/null &
fi
# Màn hình chờ/khóa ở menu máy: chạy nền ngay và tự chạy khi bật máy
if [ -f "$APP_DIR/dongho/start.sh" ]; then
  mkdir -p "$ONEALL_SD/System/starts" 2>/dev/null
  printf '#!/bin/sh\nsh "%s/dongho/start.sh"\n' "$APP_DIR" > "$ONEALL_SD/System/starts/04_oneall_dongho.sh" 2>/dev/null
  chmod +x "$ONEALL_SD/System/starts/04_oneall_dongho.sh" 2>/dev/null
  sh "$APP_DIR/dongho/start.sh"
fi
DBG="$ONEALL_SD/oneall_debug.log"
# Không kế thừa biến SDL của launcher; để SDL tự chọn backend của thiết bị.
unset SDL_NO_OPENGL SDL_RENDER_DRIVER SDL_OPENGL_DRIVER SDL_DYNAMIC_API
unset SDL_VIDEO_EGL_DRIVER SDL_VIDEO_GL_DRIVER SDL_VIDEODRIVER
export ONEALL_HOME="$APP_DIR"
sh "$APP_DIR/scripts/wifi_perf.sh" >/dev/null 2>&1 &
if [ -z "${ONEALL_APPS_ROOT:-}" ]; then
  case "$APP_DIR" in
    */Apps/*|*/App/*) ONEALL_APPS_ROOT="$(dirname "$APP_DIR")";;
    *) if [ -d "$ONEALL_SD/Apps" ]; then ONEALL_APPS_ROOT="$ONEALL_SD/Apps"; elif [ -d "$ONEALL_SD/App" ]; then ONEALL_APPS_ROOT="$ONEALL_SD/App"; else ONEALL_APPS_ROOT="$ONEALL_SD/Apps"; fi;;
  esac
fi
# Hồ sơ firmware do "Fix FW" ghi (.fw/env.sh): thư mục app, thư viện thêm, cách vẽ đã thử ổn. Nạp sau các lệnh unset SDL ở trên.
[ -f "$APP_DIR/.fw/env.sh" ] && . "$APP_DIR/.fw/env.sh"
export ONEALL_APPS_ROOT
# NextUI/MinUI: One All nằm ở Tools/<máy>/X.pak; thư mục Tools/<máy> là nơi có các app .pak để tab Ứng dụng quét.
case "$APP_DIR" in */Tools/*/*.pak) ONEALL_PAK_ROOT="$(dirname "$APP_DIR")";; *) ONEALL_PAK_ROOT="";; esac
export ONEALL_PAK_ROOT
# Chỉ cần libSDL2 của firmware (chữ và nút bấm đã nhúng sẵn trong binary).
export LD_LIBRARY_PATH="/usr/trimui/lib:/usr/lib:/lib${ONEALL_LD_EXTRA:+:$ONEALL_LD_EXTRA}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
if [ "${ONEALL_FWTRY:-0}" -gt 0 ]; then :; else [ -s "$LOG" ] && mv -f "$LOG" "$LOG.1" 2>/dev/null; : > "$LOG"; fi   # lần thử lại sau Fix FW: ghi nối tiếp để giữ cả lần lỗi
echo "== One All $(date 2>/dev/null) app=$APP_DIR" >> "$LOG"
# Tự nhận diện firmware (v1.6.0): so dấu vân tay với lần trước; khác hoặc chưa có hồ sơ thì Fix FW tự động, rồi nạp lại hồ sơ.
if [ -f "$APP_DIR/scripts/fw.sh" ]; then
  sh "$APP_DIR/scripts/fw.sh" auto >> "$LOG" 2>&1
  if [ -f "$APP_DIR/.fw/env.sh" ]; then
    . "$APP_DIR/.fw/env.sh"
    export ONEALL_APPS_ROOT
    export LD_LIBRARY_PATH="/usr/trimui/lib:/usr/lib:/lib${ONEALL_LD_EXTRA:+:$ONEALL_LD_EXTRA}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  fi
fi
# OTA: nếu có file cập nhật mới trên thẻ SD thì tự áp dụng (có sao lưu, tự hoàn tác nếu lỗi).
# Nếu có OTA_URL trong ota.conf, kiểm tra mạng chạy NỀN (không làm chậm lúc mở).
RUN_PENDING=0
[ -f "$APP_DIR/.ota/pending" ] && RUN_PENDING=1
if [ -f "$APP_DIR/scripts/ota.sh" ] && [ "${ONEALL_RETRY:-0}" != 1 ]; then
  sh "$APP_DIR/scripts/ota.sh" local >> "$LOG" 2>&1
  [ -f "$APP_DIR/.ota/pending" ] && RUN_PENDING=1
  if [ -f "$APP_DIR/ota.conf" ] && grep -q '^OTA_URL=.' "$APP_DIR/ota.conf" 2>/dev/null && ! grep -q '^OTA_AUTO=0' "$APP_DIR/ota.conf" 2>/dev/null; then
    # v1.2.9: mặc định CHỈ THÔNG BÁO (chấm đỏ + toast), không tự cài. Muốn tự cài như bản cũ: thêm OTA_AUTO_INSTALL=1 vào ota.conf.
    if grep -q '^OTA_AUTO_INSTALL=1' "$APP_DIR/ota.conf" 2>/dev/null; then
      sh "$APP_DIR/scripts/ota.sh" online >/dev/null 2>&1 &
    else
      sh "$APP_DIR/scripts/ota.sh" notify >/dev/null 2>&1 &
    fi
  fi
fi
# Chỉ theo dõi app (không có OTA_URL): vẫn kiểm tra bản mới của các app có update.conf / apps_update.conf.
if [ -f "$APP_DIR/scripts/ota.sh" ] && ! grep -q '^OTA_URL=.' "$APP_DIR/ota.conf" 2>/dev/null; then
  sh "$APP_DIR/scripts/ota.sh" notify >/dev/null 2>&1 &
fi
# Relax (v1.4.2): TikTok chạy thẳng từ tab Thư giãn; script này chỉ dọn bản cũ của v1.4.1 một lần.
[ -f "$APP_DIR/scripts/relax.sh" ] && sh "$APP_DIR/scripts/relax.sh" >> "$LOG" 2>&1
uname -a >> "$LOG" 2>&1
ls /dev/input >> "$LOG" 2>&1
if [ ! -f "$APP_DIR/oneall" ]; then echo "LOI: thieu binary $APP_DIR/oneall" >> "$LOG"; cp "$LOG" "$DBG" 2>/dev/null; exit 127; fi
chmod +x "$APP_DIR/oneall" 2>/dev/null || true
# Ghi trạng thái Wi-Fi và bằng chứng thô vào log (gửi oneall_debug.log nếu Wi-Fi báo sai).
"$APP_DIR/oneall" --wifi-status >> "$LOG" 2>&1 || true
# Nếu trước đó đã bật RAM ảo, áp dụng lại (chạy nền, bỏ qua nếu đang bật sẵn).
if [ -s "$APP_DIR/swap.cfg" ] && [ -f "$APP_DIR/scripts/swap.sh" ]; then
  sh "$APP_DIR/scripts/swap.sh" boot >> "$LOG" 2>&1 &
fi
T0=$(date +%s 2>/dev/null || echo 0)
"$APP_DIR/oneall" "$@" >> "$LOG" 2>&1
RC=$?
T1=$(date +%s 2>/dev/null || echo 0)
echo "== exit code $RC (chạy $((T1-T0))s)" >> "$LOG"
# Bản vừa cập nhật mà thoát lỗi ngay lần chạy đầu -> hoàn tác về bản cũ và mở lại bản cũ.
if [ "$RUN_PENDING" = 1 ] && [ -f "$APP_DIR/.ota/pending" ]; then
  if [ "$RC" -ne 0 ]; then
    echo "== Ban moi loi (rc=$RC): hoan tac" >> "$LOG"
    cp "$APP_DIR/.ota/pending" "$APP_DIR/.ota/bad_version" 2>/dev/null
    sh "$APP_DIR/scripts/ota.sh" rollback >> "$LOG" 2>&1
    cp "$LOG" "$DBG" 2>/dev/null
    ONEALL_RETRY=1 exec sh "$APP_DIR/launch.sh" "$@"
  else
    rm -f "$APP_DIR/.ota/pending"
  fi
fi
# v1.6.0 - Tự sửa theo firmware: One All thoát lỗi ngay (<6s) => Fix FW (lần 1), thử vẽ phần mềm (lần 2), rồi báo cáo.
# Lần chạy tốt sau khi đã thử => giữ lại cấu hình đó. Không áp dụng cho các lệnh phụ (--version, --wifi-status...).
FWTRY="${ONEALL_FWTRY:-0}"
if [ -f "$APP_DIR/scripts/fw.sh" ] && [ "$#" -eq 0 ]; then
  if [ "$RC" -ne 0 ] && [ $((T1-T0)) -lt 6 ]; then
    if [ "$FWTRY" -lt 2 ]; then
      FWTRY=$((FWTRY+1))
      echo "== Thoát sớm rc=$RC: tự Fix FW lần $FWTRY" >> "$LOG"
      sh "$APP_DIR/scripts/fw.sh" ladder "$FWTRY" >> "$LOG" 2>&1
      cp "$LOG" "$DBG" 2>/dev/null
      ONEALL_FWTRY=$FWTRY ONEALL_RETRY=1 exec sh "$APP_DIR/launch.sh"
    else
      echo "== Đã thử Fix FW 2 lần vẫn lỗi: ghi báo cáo" >> "$LOG"
      sh "$APP_DIR/scripts/fw.sh" giveup >> "$LOG" 2>&1
    fi
  elif [ "$FWTRY" -gt 0 ]; then
    sh "$APP_DIR/scripts/fw.sh" confirm >> "$LOG" 2>&1
  fi
fi
# Bản sao log ở gốc thẻ SD để dễ lấy khi cần gửi báo lỗi.
cp "$LOG" "$DBG" 2>/dev/null
# Chim bay ra menu máy (mục Apps) khi thoát One All, và MẶC ĐỊNH cũng tự bay ngay khi bật máy: chép chimbay/boot_hook.sh vào
# System/starts (v2.0.7: tạo thư mục nếu chưa có; bỏ điều kiện "phải có sẵn System/starts" và "chỉ sau khi thoát One All lần đầu").
if [ -f "$APP_DIR/chimbay/boot_hook.sh" ]; then
  mkdir -p "$ONEALL_SD/System/starts" 2>/dev/null
  if [ -d "$ONEALL_SD/System/starts" ] && ! cmp -s "$APP_DIR/chimbay/boot_hook.sh" "$ONEALL_SD/System/starts/03_oneall_chim.sh" 2>/dev/null; then
    cp "$APP_DIR/chimbay/boot_hook.sh" "$ONEALL_SD/System/starts/03_oneall_chim.sh" 2>/dev/null
    chmod +x "$ONEALL_SD/System/starts/03_oneall_chim.sh" 2>/dev/null
  fi
fi
if [ "$#" -eq 0 ] && [ -f "$APP_DIR/chimbay/start.sh" ]; then
  rm -f "$APP_DIR/.guard/prey.away"
  sh "$APP_DIR/chimbay/start.sh"
fi
exit $RC
