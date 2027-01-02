#!/bin/sh
# One All - cập nhật OTA. Dùng: ota.sh local | online | check | rollback
#   local    : có file cập nhật trên thẻ SD thì tự áp dụng (im lặng nếu không có)
#   online   : kiểm tra URL trong ota.conf (im lặng nếu không có bản mới)
#   check    : local rồi online, báo kết quả đầy đủ (nút trong Cài đặt)
#   rollback : trả về bản đã sao lưu trong .ota/backup
#   notify   : (v1.2.9) CHỈ kiểm tra có bản mới không, KHÔNG cài. Ghi .ota/available (One All) và .ota/apps_available (các app
#              có update.conf hoặc nằm trong apps_update.conf) để giao diện hiện chấm đỏ. Đổi icon One All ngoài launcher thành icon_update.png.
# Chữ ký số: nếu có scripts/update_pubkey.hex thì MỌI gói phải có chữ ký Ed25519 hợp lệ (xem OneAll_PC_Tools/oneall_sign.py).
# An toàn: kiểm tra phiên bản MỚI HƠN, ELF AArch64, sha256 (nếu có), chạy thử `oneall --version`,
# sao lưu bản cũ, và launch.sh tự hoàn tác nếu bản mới thoát lỗi ngay lần mở đầu.
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
SD="${ONEALL_SD:-/mnt/SDCARD}"
OTA="$APP_DIR/.ota"; LOG="$APP_DIR/ota.log"; RES="$APP_DIR/ota.result"
MODE="${1:-check}"
mkdir -p "$OTA" 2>/dev/null
[ -f "$LOG" ] && [ "$(wc -c < "$LOG" 2>/dev/null || echo 0)" -gt 100000 ] && : > "$LOG"
log(){ echo "$(date 2>/dev/null) $*" >> "$LOG"; }
say(){ echo "$*" > "$RES"; log "$*"; }
quiet_say(){ log "$*"; }
# Tiến trình cho giao diện: .ota/progress = giai_doan|phan_tram(-1 = chưa biết)|chữ hiển thị
PROG="$OTA/progress"
prog(){ echo "$1|$2|$3" > "$PROG" 2>/dev/null; }

cur_ver(){ v=$(head -n1 "$APP_DIR/VERSION" 2>/dev/null | tr -d ' \r\n'); echo "${v:-0.0.0}"; }
valid_ver(){ case "$1" in ''|*[!0-9.]*|.*|*.|*..*) return 1;; esac; return 0; }
ver_gt(){ a="$1"; b="$2"; i=1
  while [ "$i" -le 4 ]; do
    x=$(echo "$a" | cut -d. -f$i); y=$(echo "$b" | cut -d. -f$i); x=${x:-0}; y=${y:-0}
    [ "$x" -gt "$y" ] && return 0; [ "$x" -lt "$y" ] && return 1; i=$((i+1))
  done; return 1; }

# Khóa chống chạy trùng (boot chạy nền + nút bấm tay). Chế độ notify dùng khóa riêng và nhường khi đang cài/kiểm tra tay.
if [ "$MODE" = notify ]; then
  [ -d "$OTA/lock" ] && exit 0
  LOCK="$OTA/nlock"; PROG=/dev/null
else
  LOCK="$OTA/lock"
fi
if ! mkdir "$LOCK" 2>/dev/null; then
  op=$(cat "$LOCK/pid" 2>/dev/null); if [ -n "$op" ] && kill -0 "$op" 2>/dev/null; then exit 0; fi
  rm -rf "$LOCK"; mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"
if [ "$MODE" = notify ]; then trap 'rm -rf "$LOCK"' EXIT INT TERM; else trap 'rm -rf "$LOCK"; rm -f "$PROG"' EXIT INT TERM; fi

UNZIP=""; for c in unzip "busybox unzip"; do $c >/dev/null 2>&1; [ $? -ne 127 ] && { UNZIP="$c"; break; }; done

hex_at(){ dd if="$1" bs=1 skip="$2" count="$3" 2>/dev/null | od -An -tx1 | tr -d ' \n'; }

# Các mục người dùng tự tạo: KHÔNG bao giờ bị cập nhật ghi đè
is_userdata(){ case "$1" in swap.cfg|joymap.conf|ota.conf|apps_update.conf|wifi.conf|settings.conf|meta.tsv|*.log|ota.result|swap.result|wifi.result|.ota|guard.conf|BaoCaoLoi.txt|.guard|weather.conf|clock.cfg|tts.conf|marquee.conf|lockbg.conf|lock.conf|weather.off|voices) return 0;; esac; return 1; }

