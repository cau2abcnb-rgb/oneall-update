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

###### 1. find python3 (own copy, tctmusic runtime, or anywhere under Apps/Tools) ######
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

fail() {
    say "LOI: $*"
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
export MPV_HOME="$STAGE"

###### 4. clean-up on exit ######
cleanup() {
    [ -n "$MPVPID" ]   && kill "$MPVPID"   2>/dev/null
    [ -n "$PROXYPID" ] && kill "$PROXYPID" 2>/dev/null
    stop_native 2>/dev/null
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
VOLIST="$(env $MPVENV "$MPV" --no-config --vo=help 2>&1)"
say "vo available: $(echo "$VOLIST" | tr '\n' ' ' | cut -c1-300)"
for v in sdl drm fbdev gpu; do
    echo "$VOLIST" | grep -q "^ *$v " && VOS="$VOS $v"
done
[ -n "$VOS" ] || VOS="sdl fbdev drm"
VO_ONE="$(echo $VOS | cut -d' ' -f1)"

###### 6a. core Native cua NXT Retro BrickTok (neu da cai): dang nhap that + feed ca nhan hoa ######
NDATA="$APPDIR/data/nxt"; NXT=""
for c in /mnt/SDCARD/Apps/NXT_Retro_BrickTok /mnt/SDCARD/Tools/NXT_Retro_BrickTok.pak; do
    [ -x "$c/bricktok-resolver" ] || [ -f "$c/bricktok-resolver" ] || continue
    [ -s "$c/bricktok-resolver.sha256" ] && NXT="$c" && break
done
nxt_env() {   # moi truong giong launch.sh cua NXT, nhung du lieu rieng trong data/nxt (khong dung vao userdata cua NXT)
    mkdir -p "$NDATA/native-core" "$NDATA/web-session" "$NDATA/web-health" 2>/dev/null
    CA=""
    for c in /mnt/SDCARD/.system/shared/ssl/ca-certificates.crt "$NXT/cacert.pem" /etc/ssl/certs/ca-certificates.crt; do
        [ -r "$c" ] && CA="$c" && break
    done
    [ -n "$CA" ] && export SSL_CERT_FILE="$CA" NX_CA_BUNDLE="$CA" CURL_CA_BUNDLE="$CA"
    export BT_ROM=stock BT_APP_DIR="$NXT" BT_DATA="$NDATA" BT_WEB_SESSION_DIR="$NDATA/web-session" BT_RES="$NXT/res"
    export BT_WEB_MANAGED=1 BT_AUTH_FAILED=0 GOMAXPROCS=2 GOMEMLIMIT=64MiB GOGC=80
}
nxt_valid() {   # hash phai khop de tranh chay nham file hong
    [ -n "$NXT" ] || return 1
    (cd "$NXT" && sha256sum -c ./bricktok-resolver.sha256 >/dev/null 2>&1) || return 1
}
nxt_login() {
    BTK="$("$SHIM/python3" "$APPDIR/weblogin.py" btk 2>/dev/null)"
    [ -n "$BTK" ] || { say "nxt_login: khong co Apps/BTK"; echo "nobtk" > "$RESULT"; return 1; }
    nxt_valid || { say "nxt_login: resolver hong/sai hash"; echo "runtime" > "$RESULT"; return 1; }
    nxt_env
    HLOG="$APPDIR/data/web-login.log"
    [ -f "$HLOG" ] && [ "$(wc -c < "$HLOG")" -gt 196608 ] && : > "$HLOG"
    chmod u+x "$NXT/bricktok-resolver" 2>/dev/null
    /bin/sh "$BTK/runtime-check.sh" web >> "$HLOG" 2>&1 || { say "nxt_login: runtime-check that bai"; echo "runtime" > "$RESULT"; return 1; }
    say "nxt_login: dang xuat phien cu roi dang nhap moi"
    ( cd "$NXT" && BT_RUNTIME_PREPARED=1 ./bricktok-resolver --native-warm logout >> "$LOG" 2>&1 )
    ( cd "$NXT" && BT_RUNTIME_PREPARED=1 ./bricktok-resolver --native-warm login >> "$LOG" 2>&1 )
    RC2=$?
    say "nxt_login: exit=$RC2"
    if [ "$RC2" -eq 0 ] && [ -s "$NDATA/native-core/session.json" ]; then
        "$SHIM/python3" "$APPDIR/weblogin.py" mark-native >> "$LOG" 2>&1
        echo "ok" > "$RESULT"
    else
        echo "nosession" > "$RESULT"
    fi
}
NCORE_PID=""
start_native() {   # resolver chay nen de phuc vu /feed; khong co/loi -> UI dung tikwm nhu cu
    unset TIKTOK_NATIVE_ENDPOINT
    [ -s "$NDATA/native-core/session.json" ] || return 0
    nxt_valid || { say "native: resolver sai hash - bo qua"; return 0; }
    nxt_env; chmod u+x "$NXT/bricktok-resolver" 2>/dev/null
    EP="$NDATA/tiktok.endpoint"; rm -f "$EP"
    ( cd "$NXT" && exec ./bricktok-resolver --endpoint-file "$EP" --cache-dir "$NDATA/tiktok-cache" >> "$LOG" 2>&1 ) & NCORE_PID=$!
    n=0; while [ ! -s "$EP" ] && [ "$n" -lt 80 ] && kill -0 "$NCORE_PID" 2>/dev/null; do sleep 0.1; n=$((n+1)); done
    if [ -s "$EP" ] && kill -0 "$NCORE_PID" 2>/dev/null; then
        TIKTOK_NATIVE_ENDPOINT="$(cat "$EP")"; export TIKTOK_NATIVE_ENDPOINT; say "native: endpoint san sang"
    else
        say "native: resolver khong khoi dong duoc"; stop_native
    fi
}
stop_native() {
    if [ -n "$NCORE_PID" ]; then kill "$NCORE_PID" 2>/dev/null; wait "$NCORE_PID" 2>/dev/null; NCORE_PID=""; fi
    unset TIKTOK_NATIVE_ENDPOINT
}

###### 6b. dang nhap bang trinh duyet that (WPE WebKit trong Apps/BTK) - UI thoat voi ma 7 de goi ham nay ######
RESULT="$APPDIR/data/login_result.txt"
web_login() {
    stop_native
    if nxt_valid; then nxt_login; return; fi          # duong da duoc xac nhan tren may that
    # BTK di kem trong goi One All: chep vao Apps/BTK neu may chua co hoac khac ban (lan dau mat vai phut)
    BTK="$("$SHIM/python3" "$APPDIR/weblogin.py" sync 2>>"$LOG")"
    if [ -z "$BTK" ]; then
        say "web_login: khong co Apps/BTK"; echo "nobtk" > "$RESULT"; return 1
    fi
    WL="$APPDIR/data/web-login"; HLOG="$APPDIR/data/web-login.log"
    # Moi lan dang nhap bat dau bang profile sach (ma QR moi, khong dinh tai khoan cu)
    rm -rf "$WL"; mkdir -p "$WL/data" "$WL/cache" "$WL/session" || { echo "mkdir" > "$RESULT"; return 1; }
    [ -f "$HLOG" ] && [ "$(wc -c < "$HLOG")" -gt 196608 ] && : > "$HLOG"
    say "web_login: BTK=$BTK"
    # Giai nen runtime WebKit (lan dau lau). Khong co heartbeat nen lam xong truoc khi cho.
    /bin/sh "$BTK/runtime-check.sh" web >> "$HLOG" 2>&1 || { say "web_login: runtime-check that bai"; echo "runtime" > "$RESULT"; return 1; }
    chmod u+x "$BTK/bin/bricktok-web" "$BTK/lib/ld-linux-aarch64.so.1" "$BTK/libexec/wpe-webkit-2.0/"* 2>/dev/null
    (
        export BT_WEB_SESSION_DIR="$WL/session"
        export XDG_DATA_HOME="$WL/data" XDG_CACHE_HOME="$WL/cache"
        export WPE_TSP_DEVICE=brickpro WPE_TSP_STATS=0 WPE_TSP_START_PAGE=home
        export WPE_TSP_HOME_URL="https://www.tiktok.com/login/qrcode?lang=vi-VN"
        export WPE_TSP_USER_AGENT=desktop WPE_TSP_SCALE=1.25 WPE_TSP_PAGE_MEMORY_LIMIT_MB=256 WPE_TSP_HISTORY_SIZE=1
        export WPE_TSP_DOWNLOAD_DIR="$WL/downloads" WPE_TSP_KEYBOARD_LAYOUTS=us
        export WPE_TSP_PLAY_YOUTUBE_IN_MPV=0 WPE_TSP_HW_VIDEO_DECODE=0 WPE_TSP_AD_BLOCK=0
        export WEBKIT_DISABLE_PSON=1 WEBKIT_DISABLE_WEB_PROCESS_CACHE=1
        export WEBKIT_SKIA_MSAA_SAMPLE_COUNT=0 WEBKIT_USE_SKIA_FOR_COMPOSITION=0 MALLOC_ARENA_MAX=2
        export WEBKIT_DMABUF_ION=0x1
        export SDL_RENDER_SCALE_QUALITY=linear SDL_RENDER_BATCHING=1
        export GST_PLUGIN_FEATURE_RANK=avdec_h264_cedar:NONE
        export GST_PLUGIN_SYSTEM_PATH="$BTK/lib/gstreamer-1.0" GST_PLUGIN_PATH= GST_REGISTRY_FORK=no
        export GST_REGISTRY="$WL/cache/gstreamer-registry.bin" GIO_MODULE_DIR="$BTK/lib/gio/modules"
        export XKB_CONFIG_ROOT="$BTK/share/xkb" XDG_DATA_DIRS="$BTK/share:/usr/local/share:/usr/share"
        export FONTCONFIG_FILE="$BTK/fonts.conf"
        # Tuy chon: bo do GPU cua NXT neu da cai (khong co thi dung mac dinh)
        PROBE=""
        for p in /mnt/SDCARD/Apps/NXT_Retro_BrickTok/bricktok-gpu-probe /mnt/SDCARD/Tools/NXT_Retro_BrickTok.pak/bricktok-gpu-probe; do
            [ -r "$p" ] && PROBE="$p" && break
        done
        . "$BTK/graphics-env.sh"
        btk_graphics_prepare "$BTK" "$PROBE" "$WL/graphics.log" ""
        exec "$BTK/lib/ld-linux-aarch64.so.1" --library-path "$BTK_GRAPHICS_LIBRARY_PATH" \
            "$BTK/bin/bricktok-web" "$WPE_TSP_HOME_URL" >/dev/null 2>>"$HLOG"
    ) &
    WPID=$!
    say "web_login: bricktok-web pid=$WPID"
    # Cho den khi (a) thay sessionid, (b) nguoi dung dong trinh duyet, (c) 10 phut
    T=0; OKLOGIN=0
    while kill -0 "$WPID" 2>/dev/null && [ "$T" -lt 300 ]; do
        sleep 2; T=$((T+1))
        if "$SHIM/python3" "$APPDIR/weblogin.py" check 2>/dev/null; then OKLOGIN=1; break; fi
    done
    if [ "$OKLOGIN" = 1 ]; then
        sleep 3                                  # cho WebKit ghi het cookie xuong dia
        kill -TERM "$WPID" 2>/dev/null
        n=0; while kill -0 "$WPID" 2>/dev/null && [ "$n" -lt 50 ]; do sleep 0.1; n=$((n+1)); done
    fi
    kill -KILL "$WPID" 2>/dev/null; wait "$WPID" 2>/dev/null
    # Doc cookie lan cuoi (ke ca khi nguoi dung tu thoat sau khi dang nhap)
    if "$SHIM/python3" "$APPDIR/weblogin.py" import >>"$LOG" 2>&1; then
        say "web_login: OK"; echo "ok" > "$RESULT"; rm -rf "$WL/cache"
    else
        say "web_login: khong co sessionid (t=${T}x2s)"; echo "nosession" > "$RESULT"
    fi
}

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
        sleep 1
        if ! kill -0 "$MPVPID" 2>/dev/null; then
            say "mpv vo=$vo died at start"; MPVPID=""; continue
        fi
        start_native
        T0=$(date +%s)
        "$SHIM/python3" "$APPDIR/ui.py" "$SOCK" >>"$LOG" 2>&1
        RC=$?
        DT=$(( $(date +%s) - T0 ))
        say "ui exit=$RC after ${DT}s (vo=$vo)"
        stop_native
        kill "$MPVPID" 2>/dev/null; wait "$MPVPID" 2>/dev/null; MPVPID=""
        [ "$RC" = 0 ] && break 2
        if [ "$RC" = 7 ]; then            # nguoi dung chon "Dang nhap TikTok": nhuong man hinh cho WebKit
            web_login
            GOOD="$vo"; STARTED=1; break
        fi
        if [ $DT -ge 8 ]; then GOOD="$vo"; STARTED=1; break; fi
    done
    if [ "$STARTED" = 1 ]; then FAST=0; else
        FAST=$((FAST+1))
        [ $FAST -ge 3 ] && fail "khong khoi dong duoc mpv/giao dien - xem $LOG"
    fi
    sleep 1
    [ "$(wc -c < "$LOG")" -gt 500000 ] && tail -c 100000 "$LOG" > "$LOG.tmp" && mv -f "$LOG.tmp" "$LOG"
done
exit 0
