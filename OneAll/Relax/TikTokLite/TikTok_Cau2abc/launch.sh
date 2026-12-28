#!/bin/sh
# TikTok Cau2abc (TikTok Brick) 2.0 StatusFix1 / Stock (+OneAll v1.9.8: start-action open / then=open)
cd "$(dirname "$0")" || exit 1
PAK_DIR=$(pwd)
# ---- OneAll v2.0.7b: giao diện mặc định = TikTok Lite (kiểu TikTok) ----------------------------------------------
# bricktok.elf (giao diện gốc) không có mã nguồn nên không sửa được; engine BrickTok (resolver, đăng nhập QR, phiên, cấu hình,
# userdata) GIỮ NGUYÊN, chỉ đổi phần hiển thị: mở TikTok Lite dùng chung userdata này. Không có TikTok Lite, hoặc lỗi -> chạy bricktok.elf như cũ.
# Vào giao diện gốc: Cài đặt > Tài khoản > "Giao diện khi mở TikTok Cau2abc" = BrickTok gốc (tạo userdata/classic_ui),
# hoặc BT_CLASSIC=1, hoặc Tài khoản TikTok > Giao diện gốc TikTok Brick (start-action open).
BT_PRE_DATA="${BT_DATA_DIR:-$PAK_DIR/userdata}"
BT_LITE=
if [ -z "$BT_CLASSIC" ] && [ ! -f "$BT_PRE_DATA/start-action" ] && [ ! -f "$BT_PRE_DATA/classic_ui" ]; then
 for BT_LC in "$PAK_DIR/.." "$PAK_DIR/../OneAll/Relax/TikTokLite" /mnt/SDCARD/Apps/OneAll/Relax/TikTokLite; do
  if [ -f "$BT_LC/launch.sh" ] && [ -f "$BT_LC/ui.py" ]; then BT_LITE=$(cd "$BT_LC" && pwd); break; fi
 done
 [ -n "$BT_LITE" ] && [ -f "$BT_LITE/data/bricktok/classic_ui" ] && BT_LITE=
fi
if [ -n "$BT_LITE" ]; then
 mkdir -p "$BT_PRE_DATA" 2>/dev/null
 printf 'launcher v2.0.7b mo giao dien TikTok Lite: %s\n' "$BT_LITE" >> "$BT_PRE_DATA/tiktok.log" 2>/dev/null
 sh "$BT_LITE/launch.sh"; BT_LRC=$?
 [ "$BT_LRC" = 0 ] && exit 0
 printf 'launcher v2.0.7b TikTok Lite thoat ma=%s -> chay giao dien BrickTok goc\n' "$BT_LRC" >> "$BT_PRE_DATA/tiktok.log" 2>/dev/null
fi
export BT_ROM=stock
BTK_RUNTIME=/mnt/SDCARD/Apps/BTK
# Matched private SDL 2.26.1 has the TrimUI mali framebuffer backend.
export LD_LIBRARY_PATH="$BTK_RUNTIME/lib-fallback${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export SDL_VIDEODRIVER=mali
umask 077
# Read existing CA files only. Never source a ROM certificate installer in
# the app shell: it can inherit launch arguments and modify unrelated paths.
BT_SELECTED_CA=
for BT_CA_CANDIDATE in /mnt/SDCARD/.system/shared/ssl/ca-certificates.crt "$PAK_DIR/cacert.pem" /etc/ssl/certs/ca-certificates.crt; do
 if [ -r "$BT_CA_CANDIDATE" ]; then BT_SELECTED_CA="$BT_CA_CANDIDATE";break;fi
done
if [ -n "$BT_SELECTED_CA" ]; then
 export SSL_CERT_FILE="$BT_SELECTED_CA" NX_CA_BUNDLE="$BT_SELECTED_CA" CURL_CA_BUNDLE="$BT_SELECTED_CA"