copy_items(){ # $1 nguồn, $2 đích ; chép từng mục theo kiểu "chép tạm rồi đổi tên" (an toàn khi binary đang chạy)
  SRCD="$1"; DST="$2"
  for p in "$SRCD"/* "$SRCD"/.[!.]*; do
    [ -e "$p" ] || continue; n=$(basename "$p"); is_userdata "$n" && continue
    rm -rf "$DST/$n.oneall_new"; cp -a "$p" "$DST/$n.oneall_new" || { cleanup_new "$DST"; return 1; }
  done
  for p in "$SRCD"/* "$SRCD"/.[!.]*; do
    [ -e "$p" ] || continue; n=$(basename "$p"); is_userdata "$n" && continue
    if [ -d "$DST/$n.oneall_new" ]; then
      if [ "$n" = icons ] && [ -d "$DST/icons" ]; then # v1.3.0: giữ icon riêng người dùng thả vào icons/ (chỉ file ở gốc icons/)
        rm -rf "$OTA/icons_user"; mkdir -p "$OTA/icons_user"
        for u in "$DST/icons"/*; do [ -f "$u" ] && cp -a "$u" "$OTA/icons_user/"; done
      fi
      if [ "$n" = Relax ] && [ -d "$DST/Relax" ]; then # v1.4.2: giữ data/ của từng app trong Relax/ (TikTok: đã thích, lịch sử, cài đặt)
        rm -rf "$OTA/relax_user"; mkdir -p "$OTA/relax_user"
        for u in "$DST/Relax"/*/data; do [ -d "$u" ] || continue; id=$(basename "$(dirname "$u")"); mkdir -p "$OTA/relax_user/$id"; cp -a "$u" "$OTA/relax_user/$id/"; done
      fi
      if [ "$n" = chimbay ] && [ -d "$DST/chimbay" ]; then # v2.0.7: giữ lựa chọn của người dùng trong chimbay/ (skin = con vật đã chọn; off, nosweep = công tắc tắt chim / tắt quét)
        rm -rf "$OTA/chim_user"; mkdir -p "$OTA/chim_user"
        for u in skin off nosweep; do [ -f "$DST/chimbay/$u" ] && cp -a "$DST/chimbay/$u" "$OTA/chim_user/"; done
      fi
      if [ "$n" = cast ]; then for k in pin tv.sel sound; do [ -f "$DST/cast/$k" ] && cp -a "$DST/cast/$k" "$DST/cast.oneall_new/$k"; done; fi
      [ "$n" = dongho ] && [ -f "$DST/dongho/off" ] && cp -a "$DST/dongho/off" "$DST/$n.oneall_new/off"
      rm -rf "${DST:?}/$n"
    fi
    mv -f "$DST/$n.oneall_new" "$DST/$n" || return 1
    if [ "$n" = chimbay ] && [ -d "$OTA/chim_user" ]; then # trả lựa chọn của người dùng về (ưu tiên hơn file cùng tên trong gói)
      for u in skin off nosweep; do [ -f "$OTA/chim_user/$u" ] && cp -a "$OTA/chim_user/$u" "$DST/chimbay/$u"; done
      rm -rf "$OTA/chim_user"
    fi
    if [ "$n" = Relax ] && [ -d "$OTA/relax_user" ]; then # trả data/ người dùng về; file cùng tên được ưu tiên bản của người dùng
      for u in "$OTA/relax_user"/*; do [ -d "$u/data" ] || continue; id=$(basename "$u"); [ -d "$DST/Relax/$id" ] || continue; mkdir -p "$DST/Relax/$id/data"; cp -a "$u/data/." "$DST/Relax/$id/data/"; done
      rm -rf "$OTA/relax_user"
    fi
    if [ "$n" = icons ] && [ -d "$OTA/icons_user" ]; then # trả file người dùng lại; không ghi đè file cùng tên trong bản mới
      for u in "$OTA/icons_user"/*; do [ -f "$u" ] || continue; b=$(basename "$u"); [ -e "$DST/icons/$b" ] || cp -a "$u" "$DST/icons/$b"; done
      rm -rf "$OTA/icons_user"
    fi
  done
  return 0; }
cleanup_new(){ for p in "$1"/*.oneall_new; do [ -e "$p" ] && rm -rf "$p"; done; }

do_rollback(){
  BK="$OTA/backup"; [ -d "$BK/files" ] || { say "Không có bản sao lưu để hoàn tác"; return 1; }
  copy_items "$BK/files" "$APP_DIR" || { say "Hoàn tác thất bại, xem ota.log"; return 1; }
  chmod +x "$APP_DIR/oneall" "$APP_DIR/launch.sh" "$APP_DIR"/scripts/*.sh 2>/dev/null
  rm -f "$OTA/pending"; say "Đã hoàn tác về bản $(cur_ver)"; return 0; }

apply_pkg(){ # $1 = file zip, $2 = file chữ ký (tùy chọn) ; trả 0 nếu cập nhật xong, 2 = không mới hơn, 1 = lỗi
  Z="$1"; SIGF="$2"; ST="$OTA/stage"; rm -rf "$ST"; mkdir -p "$ST"
  prog verify -1 "Đang kiểm tra gói cập nhật..."
  [ -n "$UNZIP" ] || { say "Máy thiếu lệnh unzip, không giải nén được gói"; return 1; }
  if [ -f "$Z.sha256" ]; then
    want=$(awk '{print tolower($1)}' "$Z.sha256" | head -n1); got=$(sha256sum "$Z" 2>/dev/null | awk '{print tolower($1)}')
    [ -n "$got" ] && [ "$want" = "$got" ] || { say "Sai checksum sha256, bỏ qua gói cập nhật"; return 1; }
  fi
  prog unzip -1 "Đang giải nén gói..."
  $UNZIP -q -o "$Z" -d "$ST" >>"$LOG" 2>&1 || { say "Không giải nén được gói cập nhật"; rm -rf "$ST"; return 1; }
  SRC=""; for d in "$ST" "$ST"/*; do [ -d "$d" ] && [ -f "$d/oneall" ] && [ -f "$d/launch.sh" ] && [ -f "$d/VERSION" ] && { SRC="$d"; break; }; done
  [ -n "$SRC" ] || { say "Gói không đúng cấu trúc (thiếu oneall/launch.sh/VERSION)"; rm -rf "$ST"; return 1; }
  NEW=$(head -n1 "$SRC/VERSION" | tr -d ' \r\n'); OLD=$(cur_ver)
  valid_ver "$NEW" || { say "VERSION trong gói không hợp lệ"; rm -rf "$ST"; return 1; }
  PUB="$APP_DIR/scripts/update_pubkey.hex"
  if [ -f "$PUB" ]; then
    prog sign -1 "Đang xác minh chữ ký số..."
    [ -n "$SIGF" ] && [ -f "$SIGF" ] || { say "Gói không có chữ ký (.sig) nên bị từ chối"; rm -rf "$ST"; return 1; }
    ZSHA=$(sha256sum "$Z" 2>/dev/null | awk '{print tolower($1)}'); [ ${#ZSHA} -eq 64 ] || { say "Máy thiếu sha256sum, không xác minh được chữ ký"; rm -rf "$ST"; return 1; }
    printf 'oneall-update\nversion=%s\nsha256=%s\n' "$NEW" "$ZSHA" > "$OTA/statement.txt"
    "$APP_DIR/oneall" --verify "$PUB" "$SIGF" "$OTA/statement.txt" >>"$LOG" 2>&1 || { say "Chữ ký số không hợp lệ, từ chối gói $NEW"; rm -rf "$ST"; return 1; }
    log "Chữ ký hợp lệ cho $NEW"
  fi
  [ "$NEW" = "$(cat "$OTA/bad_version" 2>/dev/null)" ] && { quiet_say "Bỏ qua $NEW: từng lỗi và đã hoàn tác"; rm -rf "$ST"; return 2; }
  ver_gt "$NEW" "$OLD" || { quiet_say "Gói $NEW không mới hơn $OLD"; rm -rf "$ST"; return 2; }
  [ "$(hex_at "$SRC/oneall" 0 4)" = "7f454c46" ] && [ "$(hex_at "$SRC/oneall" 18 1)" = "b7" ] || { say "oneall trong gói không phải ELF AArch64"; rm -rf "$ST"; return 1; }
  chmod +x "$SRC/oneall"; prog test -1 "Đang chạy thử bản $NEW..."
  LD_LIBRARY_PATH="/usr/trimui/lib:/usr/lib:/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" "$SRC/oneall" --version 2>>"$LOG" | grep -q "One All" || { say "Bản $NEW chạy thử lỗi, giữ nguyên bản $OLD"; rm -rf "$ST"; return 1; }
  prog backup -1 "Đang sao lưu bản hiện tại..."
  BK="$OTA/backup"; rm -rf "$BK"; mkdir -p "$BK/files"
  for n in oneall launch.sh VERSION config.json icon.png icon_update.png README.md RAM_ZRAM.md Makefile install.sh uninstall.sh joymap.conf.example ota.conf.example wifi.conf.example scripts assets src dongho; do
    [ -e "$APP_DIR/$n" ] && cp -a "$APP_DIR/$n" "$BK/files/$n"; done
  echo "$OLD" > "$BK/from_version"
  echo "$NEW" > "$OTA/pending"
  OLDPUB=""; [ -f "$PUB" ] && OLDPUB=$(cat "$PUB")
  DEFU="$APP_DIR/scripts/ota_default.url"; OLDURL=""; [ -f "$DEFU" ] && OLDURL=$(cat "$DEFU")
  prog install -1 "Đang cài bản $NEW..."
  if ! copy_items "$SRC" "$APP_DIR"; then
    say "Cài bản $NEW thất bại, đang hoàn tác"; do_rollback; rm -rf "$ST"; return 1; fi
  [ -n "$OLDPUB" ] && [ ! -f "$PUB" ] && echo "$OLDPUB" > "$PUB"
  [ -n "$OLDURL" ] && [ ! -f "$DEFU" ] && echo "$OLDURL" > "$DEFU"
  chmod +x "$APP_DIR/oneall" "$APP_DIR/launch.sh" "$APP_DIR"/scripts/*.sh 2>/dev/null
  rm -rf "$ST"; sync; rm -f "$OTA/available"; badge off
  say "Đã cập nhật $OLD → $NEW. Thoát và mở lại One All để dùng bản mới."
  return 0; }

do_local(){ # $1 = verbose(1/0)
  F=""
  for f in "$APP_DIR/oneall_update.zip" "$SD/oneall_update.zip" "$SD/Update/oneall_update.zip" "$SD"/OneAll*.zip "$SD"/oneall*.zip; do
    [ -f "$f" ] && { F="$f"; break; }; done
  prog local -1 "Đang tìm file cập nhật trên thẻ SD..."
  [ -n "$F" ] || return 3
  log "Tìm thấy gói: $F"
  apply_pkg "$F" "$F.sig"; rc=$?
  case $rc in
    0) mv -f "$F" "$F.applied" 2>/dev/null; [ -f "$F.sig" ] && mv -f "$F.sig" "$F.sig.applied" 2>/dev/null; [ -f "$F.sha256" ] && mv -f "$F.sha256" "$F.sha256.applied" 2>/dev/null;;
    2) mv -f "$F" "$F.skipped" 2>/dev/null; [ "$1" = 1 ] && say "File cập nhật không mới hơn bản hiện tại (v$(cur_ver))";;
    *) mv -f "$F" "$F.failed" 2>/dev/null;;
  esac
  return $rc; }

conf_get(){ [ -f "$APP_DIR/ota.conf" ] && sed -n "s/^$1=//p" "$APP_DIR/ota.conf" | head -n1 | tr -d '\r"'"'"; }

# Link cap nhat: OTA_URL trong ota.conf; khong co thi dung link mac dinh do GitHub Actions ghi vao scripts/ota_default.url
ota_url(){
  u=$(conf_get OTA_URL)
  [ -n "$u" ] || u=$(head -n1 "$APP_DIR/scripts/ota_default.url" 2>/dev/null | tr -d ' \r\n')
  echo "$u"; }

# ---- Tải file qua HTTPS (v1.2.2: ghi rõ nguyên nhân lỗi, tự thử lại các cách khắc phục) ----
PUBF="$APP_DIR/scripts/update_pubkey.hex"
TOOL=""; if command -v curl >/dev/null 2>&1; then TOOL=curl; elif command -v wget >/dev/null 2>&1; then TOOL=wget; fi
FETCH_RC=0; FETCH_WHY=""; FERR="$OTA/fetch.err"; [ "$MODE" = notify ] && FERR="$OTA/notify.err"
FETCH_TOTAL=0; FETCH_LABEL="Đang tải:"; USE_CA=0
CABUNDLE="$APP_DIR/assets/cacert.pem"
dl_prog(){ b=$(wc -c < "$1" 2>/dev/null); b=${b:-0}; b=$((b+0))
  if [ "${FETCH_TOTAL:-0}" -gt 0 ]; then p=$((b*100/FETCH_TOTAL)); [ "$p" -gt 100 ] && p=100
    prog download "$p" "$FETCH_LABEL $((b/1024)) / $((FETCH_TOTAL/1024)) KB"
  else prog download -1 "$FETCH_LABEL $((b/1024)) KB"; fi; }
fetch_once(){ # $1 url $2 out $3 secure|insecure $4 keep|clean (clean = bỏ LD_LIBRARY_PATH của One All)
  rm -f "$2"; : > "$FERR"
  (
    [ "$4" = clean ] && unset LD_LIBRARY_PATH
    CA_C=""; [ "$USE_CA" = 1 ] && [ -s "$CABUNDLE" ] && CA_C="--cacert $CABUNDLE"
    if [ "$TOOL" = curl ]; then
      if [ "$3" = insecure ]; then curl -fsSL -k --connect-timeout 15 --max-time 1800 --max-filesize 300000000 -o "$2" "$1"
      else curl -fsSL $CA_C --connect-timeout 15 --max-time 1800 --max-filesize 300000000 -o "$2" "$1"; fi
    else
      if [ "$3" = insecure ]; then wget -q --no-check-certificate -T 30 -O "$2" "$1"
      else wget -q -T 30 -O "$2" "$1"; fi
    fi
  ) 2>"$FERR" &
  fp=$!
  while kill -0 "$fp" 2>/dev/null; do dl_prog "$2"; sleep 1; done
  wait "$fp"; FETCH_RC=$?
  [ "$FETCH_RC" -eq 0 ] && dl_prog "$2"
  [ "$FETCH_RC" -eq 0 ] && [ -s "$2" ]; }   # chi tiết lỗi curl chỉ ghi khi cả fetch() thất bại (xem fetch)
err_has(){ grep -qi "$1" "$FERR" 2>/dev/null; }
tls_err(){ case "$FETCH_RC" in 35|51|53|54|58|59|60|77|83|90|91) return 0;; esac
  err_has 'certif\|ssl\|tls\|verif\|handshake\|trust\|expired\|not yet valid'; }
fetch_why(){
  y=$(date +%Y 2>/dev/null); clk=""; case "$y" in 19*|200*|201*|2020|2021|2022|2023|2024) clk=" Đồng hồ máy sai (năm $y): chỉnh giờ rồi thử lại.";; esac
  if [ -z "$TOOL" ]; then FETCH_WHY="máy không có curl/wget."
  elif err_has "ssl_client\|not an http\|https.*not supported"; then FETCH_WHY="wget của máy không hỗ trợ HTTPS."
  else case "$FETCH_RC" in
    6)  FETCH_WHY="không phân giải được tên miền (chưa có mạng/Wi-Fi?).";;
    7)  FETCH_WHY="không kết nối được máy chủ (chưa có mạng?).";;
    28) FETCH_WHY="hết thời gian chờ (mạng chậm/chưa kết nối).";;
    22) FETCH_WHY="máy chủ báo lỗi (HTTP 4xx/5xx), kiểm tra lại OTA_URL.";;
    *)  if tls_err; then FETCH_WHY="lỗi chứng chỉ HTTPS."; else FETCH_WHY="lỗi tải (mã $FETCH_RC)."; fi;;
  esac; fi
  FETCH_WHY="$FETCH_WHY$clk Chi tiết trong ota.log"; }
fetch(){ # $1 url $2 out ; thất bại thì đặt FETCH_WHY
  [ -n "$TOOL" ] || { fetch_why; log "không có curl/wget"; return 127; }
  if fetch_once "$1" "$2" secure keep; then return 0; fi
  tls_err && log "chứng chỉ hệ thống không khớp (rc=$FETCH_RC), thử assets/cacert.pem"   # thông tin, không phải lỗi
  # Cách 1: thư viện One All (LD_LIBRARY_PATH) làm curl/wget của firmware nạp nhầm lib
  if [ "$FETCH_RC" -eq 127 ] || [ "$FETCH_RC" -eq 126 ] || err_has 'error while loading\|symbol\|GLIBC\|\.so'; then
    if fetch_once "$1" "$2" secure clean; then log "OK khi bỏ LD_LIBRARY_PATH"; return 0; fi
    log "tải lỗi ($TOOL, secure, clean) rc=$FETCH_RC: $(tail -n1 "$FERR" 2>/dev/null)"
  fi
  # Cách 1b: firmware thiếu gói chứng chỉ gốc -> dùng assets/cacert.pem đi kèm (vẫn kiểm tra chứng chỉ đầy đủ)
  if tls_err && [ "$TOOL" = curl ] && [ -s "$CABUNDLE" ]; then
    USE_CA=1
    if fetch_once "$1" "$2" secure keep; then log "OK với assets/cacert.pem đi kèm"; return 0; fi
  fi
  # Cách 2: thiếu CA / đồng hồ sai -> bỏ kiểm tra chứng chỉ, CHỈ khi đã có khóa ký (gói vẫn bắt buộc chữ ký Ed25519 + sha256)
  if tls_err && { [ -f "$PUBF" ] || [ "$(conf_get OTA_INSECURE)" = 1 ]; }; then
    if fetch_once "$1" "$2" insecure keep; then log "Tải không kiểm tra chứng chỉ TLS (máy thiếu CA)"; return 0; fi
  fi
  cat "$FERR" >> "$LOG" 2>/dev/null   # chi tiết cuối cùng (chỉ khi thất bại hẳn)
  fetch_why; return 1; }

do_online(){ # $1 = verbose
  URL=$(ota_url); [ -n "$URL" ] || return 3
  case "$URL" in *"<"*|*">"*) say "OTA_URL trong ota.conf còn là mẫu <user>/<repo>, hãy điền link thật"; return 1;; esac
  case "$URL" in https://*) ;; *) say "OTA_URL phải bắt đầu bằng https://"; return 1;; esac
  M="$OTA/latest.txt"; rm -f "$M"
  FETCH_TOTAL=0; FETCH_LABEL="Đang tải thông tin cập nhật:"; prog manifest -1 "Đang tải thông tin cập nhật..."
  fetch "$URL" "$M"; rc=$?
  if [ $rc -ne 0 ] || [ ! -s "$M" ]; then [ "$1" = 1 ] && say "Không tải được thông tin cập nhật: $FETCH_WHY"; log "fetch manifest rc=$rc ($FETCH_WHY)"; return 1; fi
  log "manifest: $(tr '\n' ' ' < "$M" | cut -c1-200)"
  NEW=$(sed -n 's/^version=//p' "$M" | head -n1 | tr -d ' \r'); ZURL=$(sed -n 's/^url=//p' "$M" | head -n1 | tr -d ' \r'); SHA=$(sed -n 's/^sha256=//p' "$M" | head -n1 | tr -d ' \r' | tr 'A-F' 'a-f'); SIGHEX=$(sed -n 's/^sig=//p' "$M" | head -n1 | tr -d ' \r'); SIZE=$(sed -n 's/^size=//p' "$M" | head -n1 | tr -d ' \r')
  [ -n "$NEW" ] || { [ "$1" = 1 ] && say "Thông tin cập nhật THIẾU dòng version= (kiểm tra file latest.txt trên máy chủ)"; return 1; }
  valid_ver "$NEW" || { [ "$1" = 1 ] && say "Thông tin cập nhật không hợp lệ"; return 1; }
  ver_gt "$NEW" "$(cur_ver)" || { rm -f "$OTA/available"; badge off; [ "$1" = 1 ] && say "Đang dùng bản mới nhất (v$(cur_ver))"; return 2; }
  [ "$NEW" = "$(cat "$OTA/bad_version" 2>/dev/null)" ] && return 2
  MISS=""; [ -n "$ZURL" ] || MISS="$MISS url="; [ -f "$PUBF" ] && [ -z "$SIGHEX" ] && MISS="$MISS sig="
  [ -z "$MISS" ] || { say "Có bản $NEW nhưng dữ liệu cập nhật còn THIẾU/sai:$MISS — chưa cập nhật được"; return 1; }
  case "$ZURL" in https://*) ;; *) say "Link tải phải là https://"; return 1;; esac
  case "$SIZE" in ''|*[!0-9]*) SIZE=0;; esac
  if [ "$SIZE" -eq 0 ] && [ "$TOOL" = curl ]; then
    SIZE=$(curl -sIL --connect-timeout 10 --max-time 20 "$ZURL" 2>/dev/null | awk 'tolower($1)=="content-length:"{v=$2} END{gsub(/\r/,"",v);print v+0}')
    case "$SIZE" in ''|*[!0-9]*) SIZE=0;; esac
  fi
  FETCH_TOTAL=$SIZE; FETCH_LABEL="Đang tải bản $NEW:"; prog download 0 "Đang tải bản $NEW..."
  Z="$OTA/download.zip"; rm -f "$Z"; fetch "$ZURL" "$Z" || { say "Tải bản $NEW thất bại: $FETCH_WHY"; return 1; }
  prog verify -1 "Đang kiểm tra checksum sha256..."
  if [ -n "$SHA" ]; then got=$(sha256sum "$Z" 2>/dev/null | awk '{print tolower($1)}')
    [ "$got" = "$SHA" ] || { say "Sai sha256, đã hủy bản $NEW"; rm -f "$Z"; return 1; }; fi
  if [ -n "$SIGHEX" ]; then echo "$SIGHEX" > "$OTA/download.sig"; else rm -f "$OTA/download.sig"; fi
  apply_pkg "$Z" "$OTA/download.sig"; rc=$?; rm -f "$Z" "$OTA/download.sig"; return $rc; }


# ---- v1.2.9: chỉ THÔNG BÁO có bản mới (không tải/không cài) ----
# Chấm đỏ ngoài launcher gốc: đổi icon/iconsel trong config.json sang icon_update.png (icon có chấm đỏ) và ngược lại.
badge(){ # $1 = on | off
  CJ="$APP_DIR/config.json"; [ -f "$CJ" ] && [ -f "$APP_DIR/icon_update.png" ] || return 0
  if [ "$1" = on ]; then I=icon_update.png; else I=icon.png; fi
  grep -q "\"icon\": *\"$I\"" "$CJ" && grep -q "\"iconsel\": *\"$I\"" "$CJ" && return 0
  sed -e "s|\"icon\": *\"[^\"]*\"|\"icon\": \"$I\"|" -e "s|\"iconsel\": *\"[^\"]*\"|\"iconsel\": \"$I\"|" "$CJ" > "$CJ.tmp" 2>/dev/null \
    && grep -q '"launch"' "$CJ.tmp" && mv -f "$CJ.tmp" "$CJ" || rm -f "$CJ.tmp"; }

# Phiên bản đang cài của một app: VERSION trong thư mục app, rồi "version" trong config.json, rồi APP_VERSION= trong update.conf
app_local_ver(){ # $1 = thư mục app
  v=$(head -n1 "$1/VERSION" 2>/dev/null | tr -d ' \r\n')
  if ! valid_ver "$v" || [ -z "$v" ]; then v=$(sed -n 's/.*"version"[[:space:]]*:[[:space:]]*"\([0-9.]*\)".*/\1/p' "$1/config.json" 2>/dev/null | head -n1); fi
  if ! valid_ver "$v" || [ -z "$v" ]; then v=$(sed -n 's/^APP_VERSION=//p' "$1/update.conf" 2>/dev/null | head -n1 | tr -d ' \r"'"'"); fi
  valid_ver "$v" && [ -n "$v" ] && echo "$v"; }

