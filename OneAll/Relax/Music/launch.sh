#!/bin/sh
# Nghe nhac (nhac trong the + nhac Viet moi nhat) - One All, TrimUI Brick / Brick Pro (tg5040).
# Dung chung runtime (python3, mpv, pygame) cua Relax/GiaiTri; relay va module nguon nhac lay tu GiaiTri.
# Neu chua co runtime thi dung Relax/TikTokLite lam du phong.
APPDIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APPDIR" || exit 1
TT="$APPDIR"
RUN="$APPDIR/../../runtime/giaitri"   # runtime rieng (GiaiTri_runtime.zip giai nen vao One All)
RT="$APPDIR/../TikTokLite"   # du phong cuoi: runtime cua TikTok
MODE="${1:-app}"      # app = mo giao dien Nghe nhac | bg = dich vu nen (khong giao dien, nhac van chay khi thoat app) | stop = dung dich vu nen
LOG="$APPDIR/music.log"
[ "$MODE" = bg ] && LOG="$APPDIR/music_bg.log"
DBG=/mnt/SDCARD/music_debug.log
PIDF="$APPDIR/data/player.pid"
PORT=8810
SOCK=/tmp/music_mpv.sock
SHIM=/tmp/music_bin

# Tien trinh dang giu mpv (giao dien hoac dich vu nen) con song khong? Chi tin pid neu dung la ui.py cua Nghe nhac.
player_alive() {
    [ -f "$PIDF" ] || return 1
    P="$(cat "$PIDF" 2>/dev/null)"
    case "$P" in ""|*[!0-9]*) return 1 ;; esac
    kill -0 "$P" 2>/dev/null || return 1
    tr '\0' ' ' < "/proc/$P/cmdline" 2>/dev/null | grep -q 'ui.py' || return 1
    return 0
}
# Yeu cau tien trinh cu thoat (no tu luu bai + vi tri vao data/last.json), doi toi da ~5 giay.
stop_player() {
    player_alive || return 0
    kill -TERM "$P" 2>/dev/null
    n=0; while [ $n -lt 50 ] && { kill -0 "$P" 2>/dev/null || [ -S "$SOCK" ]; }; do sleep 0.1; n=$((n+1)); done
    kill -0 "$P" 2>/dev/null && kill -KILL "$P" 2>/dev/null
    return 0
}
if [ "$MODE" = stop ]; then stop_player; exit 0; fi
rm -f "$APPDIR/data/handover"
LK=/tmp/music_bg.pid     # khoa: chi 1 dich vu nen (bam A hai lan van chi bat mot)
if [ "$MODE" = bg ]; then
    if [ -f "$LK" ] && kill -0 "$(cat "$LK" 2>/dev/null)" 2>/dev/null; then exit 0; fi
    echo $$ > "$LK"
fi
if [ "$MODE" = app ] && player_alive; then   # dang co nhac chay nen: tiep quan, phat tiep ngay trong app
    stop_player
    export MUSIC_RESUME=1
fi

: > "$LOG"
say() { echo "$*" >> "$LOG"; }
say "== start $(date) app=$APPDIR"
BASE_LD="/usr/trimui/lib:/usr/lib:/lib"
SYS_PATH="$PATH"

###### 1. python3 ######
PY=""; PYHOME=""; PYLD=""
try_py() {
    [ -x "$1" ] || return 1
    d="$(dirname "$1")"; root="$(dirname "$d")"
    for ld in "$root/lib:$root/libs:$TT/libs:$RUN/lib:$RUN/libs:$RT/lib:$RT/libs:/mnt/SDCARD/Apps/tctmusic/libs" ""; do
        if LD_LIBRARY_PATH="$ld:$BASE_LD" PYTHONHOME="$root" "$1" -c "import ssl,json,urllib.request,socket" >/dev/null 2>&1; then
            PY="$1"; PYHOME="$root"; PYLD="$ld"; return 0
        fi
        if LD_LIBRARY_PATH="$ld:$BASE_LD" "$1" -c "import ssl,json,urllib.request,socket" >/dev/null 2>&1; then
            PY="$1"; PYHOME=""; PYLD="$ld"; return 0
        fi
    done
    return 1
}
for c in "$TT/bin/python3" "$RUN/bin/python3" "$RT/bin/python3" /mnt/SDCARD/Apps/tctmusic/pyruntime/bin/python3 /usr/bin/python3 /usr/local/bin/python3 \
         /mnt/SDCARD/.system/tg5040/bin/python3 /mnt/SDCARD/.system/bin/python3; do
    try_py "$c" && break
