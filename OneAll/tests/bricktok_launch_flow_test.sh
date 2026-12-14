#!/bin/sh
# v1.9.8: mo phong NXT_Retro_BrickTok/launch.sh voi core/GUI gia: login+then=open, login thuong, open, logout.
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"; T=$(mktemp -d); bad=0
mkdir -p "$T/pak" "$T/ret" "$T/data" "$T/btk"
python3 - "$ROOT/Relax/TikTokLite/NXT_Retro_BrickTok/launch.sh" "$T" <<'PY'
import sys; src,t=sys.argv[1:]
s=open(src,encoding='utf-8').read()
s=s.replace('BTK_RUNTIME=/mnt/SDCARD/Apps/BTK','BTK_RUNTIME='+t+'/btk').replace('/mnt/SDCARD/Videos/BrickTok',t+'/videos')
s=s.replace('case "$RETURN_DIR" in /mnt/SDCARD/Apps/*)','case "$RETURN_DIR" in '+t+'/*)')
s=s.replace('# v1.9.6: dang nhap that bai','run_native_gui(){ echo GUI >> "$DATA/gui.mark"; }\ncore_valid(){ return 0; }\nstart_core(){ :; }\n# v1.9.6: dang nhap that bai',1)
open(t+'/pak/launch.sh','w',encoding='utf-8').write(s)
PY
echo 23bb9363bd6a8a8fc6307f96e81f1498cafe345b8766f7c892a717eccdd3381f x > "$T/pak/bricktok-resolver.sha256"
# core gia: logout xoa phien; login theo $DATA/.mode: ok | fail | failonce (lan 1 that bai som, lan 2 thanh cong)
cat > "$T/pak/bricktok-resolver" <<'RS'
#!/bin/sh
D="$BT_DATA"
case "$2" in
 logout) rm -rf "$D/native-core/session.json" "$D/web-profile"; mkdir -p "$D/web-profile"; exit 0;;
 login) n=$(cat "$D/.n" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$D/.n"
   case "$(cat "$D/.mode")" in
    ok) echo '{"new":1}' > "$D/native-core/session.json"; exit 0;;
    failonce) if [ "$n" -ge 2 ]; then echo '{"new":1}' > "$D/native-core/session.json"; exit 0; fi; exit 10;;
    *) exit 10;;
   esac;;
esac
exit 0
RS
chmod +x "$T/pak/bricktok-resolver"
echo 'exit 0' > "$T/btk/runtime-check.sh"
printf '#!/bin/sh\necho RETURNED >> "%s/data/ret.mark"\n' "$T" > "$T/ret/launch.sh"
run(){ rm -f "$T"/data/*.mark "$T/data/tiktok.log" "$T/data/login-result" "$T/data/.n" "$T/data/session-restored"; mkdir -p "$T/data/native-core" "$T/data/web-profile/data" "$T/data/web-session"; printf "$1" > "$T/data/start-action"
  (cd "$T/pak" && BT_DATA_DIR="$T/data" TT_RET_MARK="$T/data/rm" timeout 20 sh ./launch.sh >/dev/null 2>&1)
  GUI=$(cat "$T/data/gui.mark" 2>/dev/null); RET=$(cat "$T/data/ret.mark" 2>/dev/null); RES=$(cat "$T/data/login-result" 2>/dev/null); }
chk(){ if [ "$2" = "$3" ]; then echo "PASS $1"; else echo "FAIL $1 (co '$3', can '$2')"; bad=$((bad+1)); fi; }
echo ok > "$T/data/.mode"
run "login\nreturn=$T/ret\nthen=open\n"; chk "login+then=open -> vao GUI, khong quay ve" "GUI|" "$GUI|$RET"
run "login\nreturn=$T/ret\n";            chk "login thuong -> quay ve, ket qua ok" "|RETURNED|ok" "$GUI|$RET|$RES"
run "open\n";                            chk "open -> chi vao GUI" "GUI|" "$GUI|$RET"
run "logout\nreturn=$T/ret\n";           chk "logout -> quay ve" "|RETURNED" "$GUI|$RET"
# --- v1.9.9: khong mat phien cu khi dang nhap lai that bai
seed(){ echo "$1" > "$T/data/.mode"; mkdir -p "$T/data/native-core" "$T/data/web-profile/data" "$T/data/web-session"
  echo '{"old":1}' > "$T/data/native-core/session.json"; echo cookie > "$T/data/web-profile/data/cookies"; rm -rf "$T/data/session-backup"; }
seed fail; run "login\nreturn=$T/ret\nthen=open\n"
chk "dang nhap lai THAT BAI -> giu phien cu" '{"old":1}|cookie|fail|1' "$(cat "$T/data/native-core/session.json")|$(cat "$T/data/web-profile/data/cookies" 2>/dev/null)|$RES|$([ -f "$T/data/session-restored" ] && echo 1)"
chk "that bai -> quay ve TikTok Lite, khong vao GUI" "|RETURNED" "$GUI|$RET"
chk "khong con thu muc sao luu" "" "$([ -d "$T/data/session-backup" ] && echo left)"
seed ok; run "login\nreturn=$T/ret\nthen=open\n"
chk "dang nhap lai THANH CONG -> phien moi, vao GUI" '{"new":1}|GUI|' "$(cat "$T/data/native-core/session.json")|$GUI|$RET"
chk "thanh cong -> xoa ban sao luu" "" "$([ -d "$T/data/session-backup" ] && echo left)"
seed failonce; run "login\nreturn=$T/ret\nthen=open\n"
chk "QR sap som lan 1 -> tu thu lai, thanh cong" '{"new":1}|GUI|2' "$(cat "$T/data/native-core/session.json")|$GUI|$(cat "$T/data/.n")"
# may tat giua luc dang nhap lai: con session-backup, khong co session.json -> lan mo sau tra phien cu ve
seed ok; mkdir -p "$T/data/session-backup"; cp -R "$T/data/native-core" "$T/data/web-profile" "$T/data/web-session" "$T/data/session-backup/"; : > "$T/data/session-backup/.complete"; rm -f "$T/data/native-core/session.json"
printf 'open\n' > "$T/data/start-action"; (cd "$T/pak" && BT_DATA_DIR="$T/data" timeout 20 sh ./launch.sh >/dev/null 2>&1)
chk "bi ngat giua chung -> lan mo sau tra phien cu" '{"old":1}' "$(cat "$T/data/native-core/session.json" 2>/dev/null)"
rm -rf "$T"; [ "$bad" = 0 ] && echo "TAT CA DAT" || exit 1
