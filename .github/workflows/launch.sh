#!/bin/sh
# AThu - One All - launcher cho TrimUI Brick (Stock OS)
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cd "$APP_DIR" || exit 1
LOG="$APP_DIR/oneall.log"
DBG=/mnt/SDCARD/oneall_debug.log
# Không kế thừa biến SDL của launcher; để SDL tự chọn backend của thiết bị.
unset SDL_NO_OPENGL SDL_RENDER_DRIVER SDL_OPENGL_DRIVER SDL_DYNAMIC_API
unset SDL_VIDEO_EGL_DRIVER SDL_VIDEO_GL_DRIVER SDL_VIDEODRIVER
export ONEALL_HOME="$APP_DIR"
export ONEALL_APPS_ROOT="${ONEALL_APPS_ROOT:-/mnt/SDCARD/Apps}"
# Chỉ cần libSDL2 của firmware (chữ và nút bấm đã nhúng sẵn trong binary).
export LD_LIBRARY_PATH="/usr/trimui/lib:/usr/lib:/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
[ -s "$LOG" ] && mv -f "$LOG" "$LOG.1" 2>/dev/null
: > "$LOG"
echo "== One All $(date 2>/dev/null) app=$APP_DIR" >> "$LOG"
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
# Relax: chép app trong Relax/ (vd TikTokLite) sang Apps/ và gán nhóm "Thư giãn" (chạy 1 lần, sau đó chỉ cập nhật khi bản trong gói mới hơn).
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
"$APP_DIR/oneall" "$@" >> "$LOG" 2>&1
RC=$?
echo "== exit code $RC" >> "$LOG"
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
# Bản sao log ở gốc thẻ SD để dễ lấy khi cần gửi báo lỗi.
cp "$LOG" "$DBG" 2>/dev/null
exit $RC
