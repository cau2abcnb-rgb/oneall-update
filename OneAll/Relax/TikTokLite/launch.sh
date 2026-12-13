#!/bin/sh
# TikTok By Cau2abc - Trimui Brick Pro - launcher for TrimUI Brick / Brick Pro (tg5040)
APPDIR="$(cd "$(dirname "$0")" && pwd)"
cd "$APPDIR" || exit 1
LOG="$APPDIR/tiktok.log"
DBG=/mnt/SDCARD/tiktok_debug.log
PORT=8808
SOCK=/tmp/tiktok_mpv.sock
M3U=/tmp/tiktok.m3u
SHIM=/tmp/tiktok_bin

: > "$LOG"
say() { echo "$*" >> "$LOG"; }
say "== start $(date) app=$APPDIR"

RUNTT="$APPDIR/../../runtime/tiktok"   # runtime rieng (TikTok_runtime.zip giai nen vao One All)
BASE_LD="/usr/trimui/lib:/usr/lib:/lib"
SYS_PATH="$PATH"
SYS_HOME="${HOME:-/}"   # HOME ban dau, tra lai cho BrickTok
mkdir -p "$APPDIR/data" 2>/dev/null

###### 0. v6.8: vua quay ve tu BrickTok (dang nhap) -> tien trinh trinh duyet/resolver cua BrickTok co the con chay
# va dang chiem man hinh/GPU/RAM => mpv khong hien video. Dung chung truoc khi mo mpv.
kill_stale_bricktok() {
    killed=""
    for p in /proc/[0-9]*; do
        pid="${p#/proc/}"
        [ "$pid" = "$$" ] && continue
        [ "$pid" = "$PPID" ] && continue
        cmd="$(tr '\0' ' ' < "$p/cmdline" 2>/dev/null)"
        case "$cmd" in
            *bricktok-resolver*|*bricktok.elf*|*bricktok-web*|*/Apps/BTK/*)
                kill "$pid" 2>/dev/null && killed="$killed $pid" ;;
        esac
    done
    if [ -n "$killed" ]; then
        sleep 0.4
        for pid in $killed; do kill -0 "$pid" 2>/dev/null && kill -9 "$pid" 2>/dev/null; done
        say "da dung tien trinh BrickTok con sot:$killed"
    fi
}
[ -n "$TT_RET_MARK" ] && kill_stale_bricktok

###### 0b. v6.8: nho ket qua tim python/mpv/vo (data/launch.cache) -> khoi dong nhanh hon (khong chay thu nhieu lan)
CACHE="$APPDIR/data/launch.cache"
FASTOK=0; C_PY=; C_PYHOME=; C_PYLD=; C_MPV=; C_MPVLD=; C_VO=
if [ -f "$CACHE" ]; then
    . "$CACHE" 2>/dev/null
    if [ -n "$C_PY" ] && [ -x "$C_PY" ] && [ -n "$C_MPV" ] && [ -f "$C_MPV" ]; then
        PY="$C_PY"; PYHOME="$C_PYHOME"; PYLD="$C_PYLD"; MPV="$C_MPV"; MPVLD="$C_MPVLD"; FASTOK=1
        say "launch.cache: dung python/mpv da nho (khoi dong nhanh)"
    fi
fi
save_cache() {
    [ -n "$PY" ] && [ -n "$MPV" ] || return 0
    printf "C_PY='%s'\nC_PYHOME='%s'\nC_PYLD='%s'\nC_MPV='%s'\nC_MPVLD='%s'\nC_VO='%s'\n" \
        "$PY" "$PYHOME" "$PYLD" "$MPV" "$MPVLD" "$C_VO" > "$CACHE" 2>/dev/null
}

###### 1. find python3 (own copy, tctmusic runtime, or anywhere under Apps/Tools) ######
if [ "$FASTOK" != 1 ]; then
PY=""; PYHOME=""; PYLD=""
try_py() {   # $1 = python executable
    [ -x "$1" ] || return 1
    d="$(dirname "$1")"; root="$(dirname "$d")"
    for ld in "$root/lib:$root/libs:$APPDIR/libs:$RUNTT/lib:/mnt/SDCARD/Apps/tctmusic/libs" ""; do
        if LD_LIBRARY_PATH="$ld:$BASE_LD" PYTHONHOME="$root" "$1" -c "import ssl,json,urllib.request,socket" >/dev/null 2>&1; then
            PY="$1"; PYHOME="$root"; PYLD="$ld"; return 0
        fi
        if LD_LIBRARY_PATH="$ld:$BASE_LD" "$1" -c "import ssl,json,urllib.request,socket" >/dev/null 2>&1; then
            PY="$1"; PYHOME=""; PYLD="$ld"; return 0
        fi
    done
    return 1
}
for c in "$APPDIR/bin/python3" "$RUNTT/bin/python3" /mnt/SDCARD/Apps/tctmusic/pyruntime/bin/python3 \
         /usr/bin/python3 /usr/local/bin/python3 /mnt/SDCARD/.system/tg5040/bin/python3 \
         /mnt/SDCARD/.system/bin/python3; do
    try_py "$c" && break
done
if [ -z "$PY" ]; then
    for c in $(find /mnt/SDCARD/Apps /mnt/SDCARD/Tools /mnt/SDCARD/.system /mnt/SDCARD/Data -maxdepth 5 \
               \( -name python3 -o -name python3.* \) -type f 2>/dev/null | head -n 20); do
        try_py "$c" && break
    done
fi
say "python=$PY home=$PYHOME ld=$PYLD"

###### 2. find mpv (try each candidate with --version) ######
MPV=""; MPVLD=""
try_mpv() {
    [ -x "$1" ] || [ -f "$1" ] || return 1
    d="$(dirname "$1")"; root="$(dirname "$d")"
    for ld in "$root/lib:$d/lib:$d" "$d" ""; do
        if LD_LIBRARY_PATH="$ld:$BASE_LD" "$1" --version >/dev/null 2>&1; then
            MPV="$1"; MPVLD="$ld"; return 0
        fi
        LASTERR="$(LD_LIBRARY_PATH="$ld:$BASE_LD" "$1" --version 2>&1 | head -n 2 | tr '\n' ' ')"
    done
    say "mpv thu that bai: $1 -> $LASTERR"
    return 1
}
for c in "$APPDIR/bin/mpv" /mnt/SDCARD/Apps/WPE/mpv/mpv /mnt/SDCARD/Apps/RomCloud/RomCloud/bin/mpv.real \
         /mnt/SDCARD/Apps/RomCloud/RomCloud/bin/mpv /usr/bin/mpv /usr/local/bin/mpv \
         /mnt/SDCARD/.system/tg5040/bin/mpv; do
    try_mpv "$c" && break
done
if [ -z "$MPV" ]; then
    for c in $(find /mnt/SDCARD -maxdepth 6 -type f \( -name 'mpv' -o -name 'mpv.real' -o -name 'mpv-*' \) 2>/dev/null | head -n 20); do
        try_mpv "$c" && break
    done
fi
say "mpv=$MPV ld=$MPVLD"
fi   # FASTOK

fail() {
    say "LOI: $*"
    rm -f "$CACHE"
    cp "$LOG" "$DBG" 2>/dev/null
    if [ -n "$MPV" ] && [ -f "$APPDIR/error.jpg" ]; then
        LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --no-config --vo="${VO_ONE:-fbdev}" --ao=null \
            --image-display-duration=6 --really-quiet "$APPDIR/error.jpg" >/dev/null 2>&1
    fi
    exit 1
}
[ -n "$PY" ]  || fail "khong tim thay python3 (can $APPDIR/bin/python3 hoac Apps/tctmusic/pyruntime)"
[ -n "$MPV" ] || fail "khong tim thay mpv chay duoc (dat mpv vao $APPDIR/bin/mpv)"

###### 3. python wrapper so mpv's lua can call plain "python3" ######
rm -rf "$SHIM"; mkdir -p "$SHIM"
cat > "$SHIM/python3" <<EOS
#!/bin/sh
export LD_LIBRARY_PATH="$PYLD:$BASE_LD"
${PYHOME:+export PYTHONHOME="$PYHOME"}
export TIKTOK_PROXY_PORT=$PORT
exec "$PY" "\$@"
EOS
chmod +x "$SHIM/python3"; ln -sf "$SHIM/python3" "$SHIM/python"
export PATH="$SHIM:$SYS_PATH"
export TIKTOK_PROXY_PORT=$PORT
export HOME="$APPDIR"

###### 3b. mpv config staging: keep only options this mpv build knows ######
STAGE=/tmp/tiktok_cfg
rm -rf "$STAGE"; mkdir -p "$STAGE"
STAGED="$APPDIR/data/mpv.staged.conf"
if [ "$FASTOK" = 1 ] && [ -s "$STAGED" ] && [ "$STAGED" -nt "$APPDIR/mpv.conf" ]; then
    cp "$STAGED" "$STAGE/mpv.conf"
else
LD_LIBRARY_PATH="$MPVLD:$BASE_LD" "$MPV" --no-config --list-options 2>/dev/null \
    | awk '{print $1}' | sed 's/^--//' > "$STAGE/.opts"
: > "$STAGE/mpv.conf"
while IFS= read -r line; do
    case "$line" in ""|"#"*) continue ;; esac
    key="${line%%=*}"; key="$(echo "$key" | tr -d ' ')"
    if grep -qx -- "$key" "$STAGE/.opts" 2>/dev/null; then
        echo "$line" >> "$STAGE/mpv.conf"
    else
        say "mpv option skipped (unsupported): $key"
    fi
done < "$APPDIR/mpv.conf"
[ -s "$STAGE/.opts" ] || cp "$APPDIR/mpv.conf" "$STAGE/mpv.conf"
[ -s "$STAGE/.opts" ] && cp "$STAGE/mpv.conf" "$STAGED" 2>/dev/null
fi
export MPV_HOME="$STAGE"

###### 4. clean-up on exit ######
cleanup() {
    [ -n "$MPVPID" ]   && kill "$MPVPID"   2>/dev/null
    [ -n "$PROXYPID" ] && kill "$PROXYPID" 2>/dev/null
    rm -f "$SOCK" /tmp/tt_ov*.bgra; rm -rf "$APPDIR/cache"
    cp "$LOG" "$DBG" 2>/dev/null
}
trap cleanup EXIT INT TERM

###### 4b. network: neu chua co mang thi bat WiFi o nen (khong chan), ui.py cho mang truoc khi tai ######
net_up() { awk 'NR>1 && $2=="00000000" {f=1} END{exit f?0:1}' /proc/net/route 2>/dev/null; }
if ! net_up; then
    # Khong cho: bat WiFi o nen de intro hien ngay. ui.py tu cho mang (api.wait_net) truoc khi tai video.
    say "chua co duong ra mang -> bat WiFi qua One All (chay nen)"
    for w in "$APPDIR/../../scripts/wifi.sh" "$APPDIR/../OneAll/scripts/wifi.sh" /mnt/SDCARD/Apps/OneAll/scripts/wifi.sh; do
        if [ -f "$w" ]; then sh "$w" on >>"$LOG" 2>&1 & break; fi
    done
fi

###### 5. relay proxy (http -> https for mpv), restarted automatically if it dies ######
supervise() {
    nm="$1"; shift
    (
        child=""
        trap '[ -n "$child" ] && kill "$child" 2>/dev/null; exit 0' TERM INT
        while :; do
            "$@" >>"$LOG" 2>&1 &
            child=$!
            wait "$child"
            echo "watchdog: $nm exited, restarting" >> "$LOG"
            sleep 1
        done
    ) &
}
export TIKTOK_M3U="$M3U" TIKTOK_CACHE="$APPDIR/cache" TIKTOK_LOG="$LOG"
rm -rf "$APPDIR/cache"; mkdir -p "$APPDIR/cache" "$APPDIR/data"
supervise proxy "$SHIM/python3" "$APPDIR/proxy.py" $PORT
PROXYPID=$!

###### 6. which video output works? ######
MPVENV="LD_LIBRARY_PATH=$MPVLD:$BASE_LD"
VOS=""
[ -f "$APPDIR/vo.txt" ] && VOS="$(cat "$APPDIR/vo.txt")"
if [ "$FASTOK" = 1 ] && [ -n "$C_VO" ]; then
    # v6.8: khong chay mpv --vo=help nua; thu vo da chay tot truoc, hong thi thu tiep cac vo con lai
    OUT=""
    for v in $VOS $C_VO sdl drm fbdev gpu; do case " $OUT " in *" $v "*) ;; *) OUT="$OUT $v" ;; esac; done
    VOS="$(echo $OUT)"
else
VOLIST="$(env $MPVENV "$MPV" --no-config --vo=help 2>&1)"
say "vo available: $(echo "$VOLIST" | tr '\n' ' ' | cut -c1-300)"
for v in sdl drm fbdev gpu; do
    echo "$VOLIST" | grep -q "^ *$v " && VOS="$VOS $v"
done
[ -n "$VOS" ] || VOS="sdl fbdev drm"
fi
VO_ONE="$(echo $VOS | cut -d' ' -f1)"

###### 7. run: mpv (idle window) + ui.py (intro, menus, gamepad). ui.py exit: 0 quit, 3 mpv died ######
GOOD=""; FAST=0; RUNS=0
while [ $RUNS -lt 100 ]; do
    RUNS=$((RUNS+1))
    LIST="$GOOD"; [ -n "$LIST" ] || LIST="$VOS"
    STARTED=0
    for vo in $LIST; do
        case "$vo" in
            gpu) VOARGS="--vo=gpu --gpu-context=drm" ;;
            *)   VOARGS="--vo=$vo" ;;
        esac
        say "mpv try vo=$vo (run $RUNS)"
        rm -f "$SOCK"
        env $MPVENV "$MPV" $VOARGS --ao=alsa --fs --idle=yes --force-window=yes \
            --input-ipc-server="$SOCK" --msg-level=all=error >>"$LOG" 2>&1 &
        MPVPID=$!
        n=0; while [ $n -lt 40 ] && [ ! -S "$SOCK" ] && kill -0 "$MPVPID" 2>/dev/null; do sleep 0.1; n=$((n+1)); done
        sleep 0.4
        if ! kill -0 "$MPVPID" 2>/dev/null; then
            say "mpv vo=$vo died at start"; MPVPID=""; continue
        fi
        T0=$(date +%s)
        "$SHIM/python3" "$APPDIR/ui.py" "$SOCK" >>"$LOG" 2>&1
        RC=$?
        DT=$(( $(date +%s) - T0 ))
        say "ui exit=$RC after ${DT}s (vo=$vo)"
        kill "$MPVPID" 2>/dev/null; wait "$MPVPID" 2>/dev/null; MPVPID=""
        [ $DT -ge 8 ] && [ "$C_VO" != "$vo" ] && { C_VO="$vo"; save_cache; }
        [ "$RC" = 0 ] && break 2
        if [ $DT -ge 8 ]; then GOOD="$vo"; STARTED=1; break; fi
    done
    if [ "$STARTED" = 1 ]; then FAST=0; else
        FAST=$((FAST+1))
        [ $FAST -ge 3 ] && fail "khong khoi dong duoc mpv/giao dien - xem $LOG"
    fi
    sleep 1
    [ "$(wc -c < "$LOG")" -gt 500000 ] && tail -c 100000 "$LOG" > "$LOG.tmp" && mv -f "$LOG.tmp" "$LOG"
done
# Chuyen app: neu giao dien ghi data/next_app (vd: mo BrickTok de dang nhap), chay app do roi thoat.
# v1.9.3: BrickTok chay nhu tien trinh CON (truoc day exec) de neu no chet giua chung (vd thoat ma 2) thi TikTok Lite
# duoc mo lai kem thong bao loi, thay vi roi thang ve One All khong ro ly do. Ma thoat + log: data/bricktok/tiktok.log.
NEXT_FILE="$APPDIR/data/next_app"
if [ -s "$NEXT_FILE" ]; then
    NEXT=$(head -n 1 "$NEXT_FILE" | tr -d '\r')
    rm -f "$NEXT_FILE"
    if [ -n "$NEXT" ] && [ -f "$NEXT/launch.sh" ]; then
        # BrickTok di kem (nam trong thu muc nay): luu du lieu/dang nhap vao data/bricktok de OTA giu lai
        BTD="$NEXT/userdata"
        case "$NEXT" in "$APPDIR"/*) mkdir -p "$APPDIR/data/bricktok" && BTD="$APPDIR/data/bricktok" && export BT_DATA_DIR="$BTD" ;; esac
        chmod u+x "$NEXT/bricktok.elf" "$NEXT/bricktok-resolver" "$NEXT/bricktok-gpu-probe" 2>/dev/null
        cleanup; trap - EXIT INT TERM   # don proxy/mpv truoc, tra RAM cho BrickTok (WebKit rat nang)
        TT_RET_MARK="$BTD/returned.$$"; export TT_RET_MARK
        rm -f "$TT_RET_MARK" 2>/dev/null
        BTLOG="$BTD/tiktok.log"
        printf 'tiktoklite: mo BrickTok %s (pid %s)\n' "$NEXT" "$$" >> "$BTLOG" 2>/dev/null
        T_BT0=$(date +%s)
        # v1.9.6: tra lai moi truong goc truoc khi mo BrickTok. Trinh duyet hien ma QR ke thua moi bien tu day,
        # nen khong de HOME/PATH/LD_LIBRARY_PATH/MPV_HOME cua TikTok Lite va One All lot sang.
        ( cd "$NEXT" || exit 2
          unset MPV_HOME TIKTOK_PROXY_PORT TIKTOK_M3U TIKTOK_CACHE TIKTOK_LOG PYTHONHOME
          HOME="$SYS_HOME" PATH="$SYS_PATH" LD_LIBRARY_PATH=/usr/trimui/lib
          export HOME PATH LD_LIBRARY_PATH
          exec sh ./launch.sh )
        BTRC=$?
        T_BT1=$(date +%s)
        printf 'tiktoklite: BrickTok thoat ma=%s sau %ss\n' "$BTRC" "$((T_BT1 - T_BT0))" >> "$BTLOG" 2>/dev/null
        if [ -f "$TT_RET_MARK" ]; then
            # BrickTok da tu quay ve TikTok Lite (ban long ben trong da chay xong) -> khong mo lai lan nua
            rm -f "$TT_RET_MARK" 2>/dev/null
            exit "$BTRC"
        fi
        if [ "$BTRC" != 0 ]; then
            # BrickTok chet giua chung: luu chan doan ra the nho de gui lai, bao loi, mo lai TikTok Lite
            { echo "== $(date) BrickTok thoat ma=$BTRC sau $((T_BT1 - T_BT0))s (NEXT=$NEXT)"
              tail -n 40 "$BTLOG" 2>/dev/null
              echo "-- BrickTok.txt"; tail -n 20 "$BTD/BrickTok.txt" 2>/dev/null
              echo "-- /tmp/bricktok_launch.log"; tail -n 10 /tmp/bricktok_launch.log 2>/dev/null; } > /mnt/SDCARD/bricktok_debug.log 2>&1
            printf 'fail:%s' "$BTRC" > "$BTD/login-result" 2>/dev/null
            unset SDL_VIDEODRIVER SDL_NOMOUSE GOMAXPROCS GOMEMLIMIT GOGC GODEBUG BT_ROM BT_APP_DIR BT_DATA BT_DATA_DIR BT_WEB_SESSION_DIR BT_RES BT_WEB_MANAGED BT_AUTH_FAILED BT_RUNTIME_PREPARED TT_RET_MARK
            umask 022
            cd "$APPDIR" && exec sh ./launch.sh
        fi
    fi
fi
exit 0
