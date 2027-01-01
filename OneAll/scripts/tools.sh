#!/bin/sh
# One All - công cụ. Dùng: tools.sh <lệnh>. Kết quả in ra stdout (One All hiển thị trong khung báo cáo).
# Lệnh: fixloading fixdpad undodpad radiag raundo backup restorecfg autostart_on autostart_off probe fwdetect fwcheck fwfix fwreport
APP_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
SD="${ONEALL_SD:-/mnt/SDCARD}"
APPS="${ONEALL_APPS_ROOT:-$SD/Apps}"
BK="$SD/OneAll_Backup"
RA="$SD/RetroArch"
# thư mục cache an toàn để xóa (mỗi dòng một thư mục)
CACHES="$APP_DIR/Relax/TikTokLite/cache
$APP_DIR/Relax/GiaiTri/data/cache
/tmp/music_ytdlp
$APP_DIR/Relax/RetroBooks/data/covers"
now(){ date +%Y%m%d_%H%M%S 2>/dev/null || echo manual; }

case "$1" in storage|clearcache) IFS='
';; esac
case "$1" in
fixloading)
  echo "== Sửa Loading =="
  echo "Quét file *cache*.db có kích thước 0 byte trong Best, Emus, Roms"
  n=0
  for d in "$SD/Best" "$SD/Emus" "$SD/Roms"; do
    [ -d "$d" ] || { echo "(bỏ qua, không có thư mục: $d)"; continue; }
    for f in $(find "$d" -type f -name '*cache*.db' -size 0c 2>/dev/null | tr ' ' '\001'); do
      f=$(echo "$f" | tr '\001' ' ')
      if rm -f "$f" 2>/dev/null; then n=$((n+1)); echo "đã xóa: ${f#$SD/}"; else echo "KHÔNG xóa được: $f"; fi
    done
  done
  sync
  echo "Xong: đã xóa $n file cache rỗng."
  echo "Chỉ xóa file có đúng 0 byte; không động tới cache có dữ liệu."
  ;;

storage)
  echo "== Dung lượng =="
  df -h "$SD" 2>/dev/null | awk 'END{print "Thẻ SD: tổng " $(NF-4) " · đã dùng " $(NF-3) " · còn trống " $(NF-2)}'
  kb(){ du -sk "$1" 2>/dev/null | awk '{print $1}'; }
  mb(){ awk '{k=$1; sub(/^[0-9]+\t/,""); printf "%8.1f MB  %s\n", k/1024, $0}'; }
  c=0; for d in $CACHES; do [ -d "$d" ] && c=$((c+$(kb "$d"))); done
  printf 'Cache xóa được: %s\n' "$(echo "$c" | awk '{printf "%.1f MB",$1/1024}')"
  echo; echo "-- App (lớn nhất trước) --"
  for d in "$APPS"/*/; do [ -d "$d" ] && { d=${d%/}; printf '%s\t%s\n' "$(kb "$d")" "${d##*/}"; }; done | sort -rn | mb
  echo; echo "-- Bên trong One All/Relax --"
  for d in "$APP_DIR"/Relax/*/; do [ -d "$d" ] && { d=${d%/}; printf '%s\t%s\n' "$(kb "$d")" "${d##*/}"; }; done | sort -rn | mb
  ;;

clearcache)
  echo "== Xóa cache =="
  total=0
  for d in $CACHES; do
    [ -d "$d" ] || continue
    k=$(du -sk "$d" 2>/dev/null | awk '{print $1}')
    # chỉ xóa nội dung, giữ lại thư mục
    find "$d" -mindepth 1 -delete 2>/dev/null
    left=$(du -sk "$d" 2>/dev/null | awk '{print $1}')
    total=$((total+${k:-0}-${left:-0}))
  done
  sync
  echo "$total" | awk '{printf "Xong: đã giải phóng %.1f MB.\n",$1/1024}'
  echo "Chỉ xóa cache của One All."
  echo "Giữ nguyên: app khác, truyện, nhạc, đăng nhập, cài đặt."
  ;;

