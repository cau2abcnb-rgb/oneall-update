#!/bin/sh
# One All - nhận diện firmware và tự sửa cho khớp (v1.6.10). Thuần shell, KHÔNG cần binary oneall chạy được.
# Dùng: fw.sh detect | env | check | fix [auto] | auto | report | ladder <N> | confirm | giveup
#   auto     : tự nhận diện mỗi lần mở; chỉ Fix khi firmware/thẻ/PLATFORM đổi hoặc chưa có hồ sơ (launch.sh gọi)
#   detect   : in tên firmware, phiên bản, kiểu app (config.json hay .pak), bằng chứng đã thấy
#   env      : như detect nhưng dạng KEY=VALUE (cho script khác / kiểm thử)
#   check    : kiểm tra One All có khớp firmware này không (chỉ đọc)
#   fix      : sửa cho khớp (quyền chạy, CRLF, config.json / .pak, đường dẫn thư viện, thư mục Apps); ghi .fw/env.sh
#   report   : ghi báo cáo đầy đủ ra $SD/oneall_fw_report.txt (gửi file này nếu firmware không được nhận diện)
#   ladder   : launch.sh gọi khi One All thoát sớm: N=1 chạy fix, N=2 thử vẽ bằng phần mềm (SDL_RENDER_DRIVER=software)
# Biến thử nghiệm: ONEALL_SD (gốc thẻ SD), ONEALL_USR (mặc định /usr/trimui), ONEALL_HOME (thư mục One All)
# Quy tắc: không xóa gì của firmware; chỉ chạm thư mục One All và (với NextUI/MinUI) tạo Tools/<máy>/OneAll.pak.
APP_DIR="${ONEALL_HOME:-$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)}"
USR="${ONEALL_USR:-/usr/trimui}"
FWDIR="$APP_DIR/.fw"

guess_sd(){
  if [ -n "${ONEALL_SD:-}" ]; then echo "$ONEALL_SD"; return; fi
  if [ -n "${SDCARD_PATH:-}" ] && [ -d "$SDCARD_PATH" ]; then echo "$SDCARD_PATH"; return; fi
  case "$APP_DIR" in
    */Tools/*/*.pak) echo "${APP_DIR%%/Tools/*}";;
    */Apps/*|*/App/*) echo "${APP_DIR%%/App*/*}";;
    *) echo /mnt/SDCARD;;
  esac
}
SD="$(guess_sd)"