fi
DATA="${BT_DATA_DIR:-$PAK_DIR/userdata}"   # TikTok Lite (OneAll) tro vao data/bricktok cua no de OTA giu dang nhap
export BT_APP_DIR="$PAK_DIR" BT_DATA="$DATA" BT_WEB_SESSION_DIR="$DATA/web-session" BT_RES="$PAK_DIR/res" SDL_NOMOUSE=1
export BT_WEB_MANAGED=1 BT_AUTH_FAILED=0 GOMAXPROCS=2 GOMEMLIMIT=64MiB GOGC=80 GODEBUG=
# v1.9.3: trước đây gộp một lệnh mkdir ... || exit 2 nên chỉ cần Videos/BrickTok không tạo được là app thoát im lặng mã 2 (văng về One All).
# Nay: thư mục dữ liệu bắt buộc (ghi log rõ thư mục nào lỗi), thư mục video tải về chỉ là phụ -> lỗi thì bỏ qua.
bt_log(){ printf '%s\n' "$*" >> "$DATA/tiktok.log" 2>/dev/null || printf '%s\n' "$*" >> /tmp/bricktok_launch.log 2>/dev/null; }
for BT_MK in "$BT_WEB_SESSION_DIR" "$DATA/native-core"; do
 if ! mkdir -p "$BT_MK" 2>/dev/null; then
  mkdir -p "$DATA" 2>/dev/null; bt_log "launcher FATAL mkdir_failed dir=$BT_MK"
  printf 'launcher FATAL mkdir_failed dir=%s\n' "$BT_MK" >> /tmp/bricktok_launch.log 2>/dev/null
  exit 2
 fi
done
# v2.0.2: hồ sơ lưu từ bản cũ (state.json) còn tên cũ của trình phát -> đổi sang @cau2abc.player, giữ bản gốc ở state.json.oneall.bak
BT_ST="$DATA/state.json"
if [ -f "$BT_ST" ] && grep -qi '[n][x][t]\.player' "$BT_ST" 2>/dev/null; then
 [ -e "$BT_ST.oneall.bak" ] || cp "$BT_ST" "$BT_ST.oneall.bak" 2>/dev/null
 if sed 's/[Nn][Xx][Tt]\.[Pp][Ll][Aa][Yy][Ee][Rr]/cau2abc.player/g' "$BT_ST" > "$BT_ST.tmp" 2>/dev/null && [ -s "$BT_ST.tmp" ]; then mv -f "$BT_ST.tmp" "$BT_ST" && bt_log "launcher profile_handle -> cau2abc.player"
 else rm -f "$BT_ST.tmp"; fi
fi
mkdir -p /mnt/SDCARD/Videos/BrickTok 2>/dev/null || bt_log "launcher warn mkdir_failed dir=/mnt/SDCARD/Videos/BrickTok (bo qua)"
bt_log "launcher start pid=$$ pak=$PAK_DIR data=$DATA ret_mark=${TT_RET_MARK:-} sdl=${SDL_VIDEODRIVER:-}"
unset BT_RUNTIME_PREPARED
# ---- v1.9.9: KHONG de dang nhap lai/that bai lam MAT phien dang nhap cu --------------------------------------
# Truoc khi xoa phien de quet QR moi, sao luu native-core + web-session + web-profile vao $DATA/session-backup.
# Dang nhap moi that bai (hoac bi ngat giua chung) thi tra phien cu ve; thanh cong thi xoa ban sao luu.
bt_backup_session(){
 rm -rf "$DATA/session-backup"
 [ -s "$DATA/native-core/session.json" ] || return 0
 mkdir -p "$DATA/session-backup" 2>/dev/null || return 0
 BT_BAK_OK=1
 for BT_D in native-core web-session web-profile; do
  [ -d "$DATA/$BT_D" ] && { cp -R "$DATA/$BT_D" "$DATA/session-backup/" 2>/dev/null || BT_BAK_OK=0; }
 done
 if [ "$BT_BAK_OK" = 1 ]; then : > "$DATA/session-backup/.complete"; printf '%s\n' 'launcher v1.9.9 session_backup=ok' >> "$DATA/tiktok.log"
 else rm -rf "$DATA/session-backup"; printf '%s\n' 'launcher v1.9.9 session_backup=failed (khong du cho/loi ghi) - bo qua' >> "$DATA/tiktok.log"; fi
}
bt_restore_session(){
 [ -f "$DATA/session-backup/.complete" ] || { rm -rf "$DATA/session-backup"; return 1; }
 for BT_D in native-core web-session web-profile; do
  if [ -d "$DATA/session-backup/$BT_D" ]; then rm -rf "$DATA/$BT_D"; cp -R "$DATA/session-backup/$BT_D" "$DATA/$BT_D" 2>/dev/null; fi
 done
 rm -f "$DATA/native-core/warm-incomplete" "$BT_WEB_SESSION_DIR/native-manual-required" "$BT_WEB_SESSION_DIR/native-core-error"
 rm -rf "$DATA/session-backup"
 : > "$DATA/session-restored"
 printf '%s\n' 'launcher v1.9.9 session_restored=1 (giu phien dang nhap cu)' >> "$DATA/tiktok.log"
 return 0
}
# May tat/bi ngat giua luc dang nhap lai: con ban sao luu ma khong co phien -> tra phien cu ve; co phien roi -> xoa ban sao luu.
if [ -d "$DATA/session-backup" ]; then
 if [ -s "$DATA/native-core/session.json" ]; then rm -rf "$DATA/session-backup"; else bt_restore_session; fi