fixdpad)
  echo "== Sửa D-pad RetroArch =="
  [ -d "$RA" ] || { echo "LỖI: không thấy thư mục $RA"; exit 1; }
  BKD="$BK/dpad_fix/current"; mkdir -p "$BKD"
  echo "Sao lưu từng file trước khi sửa vào: ${BKD#$SD/}"
  for p in ra64.a133 ra64.a523 ra64.bin ra64.trimui retroarch; do killall -9 "$p" 2>/dev/null; done
  for f in /tmp/trimui_inputd/input_no_dpad /tmp/trimui_inputd/input_dpad_to_joystick /var/trimui_inputd/input_no_dpad /var/trimui_inputd/input_dpad_to_joystick /tmp/cmd_to_run.sh; do rm -f "$f" 2>/dev/null; done
  save(){ rel="${1#$SD/}"; [ -e "$BKD/$rel" ] && return 0; mkdir -p "$BKD/$(dirname "$rel")"; cp -p "$1" "$BKD/$rel"; echo "$rel" >> "$BKD/manifest.txt"; }
  fix_btn(){ pre="$2"; [ -n "$pre" ] || pre='\(player[0-9]*_\)\{0,1\}'
             sed -i -e "s/^\(input_${pre}up_btn\)[[:space:]]*=.*/\1 = \"11\"/" \
                    -e "s/^\(input_${pre}down_btn\)[[:space:]]*=.*/\1 = \"12\"/" \
                    -e "s/^\(input_${pre}left_btn\)[[:space:]]*=.*/\1 = \"13\"/" \
                    -e "s/^\(input_${pre}right_btn\)[[:space:]]*=.*/\1 = \"14\"/" "$1"; }
  cnt=0
  CFG="$RA/retroarch.cfg"
  if [ -f "$CFG" ]; then
    save "$CFG"
    sed -i -e 's/^\(input_player[1-4]_analog_dpad_mode\)[[:space:]]*=.*/\1 = "1"/' \
           -e 's/^input_player1_up[[:space:]]*=.*/input_player1_up = "up"/' \
           -e 's/^input_player1_down[[:space:]]*=.*/input_player1_down = "down"/' \
           -e 's/^input_player1_left[[:space:]]*=.*/input_player1_left = "left"/' \
           -e 's/^input_player1_right[[:space:]]*=.*/input_player1_right = "right"/' \
           -e 's/^config_save_on_exit[[:space:]]*=.*/config_save_on_exit = "false"/' "$CFG"
    fix_btn "$CFG" '\(player1_\)\{0,1\}'
    for pl in 1 2 3 4; do grep -q "^input_player${pl}_analog_dpad_mode" "$CFG" || echo "input_player${pl}_analog_dpad_mode = \"1\"" >> "$CFG"; done
    cnt=$((cnt+1)); echo "đã sửa: retroarch.cfg"
  else
    echo "(không có retroarch.cfg)"
  fi
  for cdir in "$RA/config" "$RA/.retroarch/config" "$RA/.config/retroarch/config"; do
    [ -d "$cdir" ] || continue
    for f in $(find "$cdir" -type f -name '*.cfg' 2>/dev/null | tr ' ' '\001'); do
      f=$(echo "$f" | tr '\001' ' ')
      grep -q -E '^input_player[0-9]*_(analog_dpad_mode|(up|down|left|right)_btn)' "$f" 2>/dev/null || continue
      save "$f"
      sed -i -e 's/^\(input_player[0-9]*_analog_dpad_mode\)[[:space:]]*=.*/\1 = "1"/' "$f"; fix_btn "$f"
      cnt=$((cnt+1)); echo "đã sửa: ${f#$SD/}"
    done
  done
  for adir in "$RA/autoconfig/sdl2" "$RA/.retroarch/autoconfig/sdl2" "$RA/.config/retroarch/autoconfig/sdl2"; do
    [ -d "$adir" ] || continue
    for f in "$adir"/*.cfg; do
      [ -f "$f" ] || continue
      case "$(basename "$f" | tr 'A-Z' 'a-z')" in *trimui*|*xbox*|*x360*|*pad*) ;; *) continue;; esac
      save "$f"; fix_btn "$f"; cnt=$((cnt+1)); echo "đã sửa: ${f#$SD/}"
    done
  done
  sync
  echo "Xong: sửa $cnt file. Bản gốc ở ${BKD#$SD/}; dùng 'Hoàn tác sửa D-pad' để trả lại."
  ;;

undodpad)
  echo "== Hoàn tác sửa D-pad =="
  BKD="$BK/dpad_fix/current"
  [ -f "$BKD/manifest.txt" ] || { echo "Không có bản sao lưu D-pad để hoàn tác."; exit 0; }
  n=0
  while IFS= read -r rel; do
    [ -f "$BKD/$rel" ] || continue
    if cp -p "$BKD/$rel" "$SD/$rel" 2>/dev/null; then n=$((n+1)); echo "đã trả: $rel"; else echo "KHÔNG trả được: $rel"; fi
  done < "$BKD/manifest.txt"
  mv "$BKD" "$BK/dpad_fix/undone_$(now)" 2>/dev/null
  sync; echo "Xong: trả $n file về trạng thái trước khi sửa."
  ;;

radiag)
  echo "== Chẩn đoán RetroArch (chỉ đọc) =="
  echo "Kiến trúc: $(uname -m 2>/dev/null)"
  part=$(grep -m1 -i 'CPU part' /proc/cpuinfo 2>/dev/null | awk '{print $NF}')
  case "$part" in
    0xd03) echo "CPU part $part = Cortex-A53 (dòng A133, ví dụ TrimUI Brick)";;
    0xd05) echo "CPU part $part = Cortex-A55 (dòng A523, ví dụ Smart Pro S)";;
    "") echo "CPU part: không đọc được";;
    *) echo "CPU part $part: không nhận dạng";;
  esac
  [ -d "$RA" ] || { echo "Không thấy $RA"; exit 0; }
  echo "-- Các file ra64* --"
  for f in "$RA"/ra64*; do [ -e "$f" ] && echo "$(ls -l "$f" | awk '{print $5, $9}')"; done
  if command -v md5sum >/dev/null 2>&1; then
    cur=$(md5sum "$RA/ra64.bin" 2>/dev/null | cut -d' ' -f1); a5=$(md5sum "$RA/ra64.a523" 2>/dev/null | cut -d' ' -f1); a1=$(md5sum "$RA/ra64.a133" 2>/dev/null | cut -d' ' -f1)
    [ -n "$cur" ] && [ "$cur" = "$a5" ] && echo "ra64.bin đang TRÙNG bản ra64.a523 (A523)."
    [ -n "$cur" ] && [ "$cur" = "$a1" ] && echo "ra64.bin đang trùng bản ra64.a133 (A133)."
  fi
  if [ -f "$RA/ra64.trimui" ]; then
    grep -q lib_a523 "$RA/ra64.trimui" 2>/dev/null && echo "Wrapper ra64.trimui có trỏ lib_a523." || echo "Wrapper ra64.trimui không trỏ lib_a523."
  fi
  [ -f "$RA/ra64.bin.backup_orig" ] && echo "CÓ bản sao lưu ra64.bin.backup_orig (dùng 'Khôi phục RetroArch từ backup_orig')." || echo "Không có ra64.bin.backup_orig."
  [ -f "$RA/ra64.trimui.backup_orig" ] && echo "CÓ bản sao lưu ra64.trimui.backup_orig." || echo "Không có ra64.trimui.backup_orig."
  [ "$part" = "0xd03" ] && [ -f "$RA/ra64.bin.backup_orig" ] && echo "LƯU Ý: máy A133 mà RetroArch từng bị thay bản A523 thì nên khôi phục từ backup_orig."
  echo "Không có gì bị thay đổi."
  ;;

raundo)
  echo "== Khôi phục RetroArch từ backup_orig =="
  [ -f "$RA/ra64.bin.backup_orig" ] || { echo "Không có $RA/ra64.bin.backup_orig: không làm gì."; exit 0; }
  T=$(now); mkdir -p "$BK/retroarch_before_restore_$T"
  for n in ra64.bin ra64.trimui; do [ -f "$RA/$n" ] && cp -p "$RA/$n" "$BK/retroarch_before_restore_$T/$n"; done
  echo "Đã giữ bản hiện tại ở OneAll_Backup/retroarch_before_restore_$T"
  cp -p "$RA/ra64.bin.backup_orig" "$RA/ra64.bin" && echo "đã trả ra64.bin"
  [ -f "$RA/ra64.trimui.backup_orig" ] && cp -p "$RA/ra64.trimui.backup_orig" "$RA/ra64.trimui" && echo "đã trả ra64.trimui"
  chmod +x "$RA/ra64.bin" "$RA/ra64.trimui" 2>/dev/null; sync
  echo "Xong. Mở thử một game để xác nhận."
  ;;

backup)
  echo "== Sao lưu cấu hình One All =="
  D="$BK/config_$(now)"; mkdir -p "$D" || { echo "LỖI: không tạo được $D"; exit 1; }
  for f in meta.tsv swap.cfg joymap.conf ota.conf; do [ -f "$APP_DIR/$f" ] && cp -p "$APP_DIR/$f" "$D/$f" && echo "đã sao lưu: $f"; done
  : > "$D/hidden.txt"
  for d in "$APPS"/*/; do d="${d%/}"; [ -f "$d/config.json.oneall_hidden" ] && [ ! -f "$d/config.json" ] && basename "$d" >> "$D/hidden.txt"; done
  echo "app đang ẩn: $(wc -l < "$D/hidden.txt" | tr -d ' ')"
  WEB="$APPS/ONE_ALL_WEB"; mkdir -p "$D/web"
  for f in bookmarks.tsv history.tsv oneweb.conf; do [ -f "$WEB/$f" ] && cp -p "$WEB/$f" "$D/web/$f" && echo "đã sao lưu trình duyệt: $f"; done
  echo "$D" > "$BK/latest"
  # giữ tối đa 5 bản
  for old in $(ls -d "$BK"/config_* 2>/dev/null | sort | head -n -5); do rm -rf "$old"; done
  sync
  echo "Xong: ${D#$SD/}"
  echo "Chép thư mục OneAll_Backup sang thẻ SD khác để chuyển cấu hình."
  ;;

