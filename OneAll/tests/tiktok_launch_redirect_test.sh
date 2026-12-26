#!/bin/sh
# Kiem thu v2.0.7b: TikTok_Cau2abc/launch.sh mac dinh mo TikTok Lite; giu userdata; quay ve bricktok.elf khi can.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/Relax/TikTokLite/TikTok_Cau2abc/launch.sh"
bad=0
ok(){ if [ "$2" = 1 ]; then echo "PASS $1"; else echo "FAIL $1"; bad=$((bad+1)); fi; }
mk(){ # $1 = thu muc tam: dung Apps/TikTok_Cau2abc (rieng) + Apps/OneAll/Relax/TikTokLite (gia) ; $2 = ma thoat cua Lite gia
 rm -rf "$1"; mkdir -p "$1/Apps/TikTok_Cau2abc/userdata" "$1/Apps/OneAll/Relax/TikTokLite"
 cp "$SRC" "$1/Apps/TikTok_Cau2abc/launch.sh"
 : > "$1/Apps/OneAll/Relax/TikTokLite/ui.py"
 printf '#!/bin/sh\necho lite >> "%s/lite_ran"\nexit %s\n' "$1" "$2" > "$1/Apps/OneAll/Relax/TikTokLite/launch.sh"
 echo "session" > "$1/Apps/TikTok_Cau2abc/userdata/keep.txt"
}
run(){ ( cd "$1/Apps/TikTok_Cau2abc" && timeout 60 sh ./launch.sh >/dev/null 2>&1 ); echo $?; }
# launch.sh tim Lite o /mnt/SDCARD/Apps/OneAll/...; ban sao dung "$PAK_DIR/../OneAll/..." nen khop thu muc Apps gia
T=$(mktemp -d)
mk "$T/a" 0; rc=$(run "$T/a")
ok "co Lite, Lite thoat 0 -> mo Lite, thoat 0" $([ -f "$T/a/lite_ran" ] && [ "$rc" = 0 ] && echo 1 || echo 0)
ok "userdata cu con nguyen (khong xoa/di chuyen)" $([ "$(cat "$T/a/Apps/TikTok_Cau2abc/userdata/keep.txt")" = session ] && echo 1 || echo 0)
ok "ghi log tiktok.log" $(grep -q "mo giao dien TikTok Lite" "$T/a/Apps/TikTok_Cau2abc/userdata/tiktok.log" && echo 1 || echo 0)
mk "$T/b" 1; rc=$(run "$T/b")
ok "Lite loi (ma 1) -> chay tiep giao dien goc" $(grep -q "chay giao dien BrickTok goc" "$T/b/Apps/TikTok_Cau2abc/userdata/tiktok.log" && echo 1 || echo 0)
mk "$T/c" 0; printf 'login\nreturn=/mnt/SDCARD/Apps/X\n' > "$T/c/Apps/TikTok_Cau2abc/userdata/start-action"; rc=$(run "$T/c")
ok "co start-action (do Lite goi) -> KHONG mo Lite lai (tranh vong lap)" $([ ! -f "$T/c/lite_ran" ] && echo 1 || echo 0)
mk "$T/d" 0; : > "$T/d/Apps/TikTok_Cau2abc/userdata/classic_ui"; rc=$(run "$T/d")
ok "userdata/classic_ui -> giao dien BrickTok goc, khong mo Lite" $([ ! -f "$T/d/lite_ran" ] && echo 1 || echo 0)
mk "$T/e" 0; rm -rf "$T/e/Apps/OneAll"; rc=$(run "$T/e")
ok "khong co TikTok Lite -> giao dien goc, khong loi" $([ ! -f "$T/e/lite_ran" ] && echo 1 || echo 0)
mk "$T/f" 0; ( cd "$T/f/Apps/TikTok_Cau2abc" && BT_CLASSIC=1 timeout 60 sh ./launch.sh >/dev/null 2>&1 )
ok "BT_CLASSIC=1 -> giao dien goc" $([ ! -f "$T/f/lite_ran" ] && echo 1 || echo 0)
rm -rf "$T"
echo "--- tiktok_launch_redirect_test: $bad loi"; [ "$bad" = 0 ]