done
say "python=$PY home=$PYHOME ld=$PYLD"

###### 2. mpv ######
MPV=""; MPVLD=""
try_mpv() {
    [ -x "$1" ] || [ -f "$1" ] || return 1
    d="$(dirname "$1")"; root="$(dirname "$d")"
    for ld in "$root/lib:$d/lib:$d" "$d" ""; do
        if LD_LIBRARY_PATH="$ld:$BASE_LD" "$1" --version >/dev/null 2>&1; then
            MPV="$1"; MPVLD="$ld"; return 0
        fi
    done
    return 1
}
for c in "$TT/bin/mpv" "$RUN/bin/mpv" "$RT/bin/mpv" /mnt/SDCARD/Apps/WPE/mpv/mpv /mnt/SDCARD/Apps/RomCloud/RomCloud/bin/mpv.real \
         /mnt/SDCARD/Apps/RomCloud/RomCloud/bin/mpv /usr/bin/mpv /usr/local/bin/mpv /mnt/SDCARD/.system/tg5040/bin/mpv; do
    try_mpv "$c" && break
done
say "mpv=$MPV ld=$MPVLD"

fail() {
    say "LOI: $*"
    cp "$LOG" "$DBG" 2>/dev/null
    if [ -n "$MPV" ] && [ -f "$APPDIR/../GiaiTri/error.jpg" ]; then
        LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --no-config --vo="${VO_ONE:-fbdev}" --ao=null \
            --image-display-duration=6 --really-quiet "$APPDIR/../GiaiTri/error.jpg" >/dev/null 2>&1
    fi
    exit 1
}
[ -f "$TT/ui.py" ] || fail "thieu file ui.py cua Nghe nhac"
[ -x "$RUN/bin/mpv" ] || [ -x "$TT/bin/mpv" ] || [ -d "$RT" ] || fail "thieu runtime (giai nen GiaiTri_runtime.zip vao thu muc One All)"
[ -n "$PY" ]  || fail "khong tim thay python3"
[ -n "$MPV" ] || fail "khong tim thay mpv chay duoc"

###### 3. python wrapper ######
rm -rf "$SHIM"; mkdir -p "$SHIM"
cat > "$SHIM/python3" <<EOS
#!/bin/sh
export LD_LIBRARY_PATH="$PYLD:$BASE_LD"
${PYHOME:+export PYTHONHOME="$PYHOME"}
exec "$PY" "\$@"
EOS
chmod +x "$SHIM/python3"
export PATH="$SHIM:$SYS_PATH"
export HOME="$APPDIR"
export MUSIC_PORT="$PORT" MUSIC_LOG="$LOG"
mkdir -p "$APPDIR/data" 2>/dev/null

###### 3b. mpv.conf: chi giu cac tuy chon ban mpv nay hieu ######
STAGE=/tmp/music_cfg
rm -rf "$STAGE"; mkdir -p "$STAGE"
LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --no-config --list-options 2>/dev/null | awk '{print $1}' | sed 's/^--//' > "$STAGE/.opts"
: > "$STAGE/mpv.conf"
while IFS= read -r line; do
    case "$line" in ""|"#"*) continue ;; esac
    key="${line%%=*}"; key="$(echo "$key" | tr -d ' ')"
    if grep -qx -- "$key" "$STAGE/.opts" 2>/dev/null; then echo "$line" >> "$STAGE/mpv.conf"; else say "mpv option skipped: $key"; fi