# Danh sách app cần theo dõi: "tên_thư_mục|URL" (từ <app>/update.conf: UPDATE_URL=..., và từ apps_update.conf: Tên=URL)
app_watch_list(){
  AR="${ONEALL_APPS_ROOT:-$SD/Apps}"; SELF=$(basename "$APP_DIR")
  for d in "$AR"/*/; do
    [ -d "$d" ] || continue; n=$(basename "$d"); [ "$n" = "$SELF" ] && continue
    case "$n" in .*) continue;; esac
    [ -f "$d/update.conf" ] || continue
    u=$(sed -n 's/^UPDATE_URL=//p' "$d/update.conf" | head -n1 | tr -d '\r"'"'"); [ -n "$u" ] && echo "$n|$u"
  done
  if [ -f "$APP_DIR/apps_update.conf" ]; then
    while IFS= read -r ln; do
      ln=$(echo "$ln" | tr -d '\r'); case "$ln" in ''|'#'*) continue;; esac
      n=${ln%%=*}; u=${ln#*=}; n=$(echo "$n" | tr -d ' '); u=$(echo "$u" | tr -d ' "'"'"); [ -n "$n" ] && [ -n "$u" ] && [ "$n" != "$ln" ] && echo "$n|$u"
    done < "$APP_DIR/apps_update.conf"
  fi; }

do_apps_notify(){ # trả 0 nếu có việc để kiểm tra (đã ghi apps_available), 3 nếu không có app nào khai báo
  AR="${ONEALL_APPS_ROOT:-$SD/Apps}"; LIST=$(app_watch_list | awk -F'|' '!seen[$1]++')
  [ -n "$LIST" ] || { rm -f "$OTA/apps_available"; return 3; }
  OUT="$OTA/apps_available.new"; : > "$OUT"; rm -f "$OTA/apps_checked.new"
  echo "$LIST" | while IFS='|' read -r n u; do
    [ -n "$n" ] || continue; d="$AR/$n"; [ -d "$d" ] || continue
    lv=$(app_local_ver "$d"); [ -n "$lv" ] || { log "app $n: không đọc được phiên bản đang cài (cần VERSION hoặc APP_VERSION=), bỏ qua"; continue; }
    case "$u" in https://*) ;; *) log "app $n: UPDATE_URL phải là https://"; continue;; esac
    MF="$OTA/napp.txt"; rm -f "$MF"; FETCH_TOTAL=0
    if fetch "$u" "$MF" && [ -s "$MF" ]; then
      rv=$(sed -n 's/^version=//p' "$MF" | head -n1 | tr -d ' \r'); valid_ver "$rv" && [ -n "$rv" ] || { log "app $n: manifest không có version hợp lệ"; continue; }
      echo "$n|$lv|$rv|1" >> "$OTA/apps_checked.new"
      ver_gt "$rv" "$lv" && echo "$n|$lv|$rv" >> "$OUT"
    else log "app $n: không tải được manifest ($FETCH_WHY)"
      [ -s "$OTA/apps_available" ] && awk -F'|' -v n="$n" '$1==n' "$OTA/apps_available" >> "$OUT"   # mất mạng: giữ thông báo cũ của app này
    fi
  done
  # Kết quả từ vòng lặp con (pipe): ghép lại. Nếu KHÔNG app nào kiểm tra được (mất mạng) thì giữ kết quả cũ, chỉ lọc bớt app đã lên bản.
  if [ -f "$OTA/apps_checked.new" ]; then mv -f "$OUT" "$OTA/apps_available"; else
    rm -f "$OUT"; app_revalidate; fi
  rm -f "$OTA/apps_checked.new" "$OTA/napp.txt"; return 0; }

# Không cần mạng: bỏ khỏi apps_available những app mà bản đang cài đã bằng/mới hơn bản đã biết (vd. vừa cập nhật tay).
app_revalidate(){
  AF="$OTA/apps_available"; [ -s "$AF" ] || return 0; AR="${ONEALL_APPS_ROOT:-$SD/Apps}"; T="$AF.tmp"; : > "$T"
  while IFS='|' read -r n lv rv; do
    [ -n "$n" ] || continue; cl=$(app_local_ver "$AR/$n"); [ -n "$cl" ] || continue
    ver_gt "$rv" "$cl" && echo "$n|$cl|$rv" >> "$T"
  done < "$AF"; mv -f "$T" "$AF"; }

do_notify(){ # 0 = đã kiểm tra, 3 = chưa cấu hình nguồn nào, 1 = lỗi mạng/dữ liệu
  rc_self=3; rc_apps=3
  app_revalidate
  URL=$(ota_url)
  if [ -n "$URL" ]; then
    case "$URL" in *"<"*|*">"*) log "notify: OTA_URL còn là mẫu"; URL="";; https://*) ;; *) log "notify: OTA_URL phải bắt đầu bằng https://"; URL="";; esac
  fi
  if [ -n "$URL" ]; then
    M="$OTA/notify.txt"; rm -f "$M"; FETCH_TOTAL=0
    if fetch "$URL" "$M" && [ -s "$M" ]; then
      NEW=$(sed -n 's/^version=//p' "$M" | head -n1 | tr -d ' \r')
      if [ -n "$NEW" ] && valid_ver "$NEW"; then
        rc_self=0
        if ver_gt "$NEW" "$(cur_ver)" && [ "$NEW" != "$(cat "$OTA/bad_version" 2>/dev/null)" ]; then
          echo "$NEW|$(date +%s 2>/dev/null)" > "$OTA/available"; badge on; log "notify: có bản mới $NEW (đang dùng $(cur_ver))"
        else rm -f "$OTA/available"; badge off; log "notify: One All đã là bản mới nhất"; fi
      else rc_self=1; log "notify: manifest thiếu/sai version"; fi
    else rc_self=1; log "notify: không tải được manifest ($FETCH_WHY)"; fi
    rm -f "$M"
  else
    # không có nguồn trực tuyến: thông báo cũ (nếu có) không còn đúng nếu đã cài bản mới hơn
    av=$(cut -d'|' -f1 "$OTA/available" 2>/dev/null); [ -n "$av" ] && ! ver_gt "$av" "$(cur_ver)" && { rm -f "$OTA/available"; badge off; }
  fi
  do_apps_notify; rc_apps=$?
  [ "$rc_self" = 1 ] && return 1
  [ "$rc_self" = 3 ] && [ "$rc_apps" = 3 ] && return 3
  return 0; }

case "$MODE" in
  notify) do_notify; exit $?;;
  rollback) do_rollback;;
  local)  do_local 0; exit 0;;
  online) do_online 0; exit 0;;
  check)
    do_local 1; rc=$?
    if [ $rc -eq 3 ]; then
      do_online 1; rc=$?
      if [ $rc -eq 3 ]; then say "Không có file cập nhật. Chép oneall_update.zip vào thẻ SD, hoặc đặt OTA_URL (không phải <user>/<repo>) trong ota.conf"; fi
    fi
    # mã thoát cho giao diện: 0 = đã cập nhật, 2 = đã là bản mới nhất, 3 = không có nguồn cập nhật, khác = lỗi
    RC_OUT=$rc;;
  *) echo "dùng: ota.sh local|online|check|notify|rollback"; exit 1;;
esac
exit ${RC_OUT:-0}