lc(){ printf '%s' "$1" | tr 'A-Z' 'a-z'; }
first_line(){ [ -r "$1" ] && head -n 1 "$1" 2>/dev/null | tr -d '\r\000' | cut -c1-80; }
# Tìm tên file/thư mục khớp mẫu ở vài chỗ cố định (không quét cả thẻ SD: Roms có hàng nghìn file).
scan_names(){
  for spec in "$SD:1" "$SD/System:2" "$SD/.system:2" "$SD/spruce:1" "$SD/Tools:1" "$SD/Apps:1" "$SD/App:1"; do
    d="${spec%:*}"; n="${spec##*:}"
    [ -d "$d" ] || continue
    r="$(find "$d" -maxdepth "$n" -iname "$1" 2>/dev/null | head -n 1)"
    [ -n "$r" ] && { echo "$r"; return 0; }
  done
  return 1
}
# Có file văn bản nhỏ ở gốc/System nhắc tới từ khóa không (README, version.txt...).
mention(){
  for f in "$SD"/*.txt "$SD"/*.md "$SD"/*.ini "$SD"/System/*.txt "$SD"/System/*.md "$SD"/.system/*.txt; do
    [ -f "$f" ] || continue
    [ "$(wc -c < "$f" 2>/dev/null || echo 999999)" -le 20000 ] || continue
    grep -qi "$1" "$f" 2>/dev/null && { echo "$f"; return 0; }
  done
  return 1
}

# ---------------------------------------------------------------- nhận diện
FW_ID=unknown; FW_NAME="Không xác định"; FW_VER=""; FW_FAMILY=unknown; STYLE=config; EVID=""
add_ev(){ EVID="$EVID
  - $1"; }
detect(){
  FW_ID=unknown; FW_NAME="Không xác định"; FW_VER=""; FW_FAMILY=unknown; STYLE=config; EVID=""
  ver_txt="$(first_line "$SD/.system/version.txt")"
  hit=""
  # 1) SpruceOS (kiểm tra trước NextUI vì App/ số ít không có ở NextUI/Stock). Dấu: thư mục spruce/,
  #    hoặc App/ đi cùng .config/ hoặc Themes/ (đã thấy trong tài liệu SpruceOS: .config, Themes, App).
  if [ -d "$SD/spruce" ] || { [ -d "$SD/App" ] && { [ -d "$SD/.config" ] || [ -d "$SD/Themes" ]; }; }; then
    FW_ID=spruce; FW_NAME="SpruceOS"; FW_FAMILY=spruce; STYLE=config
    for v in "$SD/spruce/spruce" "$SD/spruce/version.txt" "$SD/spruce/VERSION"; do
      [ -f "$v" ] && { FW_VER="$(first_line "$v")"; break; }
    done
    [ -d "$SD/spruce" ] && add_ev "thư mục spruce/ có mặt; phiên bản: ${FW_VER:-không đọc được}"
    [ -d "$SD/App" ] && add_ev "App/ (số ít) có mặt: One All phải nằm ở đó"
    [ -d "$SD/.config" ] && add_ev ".config/ có mặt (dấu SpruceOS)"
    [ -d "$SD/Themes" ] && add_ev "Themes/ có mặt (dấu SpruceOS)"
    return
  fi
  # 2) NextUI / MinUI: .system/<máy> + Tools/<máy>/X.pak (đã thấy trong tài liệu NextUI), hoặc được NextUI
  #    khởi chạy trực tiếp (biến PLATFORM và SDCARD_PATH được NextUI xuất cho pak). Mạnh nhất là biến env.
  if { [ -d "$SD/.system" ] && { [ -d "$SD/.system/$(platform_dir)" ] || [ -d "$SD/Tools" ] || [ -n "$ver_txt" ]; }; } \
     || { [ -n "${PLATFORM:-}" ] && [ -n "${SDCARD_PATH:-}" ]; }; then
    if grep -qi nextui "$SD/.system/version.txt" 2>/dev/null || [ -n "$(find "$SD/.system" -maxdepth 3 -iname '*nextui*' 2>/dev/null | head -n 1)" ]; then
      FW_ID=nextui; FW_NAME="NextUI"
    else FW_ID=minui; FW_NAME="MinUI / NextUI (chưa phân biệt)"; fi
    FW_FAMILY=minui; STYLE=pak; FW_VER="$ver_txt"
    [ -n "${PLATFORM:-}" ] && add_ev "biến PLATFORM=$PLATFORM do NextUI/MinUI xuất ra (mạnh nhất)"
    add_ev ".system/ có mặt; version.txt: ${ver_txt:-(trống)}"
    [ -d "$SD/Tools" ] && add_ev "Tools/ có mặt (app dạng .pak)"
    return
  fi
  # 3) CrossMix-OS / Stock Mix / MixOS: đều là Stock nên CHẠY GIỐNG NHAU (Apps/, config.json, /usr/trimui).
  #    Tên/ghi chú chỉ dùng để HIỂN THỊ; dấu của Stock Mix CHƯA xác minh trên máy thật.
  if [ -f "$USR/crossmix-version.txt" ]; then
    FW_ID=crossmix; FW_NAME="CrossMix-OS (có $USR/crossmix-version.txt)"; FW_FAMILY=stock
    FW_VER="$(first_line "$USR/crossmix-version.txt")"; add_ev "thấy $USR/crossmix-version.txt trên máy thật (nội dung: ${FW_VER:-trống})"
  elif hit="$(scan_names '*crossmix*')" || hit="$(mention crossmix)"; then
    FW_ID=crossmix; FW_NAME="CrossMix-OS"; FW_FAMILY=stock; add_ev "thấy dấu CrossMix: ${hit#$SD/}"
    FW_VER="$(printf '%s' "${hit##*/}" | sed -n 's/.*[vV]\([0-9][0-9.]*\).*/\1/p' | head -n 1)"
  elif hit="$(scan_names '*stockmix*')" || hit="$(scan_names '*stock*mix*')" || hit="$(scan_names '*stock_os_mix*')" || hit="$(mention 'stock os mix')" || hit="$(mention stockmix)"; then
    FW_ID=stockmix; FW_NAME="Stock OS Mix (StockMix)"; FW_FAMILY=stock; add_ev "thấy dấu Stock Mix (tên/ghi chú, CHƯA xác minh trên máy thật): ${hit#$SD/}"
    FW_VER="$(printf '%s' "${hit##*/}" | sed -n 's/.*[vV]\([0-9][0-9.]*\).*/\1/p' | head -n 1)"
  elif hit="$(scan_names '*mixos*')" || hit="$(scan_names '*mix*os*')" || hit="$(mention mixos)"; then
    FW_ID=mixos; FW_NAME="MixOS"; FW_FAMILY=stock; add_ev "thấy dấu MixOS (tên/ghi chú, CHƯA xác minh): ${hit#$SD/}"
    FW_VER="$(printf '%s' "${hit##*/}" | sed -n 's/.*[vV]\([0-9][0-9.]*\).*/\1/p' | head -n 1)"
  fi
  if [ "$FW_FAMILY" = stock ]; then
    [ -d "$USR" ] && add_ev "$USR có mặt (nền TrimUI Stock)"
    [ -d "$SD/Apps" ] && add_ev "Apps/ có mặt"
    return
  fi
  # 4) TrimUI Stock thuần
  if [ -d "$USR" ] || [ -d "$SD/Apps" ]; then
    FW_ID=stock; FW_NAME="TrimUI Stock OS"; FW_FAMILY=stock; STYLE=config
    for v in "$USR/version" "$USR/VERSION" "$USR/etc/version" /etc/trimui_version /etc/version; do
      [ -f "$v" ] && { FW_VER="$(first_line "$v")"; add_ev "phiên bản từ ${v}"; break; }
    done
    [ -d "$USR" ] && add_ev "$USR có mặt"
    [ -d "$SD/Apps" ] && add_ev "Apps/ có mặt"
    return
  fi
  add_ev "không thấy .system, spruce, App/, dấu CrossMix/Mix, $USR hay Apps/"
}

platform_dir(){ # tg5040 (Brick), tg3040 (Smart Pro), h700 (RG XX)...: ưu tiên PLATFORM của NextUI, rồi Tools/ hoặc .system/
  if [ -n "${PLATFORM:-}" ] && { [ -d "$SD/Tools/$PLATFORM" ] || [ -d "$SD/.system/$PLATFORM" ]; }; then echo "$PLATFORM"; return; fi
  for base in "$SD/Tools" "$SD/.system"; do
    [ -d "$base" ] || continue
    for d in "$base"/*/; do
      d="${d%/}"; n="${d##*/}"
      case "$n" in tg[0-9]*|h700|my355|rg35xx*|*[0-9][0-9][0-9][0-9]*) echo "$n"; return;; esac
    done
  done
  echo tg5040
}
model(){ [ -r /proc/device-tree/model ] && tr -d '\000' < /proc/device-tree/model 2>/dev/null; }
apps_root(){
  case "$APP_DIR" in
    */Apps/*|*/App/*) dirname "$APP_DIR"; return;;
  esac
  for d in "$SD/Apps" "$SD/App"; do [ -d "$d" ] && { echo "$d"; return; }; done
  echo "$SD/Apps"
}
sdl_dirs(){ # các thư mục có libSDL2-2.0.so.0, cách nhau dấu :
  out=""
  PL="$(platform_dir)"
  for d in "$USR/lib" /usr/lib /lib /usr/lib64 /lib64 /usr/lib/aarch64-linux-gnu /lib/aarch64-linux-gnu \
           "$SD/.system/$PL/lib" "$SD/.system/lib" "$SD/System/lib" "$SD/System/usr/trimui/lib" "$SD/spruce/lib" "$SD/spruce/bin/lib" "$APP_DIR/lib"; do
    if [ -e "$d/libSDL2-2.0.so.0" ]; then case ":$out:" in *":$d:"*) ;; *) out="${out:+$out:}$d";; esac; fi
  done
  printf '%s' "$out"
}
is_elf(){ [ "$(head -c 4 "$1" 2>/dev/null | tr -d '\177')" = "ELF" ]; }
has_cr(){ grep -q "$(printf '\r')" "$1" 2>/dev/null; }

show_detect(){
  detect
  echo "== Firmware =="
  echo "Tên      : $FW_NAME"
  echo "Phiên bản: ${FW_VER:-không đọc được}"
  echo "Họ       : $FW_FAMILY (kiểu app: $( [ "$STYLE" = pak ] && echo '.pak trong Tools' || echo 'config.json trong thư mục app'))"
  m="$(model)"; echo "Máy      : ${m:-không đọc được} ($(uname -m 2>/dev/null))"
  echo "Thẻ SD   : $SD"
  echo "Thư mục app: $(apps_root)"
  echo "Bằng chứng:$EVID"
  if [ "$FW_ID" = unknown ]; then
    echo
    echo "Không nhận diện được. One All vẫn chạy theo kiểu Stock. Chạy 'Báo cáo FW đầy đủ' rồi gửi"
    echo "file oneall_fw_report.txt ở gốc thẻ SD để thêm firmware này."
  fi
}

# ---------------------------------------------------------------- kiểm tra
PROB=0; WARN=0
okk(){ echo "[OK]      $1"; }
bad(){ echo "[LỖI]     $1"; PROB=$((PROB+1)); }
wrn(){ echo "[CẢNH BÁO] $1"; WARN=$((WARN+1)); }
do_check(){
  detect; PROB=0; WARN=0
  echo "== Kiểm tra One All trên: $FW_NAME ${FW_VER:+($FW_VER)} =="
  # 1 binary
  if [ ! -f "$APP_DIR/oneall" ]; then bad "thiếu file oneall (cài lại One All)"
  else
    [ -x "$APP_DIR/oneall" ] && okk "oneall có quyền chạy" || bad "oneall thiếu quyền chạy (Fix sẽ chmod +x)"
    if is_elf "$APP_DIR/oneall"; then okk "oneall là file ELF"; else bad "oneall không phải ELF (tải lỗi/ sai file)"; fi
  fi
  [ "$(uname -m)" = aarch64 ] && okk "CPU aarch64" || wrn "CPU $(uname -m): One All chỉ có bản ARM64"
  # 2 script
  for f in launch.sh scripts/*.sh; do
    [ -f "$APP_DIR/$f" ] || continue
    if has_cr "$APP_DIR/$f"; then bad "$f có ký tự CR (sửa bằng Notepad/Windows) -> 'not found' khi mở (Fix sẽ xóa CR)"; fi
    [ -x "$APP_DIR/$f" ] || wrn "$f thiếu quyền chạy (Fix sẽ chmod +x)"
  done
  # 3 cách firmware mở app
  if [ "$STYLE" = pak ]; then
    PL="$(platform_dir)"; P="$SD/Tools/$PL/OneAll.pak/launch.sh"
    [ -f "$P" ] && okk "có Tools/$PL/OneAll.pak/launch.sh" || bad "chưa có OneAll.pak trong Tools/$PL (NextUI/MinUI không đọc config.json) -> Fix sẽ tạo"
  else
    if [ -s "$APP_DIR/config.json" ] && grep -q '"launch"' "$APP_DIR/config.json" 2>/dev/null; then okk "config.json hợp lệ"
    else bad "config.json thiếu/rỗng/hỏng -> launcher không hiện app (Fix sẽ tạo lại)"; fi
    case "$APP_DIR" in
      */Apps/*|*/App/*) okk "One All nằm trong thư mục app của firmware: $(dirname "$APP_DIR")";;
      *) wrn "One All không nằm trong Apps/ hay App/ (đang ở $APP_DIR)";;
    esac
  fi
  # 4 thư viện
  dirs="$(sdl_dirs)"
  if [ -n "$dirs" ]; then okk "thấy libSDL2 ở: $dirs"; else bad "không thấy libSDL2-2.0.so.0 ở thư mục thường gặp"; fi
  if is_elf "$APP_DIR/oneall" && [ "$(uname -m)" = aarch64 ]; then
    miss="$(LD_TRACE_LOADED_OBJECTS=1 LD_LIBRARY_PATH="${dirs:+$dirs:}$USR/lib:/usr/lib:/lib" "$APP_DIR/oneall" 2>&1 | grep 'not found' | head -n 3)"
    [ -z "$miss" ] && okk "mọi thư viện của oneall đều tìm thấy" || bad "thiếu thư viện: $miss"
  fi
  gl="$(getconf GNU_LIBC_VERSION 2>/dev/null | sed 's/glibc //')"
  if [ -n "$gl" ]; then okk "glibc $gl (cần >= 2.27)"
  else echo "[THÔNG TIN] không phải glibc (thiết bị không có getconf; Tina/OpenWrt thường dùng libc khác). Chỉ cần mọi thư viện đã tìm thấy."; fi
  # 5 thiết bị
  ls /dev/input/event* >/dev/null 2>&1 && okk "có thiết bị nhập /dev/input/event*" || wrn "không thấy /dev/input/event*"
  { [ -e /dev/fb0 ] || [ -e /dev/dri/card0 ]; } && okk "có thiết bị hiển thị (fb0/dri)" || wrn "không thấy /dev/fb0 hay /dev/dri/card0"
  # 6 ghi được
  t="$APP_DIR/.fw_write_test"
  if : > "$t" 2>/dev/null; then rm -f "$t"; okk "ghi được vào thư mục One All"; else bad "không ghi được vào $APP_DIR (thẻ SD chỉ đọc/đầy?)"; fi
  # 7 trạng thái lần chạy trước
  [ -f "$FWDIR/env.sh" ] && { grep -q '^# trial' "$FWDIR/env.sh" 2>/dev/null && wrn ".fw/env.sh đang ở chế độ thử" || okk ".fw/env.sh đã lưu hồ sơ firmware"; }
  [ -f "$APP_DIR/.ota/bad_version" ] && wrn "có .ota/bad_version: một bản cập nhật từng lỗi và đã bị hoàn tác"
  echo "== Kết quả: $PROB lỗi, $WARN cảnh báo =="
  [ "$PROB" -eq 0 ] && echo "Không thấy lỗi cấu hình. Nếu vẫn không mở được: Báo cáo FW đầy đủ rồi gửi file." || echo "Bấm 'Fix FW' để sửa các lỗi [LỖI]."
}

# ---------------------------------------------------------------- sửa
fixed=0
note(){ echo "[ĐÃ SỬA] $1"; fixed=$((fixed+1)); }
do_fix(){
  detect; fixed=0
  echo "== Fix FW cho: $FW_NAME ${FW_VER:+($FW_VER)} =="
  # a. quyền chạy
  for f in oneall launch.sh scripts/*.sh Relax/*/launch.sh Relax/*/bin/*; do
    [ -f "$APP_DIR/$f" ] || continue
    [ -x "$APP_DIR/$f" ] || { chmod +x "$APP_DIR/$f" 2>/dev/null && note "chmod +x $f"; }
  done
  # b. CRLF -> LF trong script và config
  for f in launch.sh config.json scripts/*.sh Relax/*/launch.sh; do
    [ -f "$APP_DIR/$f" ] || continue
    if has_cr "$APP_DIR/$f"; then
      if tr -d '\r' < "$APP_DIR/$f" > "$APP_DIR/$f.fwtmp" 2>/dev/null && cat "$APP_DIR/$f.fwtmp" > "$APP_DIR/$f"; then note "xóa ký tự CR trong $f"; fi
      rm -f "$APP_DIR/$f.fwtmp"
    fi
  done
  # c. cách firmware mở app
  if [ "$STYLE" = pak ]; then
    PL="$(platform_dir)"; PD="$SD/Tools/$PL/OneAll.pak"
    if [ -d "$PD" ] && [ "$(cd "$PD" && pwd -P)" = "$(cd "$APP_DIR" && pwd -P)" ]; then
      echo "[GHI CHÚ]  One All đang chạy đúng từ Tools/$PL/OneAll.pak: không tạo shim (tránh ghi đè launch.sh thật)."
    elif [ ! -f "$PD/launch.sh" ] || { grep -q 'pak do fw.sh tạo' "$PD/launch.sh" 2>/dev/null && ! grep -q "$APP_DIR/launch.sh" "$PD/launch.sh" 2>/dev/null; }; then
      mkdir -p "$PD" 2>/dev/null
      printf '#!/bin/sh\n# One All - pak do fw.sh tạo cho NextUI/MinUI\nexec sh "%s/launch.sh" "$@"\n' "$APP_DIR" > "$PD/launch.sh" 2>/dev/null \
        && chmod +x "$PD/launch.sh" && note "tạo Tools/$PL/OneAll.pak/launch.sh (mở One All từ menu Tools)"
    fi
  else
    if ! { [ -s "$APP_DIR/config.json" ] && grep -q '"launch"' "$APP_DIR/config.json" 2>/dev/null; }; then
      v="$(first_line "$APP_DIR/VERSION")"
      printf '{\n  "label": "AThu - One All - v%s",\n  "icon": "icon.png",\n  "iconsel": "icon.png",\n  "launch": "launch.sh",\n  "description": "One All - quan ly ung dung va chan doan"\n}\n' "${v:-?}" > "$APP_DIR/config.json" \
        && note "tạo lại config.json"
    fi
    case "$APP_DIR" in
      */Apps/*|*/App/*) ;;
      *) echo "[GHI CHÚ]  One All đang ở $APP_DIR; hãy chép vào $(apps_root)/ONE_ALL để launcher thấy.";;
    esac
  fi
  # d. hồ sơ firmware: thư mục app + đường dẫn thư viện (launch.sh nạp .fw/env.sh)
  mkdir -p "$FWDIR" 2>/dev/null
  dirs="$(sdl_dirs)"
  keep_trial=""
  [ -f "$FWDIR/env.sh" ] && keep_trial="$(grep -E '^(# trial|# confirmed|export SDL_[A-Z_]*=)' "$FWDIR/env.sh" 2>/dev/null)"
  {
    echo "# One All - hồ sơ firmware (fw.sh fix tự ghi, xóa file này để tạo lại)"
    echo "# fw: $FW_NAME $FW_VER"
    echo "ONEALL_FW_ID=$FW_ID; export ONEALL_FW_ID"
    echo "ONEALL_FW_STYLE=$STYLE; export ONEALL_FW_STYLE"
    echo "ONEALL_APPS_ROOT=\"$(apps_root)\"; export ONEALL_APPS_ROOT"
    echo "ONEALL_SD=\"$SD\"; export ONEALL_SD"
    [ -n "$dirs" ] && echo "ONEALL_LD_EXTRA=\"$dirs\"; export ONEALL_LD_EXTRA"
    [ -n "$keep_trial" ] && printf '%s\n' "$keep_trial"
    :
  } > "$FWDIR/env.sh.new" 2>/dev/null && mv -f "$FWDIR/env.sh.new" "$FWDIR/env.sh" && note "ghi hồ sơ firmware .fw/env.sh (thư mục app, đường dẫn thư viện)"
  rm -f "$FWDIR/crash" 2>/dev/null
  sync 2>/dev/null
  echo "== Xong: $fixed thay đổi =="
  [ "$fixed" -eq 0 ] && echo "Không có gì cần sửa. Nếu One All vẫn lỗi, chạy 'Báo cáo FW đầy đủ' và gửi file."
  [ "${1:-}" = auto ] || echo "Mở lại One All để áp dụng."
  return 0
}

# ---------------------------------------------------------------- tự động (mỗi lần mở)
# Vân tay = firmware + phiên bản + thẻ SD + thư mục app + kiểu app + PLATFORM. Không đổi và đã có hồ sơ => không làm gì.
# Lần đầu, sau OTA đổi firmware, đổi thẻ SD, hoặc hồ sơ bị xóa => chạy do_fix auto rồi lưu vân tay.
# Thiếu file thiết yếu (config.json, quyền chạy launch.sh, CRLF) thì phải sửa dù vân tay không đổi.
needs_fix(){
  if [ "$STYLE" = config ] && [ ! -s "$APP_DIR/config.json" ]; then return 0; fi
  [ -x "$APP_DIR/launch.sh" ] || return 0
  has_cr "$APP_DIR/launch.sh" && return 0
  return 1
}
auto(){
  detect
  fp="$FW_ID|$FW_VER|$SD|$(apps_root)|$STYLE|${PLATFORM:-}"
  old="$(head -n 1 "$FWDIR/fingerprint" 2>/dev/null)"
  if [ -f "$FWDIR/env.sh" ] && [ "$fp" = "$old" ] && ! needs_fix; then return 0; fi
  echo "[fw] tự nhận diện: $FW_NAME ${FW_VER:-} (thay đổi hoặc lần đầu) => Fix FW tự động"
  do_fix auto
  mkdir -p "$FWDIR" 2>/dev/null
  printf '%s\n' "$fp" > "$FWDIR/fingerprint.new" 2>/dev/null && mv -f "$FWDIR/fingerprint.new" "$FWDIR/fingerprint" 2>/dev/null
  return 0
}

# ---------------------------------------------------------------- báo cáo
do_report(){
  out="${ONEALL_FW_REPORT:-$SD/oneall_fw_report.txt}"
  {
    echo "== One All FW report $(date 2>/dev/null) =="
    echo "One All: $(first_line "$APP_DIR/VERSION") dir=$APP_DIR"
    show_detect
    echo; echo "== uname =="; uname -a 2>&1
    echo "== /proc/version =="; cat /proc/version 2>&1 | cut -c1-200
    echo "== model =="; model
    echo "== glibc =="; getconf GNU_LIBC_VERSION 2>&1
    echo "== gốc thẻ SD ($SD) =="; ls -a "$SD" 2>&1 | head -n 60
    for d in "$SD/System" "$SD/.system" "$SD/spruce" "$SD/Tools" "$SD/Apps" "$SD/App"; do
      [ -d "$d" ] && { echo "== ls $d =="; ls -a "$d" 2>&1 | head -n 40; }
    done
    echo "== $USR =="; ls -a "$USR" 2>&1 | head -n 40
    echo "== phiên bản/ghi chú firmware =="
    for f in "$SD/.system/version.txt" "$USR/version" "$SD/spruce/spruce" /etc/os-release; do [ -f "$f" ] && { echo "-- $f"; head -n 5 "$f" 2>/dev/null | cut -c1-160; }; done
    echo "== marker trong $USR (nội dung) =="; for f in "$USR/crossmix-version.txt" "$USR/version"; do [ -f "$f" ] && { echo "-- $f"; head -n 8 "$f" 2>/dev/null | cut -c1-200; }; done
    echo "== menu nhanh/giao diện trong $USR (có thể chứa danh sách ô menu) =="; for d in osd scene fnkeys apps; do [ -d "$USR/$d" ] && { echo "-- ls $USR/$d"; ls -a "$USR/$d" 2>&1 | head -n 60; }; done
    for f in "$USR/features.json" "$USR/fnkeys"/* "$USR/osd"/* "$USR/scene"/*; do
        [ -f "$f" ] || continue
        sz=$(wc -c < "$f" 2>/dev/null || echo 99999)
        [ "$sz" -le 8000 ] || { echo "-- $f (bo qua: $sz byte)"; continue; }
        # chi in file van ban (bo file nhi phan, vd: trimui_osdd)
        if head -c 512 "$f" 2>/dev/null | LC_ALL=C grep -q '[[:cntrl:]]' 2>/dev/null; then echo "-- $f (nhi phan, $sz byte)"; continue; fi
        echo "-- $f ($sz byte)"; tr -d '\r' < "$f" 2>/dev/null | cut -c1-200; echo
    done
    echo "== libSDL2 ==" ; sdl_dirs; echo
    echo "== thiết bị =="; ls /dev/input 2>&1 | head -n 20; ls /dev/fb* /dev/dri 2>&1 | head -n 10
    echo "== tiến trình cha (ai mở One All) =="; tr '\000' ' ' < "/proc/$PPID/cmdline" 2>/dev/null; echo
    echo "== biến môi trường SDL/LD =="; env 2>/dev/null | grep -E '^(SDL_|LD_LIBRARY_PATH|PATH|HOME)=' | cut -c1-200
    echo "== mount =="; mount 2>&1 | grep -E ' /mnt|SDCARD' | head -n 6
    echo "== một số file trong One All =="; ls -la "$APP_DIR" 2>&1 | head -n 40
    echo "== oneall.log (cuối) =="; tail -n 40 "$APP_DIR/oneall.log" 2>&1
    echo; do_check
  } > "$out" 2>&1
  echo "Đã ghi báo cáo: $out"
  echo "Gửi file này cho người hỗ trợ nếu firmware không được nhận diện hoặc One All vẫn lỗi."
  cat "$out" | head -n 40
}

case "${1:-}" in
detect) show_detect;;
auto) auto;;
env) detect
  echo "FW_ID=$FW_ID"; echo "FW_NAME=$FW_NAME"; echo "FW_VER=$FW_VER"; echo "FW_FAMILY=$FW_FAMILY"; echo "STYLE=$STYLE"
  echo "SD=$SD"; echo "APPS_ROOT=$(apps_root)"; echo "SDL_DIRS=$(sdl_dirs)";;
check) do_check;;
fix) do_fix "${2:-}";;
report) do_report;;
ladder)
  n="${2:-1}"
  mkdir -p "$FWDIR" 2>/dev/null
  case "$n" in
    1) echo "[fw] lần 1: tự Fix FW"; do_fix auto;;
    2) echo "[fw] lần 2: thử vẽ bằng phần mềm (SDL_RENDER_DRIVER=software)"
       { [ -f "$FWDIR/env.sh" ] && grep -v -E '^(# trial|export SDL_)' "$FWDIR/env.sh"
         echo "# trial"; echo "export SDL_RENDER_DRIVER=software"; } > "$FWDIR/env.sh.new" 2>/dev/null
       mv -f "$FWDIR/env.sh.new" "$FWDIR/env.sh";;
  esac;;
confirm) # lần thử có kết quả tốt: giữ lại
  [ -f "$FWDIR/env.sh" ] && sed 's/^# trial$/# confirmed/' "$FWDIR/env.sh" > "$FWDIR/env.sh.new" 2>/dev/null && mv -f "$FWDIR/env.sh.new" "$FWDIR/env.sh"
  echo "[fw] đã lưu cấu hình đang chạy tốt";;
giveup) # mọi cách đều thất bại: bỏ cấu hình thử, ghi báo cáo
  [ -f "$FWDIR/env.sh" ] && { grep -v -E '^(# trial|export SDL_)' "$FWDIR/env.sh" > "$FWDIR/env.sh.new" 2>/dev/null; mv -f "$FWDIR/env.sh.new" "$FWDIR/env.sh"; }
  do_report >/dev/null 2>&1; echo "[fw] đã thử mọi cách; báo cáo ở $SD/oneall_fw_report.txt";;
*) echo "Dùng: fw.sh detect|env|check|fix|auto|report|ladder N|confirm|giveup"; exit 2;;
esac
exit 0