restorecfg)
  echo "== Khôi phục cấu hình =="
  D=$(cat "$BK/latest" 2>/dev/null); [ -d "$D" ] || D=$(ls -d "$BK"/config_* 2>/dev/null | sort | tail -n 1)
  case "$D" in "$SD"/*) ;; *) D="$BK/$(basename "$D")";; esac
  [ -d "$D" ] || { echo "Không có bản sao lưu nào trong $BK"; exit 0; }
  echo "Dùng bản: ${D#$SD/}"
  for f in meta.tsv swap.cfg joymap.conf ota.conf; do [ -f "$D/$f" ] && cp -p "$D/$f" "$APP_DIR/$f" && echo "đã khôi phục: $f"; done
  WEB="$APPS/ONE_ALL_WEB"
  if [ -d "$D/web" ] && [ -d "$WEB" ]; then for f in bookmarks.tsv history.tsv oneweb.conf; do [ -f "$D/web/$f" ] && cp -p "$D/web/$f" "$WEB/$f" && echo "đã khôi phục trình duyệt: $f"; done; fi
  h=0; s=0
  if [ -f "$D/hidden.txt" ]; then
    while IFS= read -r id; do
      [ -n "$id" ] || continue; d="$APPS/$id"
      if [ -f "$d/config.json" ] && [ ! -f "$d/config.json.oneall_hidden" ]; then mv "$d/config.json" "$d/config.json.oneall_hidden" && h=$((h+1)); else s=$((s+1)); fi
    done < "$D/hidden.txt"
  fi
  sync
  echo "Đã ẩn lại $h app; bỏ qua $s (không có app đó hoặc đã ẩn)."
  ;;

autostart_on)
  ST="$SD/System/starts"
  [ -d "$ST" ] || { echo "Firmware không có thư mục $ST: không bật được."; exit 1; }
  cat > "$ST/02_oneall_swap.sh" <<EOT
#!/bin/sh
# Tạo bởi One All: áp dụng lại RAM ảo khi bật máy (chỉ khi đã từng bật RAM ảo trong One All)
[ -s "$APP_DIR/swap.cfg" ] && [ -f "$APP_DIR/scripts/swap.sh" ] && sh "$APP_DIR/scripts/swap.sh" boot >/dev/null 2>&1 &
exit 0
EOT
  chmod +x "$ST/02_oneall_swap.sh"; sync
  echo "Đã tạo System/starts/02_oneall_swap.sh."
  [ -s "$APP_DIR/swap.cfg" ] || echo "Chưa có swap.cfg: hãy bật một mức RAM ảo trong Cài đặt thì lệnh này mới có tác dụng."
  echo "Chỉ chạy nếu firmware của bạn thật sự chạy các file trong System/starts khi mở máy."
  ;;
autostart_off)
  rm -f "$SD/System/starts/02_oneall_swap.sh"; sync; echo "Đã xóa System/starts/02_oneall_swap.sh."
  ;;

fwdetect|fwcheck|fwfix|fwreport)
  # v1.6.0: nhận diện firmware + tự sửa cho khớp (scripts/fw.sh)
  case "$1" in fwdetect) c=detect;; fwcheck) c=check;; fwfix) c=fix;; *) c=report;; esac
  ONEALL_HOME="$APP_DIR" sh "$APP_DIR/scripts/fw.sh" "$c"
  ;;

probe)
  P="$APPS/ONE_ALL_WEB/scripts/engine_probe.sh"
  if [ -f "$P" ]; then sh "$P"; else echo "Chưa cài ONE_ALL_WEB (thiếu $P)."; echo "Kiến trúc: $(uname -m)"; grep -m2 -E 'MemTotal|MemAvail' /proc/meminfo; fi
  ;;
*)
  echo "Lệnh không hợp lệ: $1"; exit 2;;
esac
exit 0