done < "$APPDIR/mpv.conf"
[ -s "$STAGE/.opts" ] || cp "$APPDIR/mpv.conf" "$STAGE/mpv.conf"
export MPV_HOME="$STAGE"

###### 4. don dep ######
cleanup() {
    [ -n "$MPVPID" ]   && { kill "$MPVPID" 2>/dev/null; wait "$MPVPID" 2>/dev/null; }
    [ -n "$RELAYPID" ] && kill "$RELAYPID" 2>/dev/null
    [ "$MODE" = bg ] && rm -f "$LK"
    rm -f "$SOCK" /tmp/music_ov*.bgra
    [ "$MODE" = app ] && cp "$LOG" "$DBG" 2>/dev/null
    # v2.0.6: nguoi dung chon "Spotify" -> ui.py ghi data/open_other (duong dan launch.sh cua Cau2abc Music). Mo sau khi don dep xong.
    OTHER=""
    if [ "$MODE" = app ] && [ -f "$APPDIR/data/open_other" ]; then
        OTHER="$(head -n 1 "$APPDIR/data/open_other" 2>/dev/null)"
        rm -f "$APPDIR/data/open_other" "$APPDIR/data/handover"
        case "$OTHER" in */launch.sh) [ -f "$OTHER" ] || OTHER="" ;; *) OTHER="" ;; esac
    fi
    # Thoat app khi nhac dang phat: ui.py de lai data/handover -> bat dich vu nen phat tiep dung bai/vi tri, Dashboard van thay thẻ nhac.
    if [ "$MODE" = app ] && [ -f "$APPDIR/data/handover" ]; then
        rm -f "$APPDIR/data/handover"
        if command -v setsid >/dev/null 2>&1; then
            MUSIC_AUTOPLAY=0 setsid sh "$APPDIR/launch.sh" bg </dev/null >/dev/null 2>&1 &
        else
            MUSIC_AUTOPLAY=0 nohup sh "$APPDIR/launch.sh" bg </dev/null >/dev/null 2>&1 &
        fi
    fi
    if [ -n "$OTHER" ]; then
        say "mo ung dung khac: $OTHER"
        ( cd "$(dirname "$OTHER")" && sh "$OTHER" ) >>"$LOG" 2>&1
    fi
}
trap cleanup EXIT INT TERM

###### 4b. mang: neu chua co thi nho One All bat WiFi (toi da ~30s) ######
net_up() { awk 'NR>1 && $2=="00000000" {f=1} END{exit f?0:1}' /proc/net/route 2>/dev/null; }
if [ "$MODE" = app ] && ! net_up; then
    say "chua co mang -> thu bat WiFi qua One All"
    for w in "$APPDIR/../../scripts/wifi.sh" /mnt/SDCARD/Apps/ONE_ALL/scripts/wifi.sh /mnt/SDCARD/Apps/OneAll/scripts/wifi.sh; do
        if [ -f "$w" ]; then
            sh "$w" on >>"$LOG" 2>&1 &
            WP=$!; n=0
            while kill -0 "$WP" 2>/dev/null && [ $n -lt 30 ]; do sleep 1; n=$((n+1)); done
            kill -0 "$WP" 2>/dev/null && kill "$WP" 2>/dev/null
            m=0; while [ $m -lt 5 ] && ! net_up; do sleep 1; m=$((m+1)); done
            say "wifi: $(net_up && echo co mang || echo van chua co mang)"
            break
        fi
    done
fi

###### 5. relay http -> https cho mpv ######
(
    child=""
    trap '[ -n "$child" ] && kill "$child" 2>/dev/null; exit 0' TERM INT
    while :; do
        "$SHIM/python3" "$APPDIR/../GiaiTri/relay.py" "$PORT" >>"$LOG" 2>&1 &
        child=$!
        wait "$child"
        echo "watchdog: relay thoat, chay lai" >> "$LOG"
        sleep 1
    done
) &
RELAYPID=$!

