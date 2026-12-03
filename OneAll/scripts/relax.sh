#!/bin/sh
# One All v1.4.2: TikTok (Relax/TikTokLite) chạy thẳng từ tab "Thư giãn" của One All, KHÔNG chép sang Apps/ và không còn nhóm "Thư giãn".
# Script này chỉ dọn bản cũ từ v1.3.x/v1.4.1, chạy 1 lần (đánh dấu bằng file .relax_migrated):
#   1) chép data/ (đã thích, lịch sử, cài đặt) từ Apps/TikTokLite cũ sang Relax/TikTokLite/data nếu chưa có
#   2) xóa bản TikTokLite cũ do One All tự cài trong Apps/ (nhận biết bằng file .relax_stamp) để không bị trùng
#   3) gỡ nhóm "Thư giãn" khỏi meta.tsv
APP_DIR="${ONEALL_HOME:-$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)}"
APPS="${ONEALL_APPS_ROOT:-/mnt/SDCARD/Apps}"
MARK="$APP_DIR/.relax_migrated"
[ -f "$MARK" ] && exit 0
OLD="$APPS/TikTokLite"; NEW="$APP_DIR/Relax/TikTokLite"
if [ -d "$NEW" ] && [ -d "$OLD" ] && [ -f "$OLD/.relax_stamp" ] && [ "$(CDPATH= cd -- "$OLD" && pwd)" != "$(CDPATH= cd -- "$NEW" && pwd)" ]; then
  mkdir -p "$NEW/data"
  if [ -d "$OLD/data" ]; then
    for f in "$OLD/data"/* "$OLD/data"/.[!.]*; do
      [ -e "$f" ] || continue; b=$(basename "$f")
      [ -e "$NEW/data/$b" ] && [ "$b" != settings.json ] && continue
      cp -a "$f" "$NEW/data/$b" 2>/dev/null
    done
  fi
  rm -rf "$OLD" && echo "relax: da chuyen TikTok vao tab Thu gian, go ban cu o Apps/TikTokLite"
fi
META="$APP_DIR/meta.tsv"
if [ -f "$META" ] && grep -q "$(printf '\t')Thư giãn$(printf '\t')" "$META" 2>/dev/null; then
  awk -F'\t' -v OFS='\t' '/^#/ {print; next} $1=="TikTokLite" {next} $4=="Thư giãn" {$4=""} {print}' "$META" > "$META.tmp" && mv -f "$META.tmp" "$META"
fi
: > "$MARK" 2>/dev/null
exit 0
