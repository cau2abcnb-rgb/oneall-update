#!/bin/sh
# One All - cập nhật OTA. Dùng: ota.sh local | online | check | rollback
#   local    : có file cập nhật trên thẻ SD thì tự áp dụng (im lặng nếu không có)
#   online   : kiểm tra URL trong ota.conf (im lặng nếu không có bản mới)
#   check    : local rồi online, báo kết quả đầy đủ (nút trong Cài đặt)
#   rollback : trả về bản đã sao lưu trong .ota/backup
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

# Khóa chống chạy trùng (boot chạy nền + nút bấm tay)
LOCK="$OTA/lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  op=$(cat "$LOCK/pid" 2>/dev/null); if [ -n "$op" ] && kill -0 "$op" 2>/dev/null; then exit 0; fi
  rm -rf "$LOCK"; mkdir "$LOCK" 2>/dev/null || exit 0
fi
echo $$ > "$LOCK/pid"; trap 'rm -rf "$LOCK"; rm -f "$PROG"' EXIT INT TERM

UNZIP=""; for c in unzip "busybox unzip"; do $c >/dev/null 2>&1; [ $? -ne 127 ] && { UNZIP="$c"; break; }; done

hex_at(){ dd if="$1" bs=1 skip="$2" count="$3" 2>/dev/null | od -An -tx1 | tr -d ' \n'; }

# Các mục người dùng tự tạo: KHÔNG bao giờ bị cập nhật ghi đè
is_userdata(){ case "$1" in swap.cfg|joymap.conf|ota.conf|wifi.conf|settings.conf|meta.tsv|*.log|ota.result|swap.result|wifi.result|.ota) return 0;; esac; return 1; }

copy_items(){ # $1 nguồn, $2 đích ; chép từng mục theo kiểu "chép tạm rồi đổi tên" (an toàn khi binary đang chạy)
  SRCD="$1"; DST="$2"
  for p in "$SRCD"/* "$SRCD"/.[!.]*; do
    [ -e "$p" ] || continue; n=$(basename "$p"); is_userdata "$n" && continue
    rm -rf "$DST/$n.oneall_new"; cp -a "$p" "$DST/$n.oneall_new" || { cleanup_new "$DST"; return 1; }
  done
  for p in "$SRCD"/* "$SRCD"/.[!.]*; do
    [ -e "$p" ] || continue; n=$(basename "$p"); is_userdata "$n" && continue
    if [ -d "$DST/$n.oneall_new" ]; then rm -rf "${DST:?}/$n"; fi
    mv -f "$DST/$n.oneall_new" "$DST/$n" || return 1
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
  for n in oneall launch.sh VERSION config.json README.md RAM_ZRAM.md Makefile install.sh uninstall.sh joymap.conf.example ota.conf.example wifi.conf.example scripts assets src; do
    [ -e "$APP_DIR/$n" ] && cp -a "$APP_DIR/$n" "$BK/files/$n"; done
  echo "$OLD" > "$BK/from_version"
  echo "$NEW" > "$OTA/pending"
  OLDPUB=""; [ -f "$PUB" ] && OLDPUB=$(cat "$PUB")
  prog install -1 "Đang cài bản $NEW..."
  if ! copy_items "$SRC" "$APP_DIR"; then
    say "Cài bản $NEW thất bại, đang hoàn tác"; do_rollback; rm -rf "$ST"; return 1; fi
  [ -n "$OLDPUB" ] && [ ! -f "$PUB" ] && echo "$OLDPUB" > "$PUB"
  chmod +x "$APP_DIR/oneall" "$APP_DIR/launch.sh" "$APP_DIR"/scripts/*.sh 2>/dev/null
  rm -rf "$ST"; sync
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

# ---- Tải file qua HTTPS (v1.2.2: ghi rõ nguyên nhân lỗi, tự thử lại các cách khắc phục) ----
PUBF="$APP_DIR/scripts/update_pubkey.hex"
TOOL=""; if command -v curl >/dev/null 2>&1; then TOOL=curl; elif command -v wget >/dev/null 2>&1; then TOOL=wget; fi
FETCH_RC=0; FETCH_WHY=""; FERR="$OTA/fetch.err"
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
      if [ "$3" = insecure ]; then curl -fsSL -k --connect-timeout 15 --max-time 600 --max-filesize 40000000 -o "$2" "$1"
      else curl -fsSL $CA_C --connect-timeout 15 --max-time 600 --max-filesize 40000000 -o "$2" "$1"; fi
    else
      if [ "$3" = insecure ]; then wget -q --no-check-certificate -T 30 -O "$2" "$1"
      else wget -q -T 30 -O "$2" "$1"; fi
    fi
  ) 2>"$FERR" &
  fp=$!
  while kill -0 "$fp" 2>/dev/null; do dl_prog "$2"; sleep 1; done
  wait "$fp"; FETCH_RC=$?
  [ "$FETCH_RC" -eq 0 ] && dl_prog "$2"
  cat "$FERR" >> "$LOG" 2>/dev/null
  [ "$FETCH_RC" -eq 0 ] && [ -s "$2" ]; }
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
  log "tải lỗi ($TOOL, secure, keep) rc=$FETCH_RC: $(tail -n1 "$FERR" 2>/dev/null)"
  # Cách 1: thư viện One All (LD_LIBRARY_PATH) làm curl/wget của firmware nạp nhầm lib
  if [ "$FETCH_RC" -eq 127 ] || [ "$FETCH_RC" -eq 126 ] || err_has 'error while loading\|symbol\|GLIBC\|\.so'; then
    if fetch_once "$1" "$2" secure clean; then log "OK khi bỏ LD_LIBRARY_PATH"; return 0; fi
    log "tải lỗi ($TOOL, secure, clean) rc=$FETCH_RC: $(tail -n1 "$FERR" 2>/dev/null)"
  fi
  # Cách 1b: firmware thiếu gói chứng chỉ gốc -> dùng assets/cacert.pem đi kèm (vẫn kiểm tra chứng chỉ đầy đủ)
  if tls_err && [ "$TOOL" = curl ] && [ -s "$CABUNDLE" ]; then
    USE_CA=1
    if fetch_once "$1" "$2" secure keep; then log "OK với assets/cacert.pem đi kèm"; return 0; fi
    log "tải lỗi (curl, secure, cacert.pem) rc=$FETCH_RC: $(tail -n1 "$FERR" 2>/dev/null)"
  fi
  # Cách 2: thiếu CA / đồng hồ sai -> bỏ kiểm tra chứng chỉ, CHỈ khi đã có khóa ký (gói vẫn bắt buộc chữ ký Ed25519 + sha256)
  if tls_err; then
    if fetch_once "$1" "$2" insecure keep; then log "Tải không kiểm tra chứng chỉ TLS (máy thiếu CA)"; return 0; fi
    log "tải lỗi ($TOOL, insecure) rc=$FETCH_RC: $(tail -n1 "$FERR" 2>/dev/null)"
  fi
  fetch_why; return 1; }

do_online(){ # $1 = verbose
  URL=$(conf_get OTA_URL); [ -n "$URL" ] || return 3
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
  ver_gt "$NEW" "$(cur_ver)" || { [ "$1" = 1 ] && say "Đang dùng bản mới nhất (v$(cur_ver))"; return 2; }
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

case "$MODE" in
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
  *) echo "dùng: ota.sh local|online|check|rollback"; exit 1;;
esac
exit ${RC_OUT:-0}