fi
# One-time migration of the already logged-in Test5 profile. Later guest choices stay off.
if [ ! -f "$DATA/native-core/migrated-v1" ]; then
 [ -d "$DATA/web-profile/data" ] && printf '%s' 1 > "$BT_WEB_SESSION_DIR/active"
 printf '%s' 1 > "$DATA/native-core/migrated-v1"
fi
# Do not automatically re-enter an interrupted login/renewal on next boot.
if [ -f "$DATA/native-core/warm-incomplete" ] || { [ -f "$BT_WEB_SESSION_DIR/active" ] && [ ! -s "$DATA/native-core/session.json" ]; }; then
 printf '%s' 1 > "$BT_WEB_SESSION_DIR/native-manual-required"
 printf '%s' verify > "$BT_WEB_SESSION_DIR/state"
 rm -f "$BT_WEB_SESSION_DIR/native-refresh-request" "$DATA/native-core/warm-incomplete"
 export BT_AUTH_FAILED=1
 printf '%s\n' 'launcher loginstart7 recovered_interrupted_login=1 manual_retry=1' >> "$DATA/tiktok.log"
fi
CPU=/sys/devices/system/cpu/cpu0/cpufreq
OLD_GOV=$(cat "$CPU/scaling_governor" 2>/dev/null)
OLD_MIN=$(cat "$CPU/scaling_min_freq" 2>/dev/null)
OLD_MAX=$(cat "$CPU/scaling_max_freq" 2>/dev/null)
APP_PID=;CORE_PID=
# Stock app markers: only create absent markers and remove our own on exit.
BT_OWN_STAY_AWAKE=0;BT_OWN_STAY_ALIVE=0
if [ ! -e /tmp/stay_awake ]; then printf '%s' 1 > /tmp/stay_awake && BT_OWN_STAY_AWAKE=1;fi
if [ ! -e /tmp/stay_alive ]; then printf '%s' 1 > /tmp/stay_alive && BT_OWN_STAY_ALIVE=1;fi
ENDPOINT="$DATA/tiktok.endpoint"
stop_core(){
 if [ -n "$CORE_PID" ]; then
  kill "$CORE_PID" 2>/dev/null
  count=0
  while kill -0 "$CORE_PID" 2>/dev/null && [ "$count" -lt 100 ]; do sleep 0.1;count=$((count+1));done
  kill -KILL "$CORE_PID" 2>/dev/null || :
  wait "$CORE_PID" 2>/dev/null
  CORE_PID=
 fi
 rm -f "$ENDPOINT"
 unset BT_NATIVE_PROVIDER_PID BT_TIKTOK_ENDPOINT
}
cleanup(){
 BT_RC=$?
 trap - EXIT INT TERM HUP
 bt_log "launcher cleanup rc=$BT_RC"
 if [ -n "$APP_PID" ]; then
  kill "$APP_PID" 2>/dev/null
  count=0
  while kill -0 "$APP_PID" 2>/dev/null && [ "$count" -lt 100 ]; do sleep 0.1;count=$((count+1));done
  kill -KILL "$APP_PID" 2>/dev/null || :
  wait "$APP_PID" 2>/dev/null;APP_PID=
 fi
 stop_core
 [ "$BT_OWN_STAY_AWAKE" = 1 ] && [ "$(cat /tmp/stay_awake 2>/dev/null)" = 1 ] && rm -f /tmp/stay_awake
 [ "$BT_OWN_STAY_ALIVE" = 1 ] && [ "$(cat /tmp/stay_alive 2>/dev/null)" = 1 ] && rm -f /tmp/stay_alive
 [ -n "$OLD_GOV" ] && echo "$OLD_GOV" > "$CPU/scaling_governor" 2>/dev/null
 [ -n "$OLD_MIN" ] && echo "$OLD_MIN" > "$CPU/scaling_min_freq" 2>/dev/null
 [ -n "$OLD_MAX" ] && echo "$OLD_MAX" > "$CPU/scaling_max_freq" 2>/dev/null
}
trap cleanup EXIT
trap 'exit 143' INT TERM HUP
chmod u+x ./bricktok.elf ./bricktok-resolver 2>/dev/null || :
chmod u+x "$BTK_RUNTIME/lib/ld-linux-aarch64.so.1" 2>/dev/null || :
echo schedutil > "$CPU/scaling_governor" 2>/dev/null
echo 408000 > "$CPU/scaling_min_freq" 2>/dev/null
# Reject text/CA bundles before the shell can interpret them as programs.
core_valid(){
 BT_CORE_HEADER=$(od -An -tx1 -N20 "$PAK_DIR/bricktok-resolver" 2>/dev/null | tr -d ' \n')
 if [ "${#BT_CORE_HEADER}" -ne 40 ]; then return 1;fi
 case "$BT_CORE_HEADER" in 7f454c46020101*b700) :;; *) return 1;; esac
 if [ ! -s "$PAK_DIR/bricktok-resolver.sha256" ]; then return 1;fi
 if command -v sha256sum >/dev/null 2>&1; then
  (cd "$PAK_DIR" && sha256sum -c ./bricktok-resolver.sha256 >/dev/null 2>&1) || return 1
 fi
 return 0
}
core_error(){
 printf '%s' "$1" > "$BT_WEB_SESSION_DIR/native-core-error"
 printf '%s' error > "$BT_WEB_SESSION_DIR/state"
 printf 'launcher loginfix1 error=%s\n' "$1" >> "$DATA/tiktok.log"
}
start_core(){
 unset BT_TIKTOK_ENDPOINT
 if ! core_valid; then
  CORE_PID=;unset BT_NATIVE_PROVIDER_PID
  core_error core_file_invalid
  return 1
 fi
 rm -f "$BT_WEB_SESSION_DIR/native-core-error"

 rm -f "$ENDPOINT"
 ./bricktok-resolver --endpoint-file "$ENDPOINT" --cache-dir "$DATA/tiktok-cache" >> "$DATA/tiktok.log" 2>&1 & CORE_PID=$!
 count=0
 while [ ! -s "$ENDPOINT" ] && [ "$count" -lt 80 ]; do
  kill -0 "$CORE_PID" 2>/dev/null || break
  sleep 0.1;count=$((count+1))
 done
 export BT_NATIVE_PROVIDER_PID="$CORE_PID"
 if [ -s "$ENDPOINT" ] && kill -0 "$CORE_PID" 2>/dev/null; then
  BT_TIKTOK_ENDPOINT=$(cat "$ENDPOINT");export BT_TIKTOK_ENDPOINT
 else
  core_error core_start_failed
 fi
}
warm(){
 stop_core
 if ! core_valid; then core_error core_file_invalid;return 1;fi
 rm -f "$BT_WEB_SESSION_DIR/native-core-error"
 printf 'launcher loginfix1 warm=%s begin\n' "$1" >> "$DATA/tiktok.log"
 printf '%s' "$1" > "$DATA/native-core/warm-incomplete"
 rm -f "$BT_WEB_SESSION_DIR/native-refresh-request"
 # Preparation finishes before the native authentication deadline starts.
 printf '%s\n' 'launcher loginstart7 runtime_prepare_begin' >> "$DATA/tiktok.log"
 if [ "$1" = logout ]; then result=0;else
  /bin/sh "$BTK_RUNTIME/runtime-check.sh" web >> "$DATA/web-health.log" 2>&1
  result=$?
 fi
 if [ "$result" -eq 0 ]; then
  printf '%s\n' 'launcher loginstart7 runtime_prepare_ready' >> "$DATA/tiktok.log"
  BT_RUNTIME_PREPARED=1 ./bricktok-resolver --native-warm "$1" >> "$DATA/tiktok.log" 2>&1 & CORE_PID=$!
  wait "$CORE_PID";result=$?;CORE_PID=
 fi
 rm -f "$DATA/native-core/warm-incomplete"
 printf 'launcher loginfix1 warm_exit=%s\n' "$result" >> "$DATA/tiktok.log"
 if [ "$result" -ne 0 ]; then
  export BT_AUTH_FAILED=1
  printf '%s' 1 > "$BT_WEB_SESSION_DIR/native-manual-required"
  printf '%s' verify > "$BT_WEB_SESSION_DIR/state"
 else
  export BT_AUTH_FAILED=0
  rm -f "$BT_WEB_SESSION_DIR/native-manual-required"
 fi
}
# LoginCache Addon 1: an explicit login starts with a clean app-owned profile.
# Native17 implements local logout without starting WebKit. Reuse that code so
# this shell patch never guesses cookie database paths or deletes app settings.
login_cache_fresh(){
 stop_core
 if ! core_valid; then
  export BT_AUTH_FAILED=1
  core_error core_file_invalid
  return 1
 fi
 BT_LOGIN_CACHE_CORE_SHA=
 BT_LOGIN_CACHE_CORE_NAME=
 read -r BT_LOGIN_CACHE_CORE_SHA BT_LOGIN_CACHE_CORE_NAME < "$PAK_DIR/bricktok-resolver.sha256"
 if [ "$BT_LOGIN_CACHE_CORE_SHA" != "23bb9363bd6a8a8fc6307f96e81f1498cafe345b8766f7c892a717eccdd3381f" ]; then
  export BT_AUTH_FAILED=1
  core_error login_cache_addon_requires_native17
  return 1
 fi
 bt_backup_session
 printf '%s\n' 'launcher login-cache-addon1 phase=clear_old_login begin' >> "$DATA/tiktok.log"
 warm logout
 BT_LOGIN_CACHE_RESET_RC=$?
 if [ "$BT_LOGIN_CACHE_RESET_RC" -ne 0 ] || [ "${BT_AUTH_FAILED:-1}" != 0 ]; then
  export BT_AUTH_FAILED=1
  printf '%s\n' 'launcher login-cache-addon1 phase=clear_old_login failed' >> "$DATA/tiktok.log"
  bt_restore_session
  return 1
 fi
 printf '%s\n' 'launcher login-cache-addon1 phase=fresh_qr begin' >> "$DATA/tiktok.log"
 BT_LOGIN_T0=$(date +%s)
 warm login
 # v1.9.9: trinh duyet QR sap/dong NGAY (duoi 25 giay: web_helper_closed, page_wait loi som) thi tu thu lai 1 lan
 if [ "${BT_AUTH_FAILED:-1}" != 0 ]; then
  BT_LOGIN_DT=$(( $(date +%s) - BT_LOGIN_T0 ))
  if [ "$BT_LOGIN_DT" -lt 25 ]; then
   printf 'launcher v1.9.9 login_retry after=%ss\n' "$BT_LOGIN_DT" >> "$DATA/tiktok.log"
   warm login
  fi
 fi
 if [ "${BT_AUTH_FAILED:-1}" = 0 ]; then rm -rf "$DATA/session-backup" "$DATA/session-restored"
 else bt_restore_session; fi
}