###### 5b. dich vu nen: mpv khong cua so + ui.py --daemon (khong giao dien) ######
if [ "$MODE" = bg ]; then
    rm -f "$SOCK"
    env LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --vo=null --ao=alsa --idle=yes --force-window=no \
        --input-ipc-server="$SOCK" --msg-level=all=error >>"$LOG" 2>&1 &
    MPVPID=$!
    n=0; while [ $n -lt 40 ] && [ ! -S "$SOCK" ] && kill -0 "$MPVPID" 2>/dev/null; do sleep 0.1; n=$((n+1)); done
    kill -0 "$MPVPID" 2>/dev/null || { say "LOI: mpv nen khong chay"; MPVPID=""; exit 1; }
    "$SHIM/python3" "$APPDIR/ui.py" --daemon "$SOCK" >>"$LOG" 2>&1
    say "dich vu nen thoat=$?"
    exit 0
fi

###### 6. chon vo (xuat hinh) ######
VOS=""
[ -f "$APPDIR/vo.txt" ] && VOS="$(cat "$APPDIR/vo.txt")"
[ -f "$TT/vo.txt" ] && [ -z "$VOS" ] && VOS="$(cat "$TT/vo.txt")"
VOLIST="$(env LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --no-config --vo=help 2>&1)"
for v in sdl drm fbdev gpu; do
    echo "$VOLIST" | grep -q "^ *$v " && VOS="$VOS $v"
done
[ -n "$VOS" ] || VOS="sdl fbdev drm"
VO_ONE="$(echo $VOS | cut -d' ' -f1)"

###### 7. chay: mpv (cua so cho) + ui.py. ui.py thoat 0 = nguoi dung thoat, 3 = mpv chet ######
GOOD=""; FAST=0; RUNS=0
while [ $RUNS -lt 50 ]; do
    RUNS=$((RUNS+1))
    LIST="$GOOD"; [ -n "$LIST" ] || LIST="$VOS"
    STARTED=0
    for vo in $LIST; do
        case "$vo" in
            gpu) VOARGS="--vo=gpu --gpu-context=drm" ;;
            *)   VOARGS="--vo=$vo" ;;
        esac
        say "mpv thu vo=$vo (lan $RUNS)"
        rm -f "$SOCK"
        env LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" $VOARGS --ao=alsa --fs --idle=yes --force-window=yes \
            --input-ipc-server="$SOCK" --msg-level=all=error >>"$LOG" 2>&1 &
        MPVPID=$!
        n=0; while [ $n -lt 40 ] && [ ! -S "$SOCK" ] && kill -0 "$MPVPID" 2>/dev/null; do sleep 0.1; n=$((n+1)); done
        sleep 1
        if ! kill -0 "$MPVPID" 2>/dev/null; then say "mpv vo=$vo chet luc khoi dong"; MPVPID=""; continue; fi
        T0=$(date +%s)
        "$SHIM/python3" "$APPDIR/ui.py" "$SOCK" >>"$LOG" 2>&1
        RC=$?
        DT=$(( $(date +%s) - T0 ))
        say "ui thoat=$RC sau ${DT}s (vo=$vo)"
        kill "$MPVPID" 2>/dev/null; wait "$MPVPID" 2>/dev/null; MPVPID=""
        [ "$RC" = 0 ] && break 2
        if [ $DT -ge 8 ]; then GOOD="$vo"; STARTED=1; break; fi
    done
    if [ "$STARTED" = 1 ]; then FAST=0; else
        FAST=$((FAST+1))
        [ $FAST -ge 3 ] && fail "khong khoi dong duoc mpv/giao dien - xem $LOG"
    fi
    sleep 1
    [ "$(wc -c < "$LOG")" -gt 400000 ] && tail -c 80000 "$LOG" > "$LOG.tmp" && mv -f "$LOG.tmp" "$LOG"
done
exit 0
