#!/bin/sh
# One All: cai app trong Relax/ sang Apps/ va gan nhom "Thu gian".
# One All chi quet cac thu muc truc tiep trong Apps/, khong quet thu muc con ben trong chinh no.
APP_DIR="${ONEALL_HOME:-$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)}"
APPS="${ONEALL_APPS_ROOT:-/mnt/SDCARD/Apps}"
GROUP="Thư giãn"
META="$APP_DIR/meta.tsv"
[ -d "$APP_DIR/Relax" ] || exit 0
for src in "$APP_DIR"/Relax/*/; do
  [ -d "$src" ] || continue
  src="${src%/}"; id="$(basename "$src")"; dest="$APPS/$id"
  fresh=0
  if [ ! -d "$dest" ]; then
    mkdir -p "$dest" && cp -R "$src"/. "$dest"/ || { echo "relax: chep $id that bai"; continue; }
    fresh=1; echo "relax: da cai $id"
  elif [ "$(cat "$src/.relax_stamp" 2>/dev/null)" != "$(cat "$dest/.relax_stamp" 2>/dev/null)" ]; then
    # ban moi hon: cap nhat code, GIU NGUYEN data/ (thich, lich su, cai dat) va config.json/.oneall_hidden dang co
    for e in "$src"/* "$src"/.relax_stamp; do
      b="$(basename "$e")"
      case "$b" in data|config.json|config.json.oneall_hidden) continue ;; esac
      rm -rf "$dest/$b"; cp -R "$e" "$dest/$b"
    done
    [ -e "$dest/config.json" ] || [ -e "$dest/config.json.oneall_hidden" ] || \
      for c in config.json config.json.oneall_hidden; do [ -e "$src/$c" ] && cp "$src/$c" "$dest/$c"; done
    fresh=1; echo "relax: da cap nhat $id"
  fi
  chmod +x "$dest"/launch.sh "$dest"/bin/* 2>/dev/null
  # gan nhom: chi khi vua cai/cap nhat va app chua co nhom (khong de len nhom ban tu chon)
  if [ "$fresh" = 1 ]; then
    [ -f "$META" ] || printf '# One All: id\tyêu thích\tbảo vệ\tnhóm\tthứ tự\ttên hiển thị\n' > "$META"
    tmp="$META.tmp"
    awk -F'\t' -v OFS='\t' -v id="$id" -v g="$GROUP" '
      /^#/ {print; next}
      $1==id {found=1; for(i=NF+1;i<=6;i++)$i=""; if($4=="")$4=g; print; next}
      {print}
      END{ if(!found) print id,"0","0",g,"","" }' "$META" > "$tmp" && mv -f "$tmp" "$META"
  fi
done
exit 0