# The full installer has its own loader and SDL/font/image libraries. Keep
# the ROM's hardware SDL preferred over the supplied fallback, as in run-web.
# This also avoids requiring another Cau2abc application to provide shared libs.
run_native_gui(){
 if [ -r "$BTK_RUNTIME/runtime-prepare.sh" ]; then
  /bin/sh "$BTK_RUNTIME/runtime-prepare.sh" gui >> "$DATA/tiktok.log" 2>&1 || exit 79
 fi
 if [ ! -x "$BTK_RUNTIME/lib/ld-linux-aarch64.so.1" ]; then
  printf '%s\n' 'full_install_error runtime_loader_missing' >> "$DATA/tiktok.log"
  exit 127
 fi
 . "$BTK_RUNTIME/graphics-env.sh"
 btk_graphics_prepare "$BTK_RUNTIME" "$PAK_DIR/bricktok-gpu-probe" "$DATA/graphics.log" "${BT_GPU_LIB_DIR:-}"
 exec "$BTK_RUNTIME/lib/ld-linux-aarch64.so.1" \
  --library-path "$BTK_GRAPHICS_LIBRARY_PATH" \
  "$PAK_DIR/bricktok.elf"
}
# v1.9.6: dang nhap that bai -> gom chan doan ra goc the nho (KHONG lay cookie/session).
login_report(){
 {
  echo "== $(date) dang nhap TikTok that bai"
  echo "HOME=$HOME"; echo "PATH=$PATH"; echo "LD_LIBRARY_PATH=$LD_LIBRARY_PATH"; echo "SDL_VIDEODRIVER=$SDL_VIDEODRIVER"
  echo "-- tiktok.log"; tail -n 30 "$DATA/tiktok.log"
  echo "-- web-health.log"; tail -n 60 "$DATA/web-health.log"
  echo "-- BTK"; ls -l "$BTK_RUNTIME" "$BTK_RUNTIME/bin"
  echo "-- start-web.sh"; head -n 250 "$BTK_RUNTIME/start-web.sh"
 } > /mnt/SDCARD/bricktok_login_debug.log 2>&1
}
# ---- Mo tu TikTok Lite (OneAll) ----------------------------------------------
# userdata/start-action: dong 1 = login | logout, dong 2 (tuy chon) = return=/mnt/SDCARD/Apps/<App>
# -> chay dung buoc dang nhap/dang xuat nhu SELECT+X, ghi userdata/login-result (ok|fail),
#    roi QUAY VE app do (khong mo giao dien BrickTok). Khong co return= thi vao giao dien nhu thuong.
FIRST_ACTION=;RETURN_DIR=;BT_RETURN_NOW=;BT_THEN_OPEN=
if [ -f "$DATA/start-action" ]; then
 FIRST_ACTION=$(sed -n 1p "$DATA/start-action" 2>/dev/null | tr -d '\r')
 RETURN_DIR=$(sed -n 2p "$DATA/start-action" 2>/dev/null | tr -d '\r' | sed -n 's/^return=//p')
 # v1.9.8: dong 3 (tuy chon) "then=open" = dang nhap xong thi VAO THANG giao dien BrickTok (xem tai khoan/video cua minh)
 BT_THEN_OPEN=$(sed -n 3p "$DATA/start-action" 2>/dev/null | tr -d '\r' | sed -n 's/^then=//p')
 rm -f "$DATA/start-action"
fi
# v1.9.8: start-action = open -> mo thang giao dien BrickTok bang phien da dang nhap (khong dang xuat, khong dang nhap lai)
if [ "$FIRST_ACTION" = open ]; then
 printf 'launcher start-action=open (vao giao dien BrickTok, giu phien dang nhap)\n' >> "$DATA/tiktok.log"
 FIRST_ACTION=;RETURN_DIR=;BT_THEN_OPEN=
fi
case "$FIRST_ACTION" in login|logout) printf 'launcher start-action=%s return=%s\n' "$FIRST_ACTION" "$RETURN_DIR" >> "$DATA/tiktok.log" ;; *) FIRST_ACTION= ;; esac
case "$RETURN_DIR" in /mnt/SDCARD/Apps/*) case "$RETURN_DIR" in *..*) RETURN_DIR= ;; esac ;; *) RETURN_DIR= ;; esac
# No unconditional WebKit launch: cache validation and prefetch happen in native.
while :; do
 if [ -n "$FIRST_ACTION" ]; then
  ACTION=$FIRST_ACTION;FIRST_ACTION=;APP_STATUS=0
  [ -n "$RETURN_DIR" ] && [ -f "$RETURN_DIR/launch.sh" ] && BT_RETURN_NOW=1
 else
 start_core
 rm -f "$BT_WEB_SESSION_DIR/launch-action"
 printf '%s\n' 'launcher loginstart7 ui_begin' >> "$DATA/tiktok.log"
 run_native_gui >> "$DATA/BrickTok.txt" 2>&1 & APP_PID=$!
 wait "$APP_PID";APP_STATUS=$?;APP_PID=
 printf 'native_ui_exit code=%s\n' "$APP_STATUS" >> "$DATA/tiktok.log"
 ACTION=$(cat "$BT_WEB_SESSION_DIR/launch-action" 2>/dev/null)
 rm -f "$BT_WEB_SESSION_DIR/launch-action"
 stop_core
 fi
 case "$ACTION" in
 search)
  BT_SEARCH_TOKEN=$(cat "$BT_WEB_SESSION_DIR/search-token" 2>/dev/null)
  rm -f "$BT_WEB_SESSION_DIR/search-token"
  if core_valid;then
   printf 'TikTok search handoff begin\n' >> "$DATA/tiktok.log"
   ./bricktok-resolver --tiktok-search "$BT_SEARCH_TOKEN" >> "$DATA/tiktok.log" 2>&1 & CORE_PID=$!
   wait "$CORE_PID";BT_SEARCH_RESULT=$?;CORE_PID=
   printf 'TikTok search handoff exit=%s\n' "$BT_SEARCH_RESULT" >> "$DATA/tiktok.log"
  else core_error core_file_invalid;fi
  ;;
  refresh) warm auto ;;
  login) login_cache_fresh ;;
  logout) warm logout ;;
  guest) rm -f "$BT_WEB_SESSION_DIR/active" "$BT_WEB_SESSION_DIR/native-refresh-request";printf '%s' off > "$BT_WEB_SESSION_DIR/state" ;;
  *) exit "$APP_STATUS" ;;
 esac
 # v1.9.8: dang nhap THANH CONG + then=open -> khong quay ve TikTok Lite (video cong khai), vao thang giao dien BrickTok cua tai khoan
 if [ -n "$BT_RETURN_NOW" ] && [ "$ACTION" = login ] && [ "${BT_AUTH_FAILED:-1}" = 0 ] && [ "$BT_THEN_OPEN" = open ]; then
  printf '%s\n' 'launcher v1.9.8 login ok -> mo giao dien BrickTok (tai khoan cua toi)' >> "$DATA/tiktok.log"
  rm -f "$DATA/login-result"
  BT_RETURN_NOW=;BT_THEN_OPEN=
  continue
 fi
 if [ -n "$BT_RETURN_NOW" ]; then
  if [ "${BT_AUTH_FAILED:-1}" = 0 ]; then printf '%s' ok > "$DATA/login-result"; else printf '%s' fail > "$DATA/login-result"; [ "$ACTION" = login ] && login_report; fi
  printf 'launcher return_to=%s result=%s\n' "$RETURN_DIR" "$(cat "$DATA/login-result" 2>/dev/null)" >> "$DATA/tiktok.log"
  cleanup
  # v1.9.3: báo cho TikTok Lite biết đã quay về đúng cách, và bỏ biến môi trường của BrickTok (SDL_VIDEODRIVER=mali, LD_LIBRARY_PATH, GO*, umask 077...)
  # vì TikTok Lite dùng mpv/SDL/pygame riêng - để nguyên thì mpv --vo=sdl và pygame có thể không khởi động được.
  [ -n "$TT_RET_MARK" ] && : > "$TT_RET_MARK" 2>/dev/null
  unset SDL_VIDEODRIVER SDL_NOMOUSE LD_LIBRARY_PATH GOMAXPROCS GOMEMLIMIT GOGC GODEBUG BT_ROM BT_APP_DIR BT_DATA BT_DATA_DIR BT_WEB_SESSION_DIR BT_RES BT_WEB_MANAGED BT_AUTH_FAILED BT_RUNTIME_PREPARED SSL_CERT_FILE NX_CA_BUNDLE CURL_CA_BUNDLE
  umask 022
  cd "$RETURN_DIR" && exec sh ./launch.sh
  exit 0
 fi
done
