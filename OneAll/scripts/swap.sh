#!/bin/sh
# One All - quản lý RAM ảo (ZRAM / swap) cho TrimUI Brick (Stock OS)
# Dùng:  swap.sh apply <MB> | disable | boot | status
# Chỉ đụng vào swap do One All tạo (zram0 + oneall_swap.bin). Không dùng swapoff -a.
APP="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
CFG="$APP/swap.cfg"
LOG="$APP/swap.log"
RESULT="$APP/swap.result"
MIN_MB=64
MAX_MB=2048
SWAPPINESS=30

say() { echo "[$(date +%T 2>/dev/null)] $*" >> "$LOG"; }
fin() { echo "$*" > "$RESULT"; say "KET QUA: $*"; }
trim_log() { [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 100000 ] && : > "$LOG"; }

MEM_MB=$(awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo 2>/dev/null)
[ -n "$MEM_MB" ] || MEM_MB=1024

ours_files() { echo "/mnt/UDISK/oneall_swap.bin /mnt/SDCARD/.oneall/oneall_swap.bin"; }

# Có swap nào KHÔNG phải của One All đang bật không? (vd. TCT ZRAM)
foreign_swap() {
    awk 'NR>1 {print $1}' /proc/swaps 2>/dev/null | while read -r f; do
        case "$f" in /dev/zram0|*/oneall_swap.bin) ;; *) echo "$f";; esac
    done | head -n 1
}
ours_active() {
    awk 'NR>1 {print $1}' /proc/swaps 2>/dev/null | grep -Eq '^/dev/zram0$|/oneall_swap\.bin$'
}
active_mb() {
    awk 'NR>1 && ($1=="/dev/zram0" || $1 ~ /oneall_swap\.bin$/) {s+=$3} END {print int(s/1024)}' /proc/swaps 2>/dev/null
}

disable_ours() {
    for f in /dev/zram0 $(ours_files); do
        if grep -q "^$f " /proc/swaps 2>/dev/null; then
            say "swapoff $f"
            swapoff "$f" 2>>"$LOG" || { fin "Lỗi: không tắt được swap $f (RAM đang đầy?)"; return 1; }
        fi
    done
    [ -w /sys/block/zram0/reset ] && echo 1 > /sys/block/zram0/reset 2>/dev/null
    for f in $(ours_files); do [ -f "$f" ] && rm -f "$f"; done
    return 0
}

free_mb() { df -Pm "$1" 2>/dev/null | awk 'NR==2 {print $4}'; }

try_zram() {
    MB="$1"
    [ -e /sys/block/zram0 ] || modprobe zram 2>>"$LOG"
    [ -w /sys/block/zram0/disksize ] || return 1
    [ -b /dev/zram0 ] || return 1
    ZMB="$MB"; [ "$ZMB" -gt "$MEM_MB" ] && ZMB="$MEM_MB"
    echo 1 > /sys/block/zram0/reset 2>/dev/null
    if [ -w /sys/block/zram0/comp_algorithm ] && grep -q lz4 /sys/block/zram0/comp_algorithm 2>/dev/null; then
        echo lz4 > /sys/block/zram0/comp_algorithm 2>/dev/null
    fi
    echo "${ZMB}M" > /sys/block/zram0/disksize 2>>"$LOG" || return 1
    # Giới hạn RAM thật mà zram được chiếm (~40%) để không tự gây hết RAM.
    [ -w /sys/block/zram0/mem_limit ] && echo "$((MEM_MB * 40 / 100))M" > /sys/block/zram0/mem_limit 2>/dev/null
    mkswap /dev/zram0 >>"$LOG" 2>&1 || return 1
    swapon -p 100 /dev/zram0 >>"$LOG" 2>&1 || { echo 1 > /sys/block/zram0/reset 2>/dev/null; return 1; }
    BACKEND="ZRAM"; ACT_MB="$ZMB"
    return 0
}

try_file() {
    MB="$1"
    for dir in /mnt/UDISK /mnt/SDCARD/.oneall; do
        case "$dir" in /mnt/SDCARD/*) mkdir -p "$dir" 2>/dev/null;; esac
        [ -d "$dir" ] && [ -w "$dir" ] || continue
        AV="$(free_mb "$dir")"; [ -n "$AV" ] || continue
        NEED=$((MB + 256))
        if [ "$AV" -lt "$NEED" ]; then say "$dir: con $AV MB, can $NEED MB -> bo qua"; continue; fi
        F="$dir/oneall_swap.bin"
        say "tao $F ${MB}MB"
        rm -f "$F"
        dd if=/dev/zero of="$F" bs=1M count="$MB" >>"$LOG" 2>&1 || { rm -f "$F"; continue; }
        chmod 600 "$F" 2>/dev/null
        mkswap "$F" >>"$LOG" 2>&1 || { rm -f "$F"; continue; }
        if swapon -p 10 "$F" >>"$LOG" 2>&1 || swapon "$F" >>"$LOG" 2>&1; then
            case "$dir" in /mnt/UDISK) BACKEND="eMMC";; *) BACKEND="SD";; esac
            ACT_MB="$MB"; return 0
        fi
        say "swapon that bai tren $dir (he thong file khong ho tro?)"; rm -f "$F"
    done
    return 1
}

apply() {
    MB="$(echo "$1" | tr -cd '0-9')"
    if [ -z "$MB" ] || [ "$MB" -lt "$MIN_MB" ] || [ "$MB" -gt "$MAX_MB" ]; then fin "Lỗi: dung lượng phải từ $MIN_MB đến $MAX_MB MB"; return 1; fi
    [ "$(id -u)" = 0 ] || { fin "Lỗi: cần quyền root để bật swap"; return 1; }
    OTHER="$(foreign_swap)"
    if [ -n "$OTHER" ]; then fin "Lỗi: đang có swap khác ($OTHER). Hãy tắt nó trước (vd. TCT ZRAM)"; return 1; fi
    if ours_active && [ "$(active_mb)" = "$MB" ]; then fin "Đã bật sẵn ${MB} MB"; echo "$MB" > "$CFG"; return 0; fi
    disable_ours || return 1
    BACKEND=""; ACT_MB=0
    if try_zram "$MB"; then :; elif try_file "$MB"; then :; else
        fin "Lỗi: không bật được RAM ảo (không có zram, thiếu chỗ hoặc không hỗ trợ swapfile)"; return 1
    fi
    [ -w /proc/sys/vm/swappiness ] && echo "$SWAPPINESS" > /proc/sys/vm/swappiness 2>/dev/null
    echo "$MB" > "$CFG"
    fin "Đã bật RAM ảo $BACKEND ${ACT_MB} MB (yêu cầu ${MB} MB)"
    return 0
}

trim_log
case "$1" in
    apply) say "== apply $2"; apply "$2" ;;
    disable) say "== disable"; if disable_ours; then rm -f "$CFG"; fin "Đã tắt RAM ảo"; fi ;;
    boot)
        SIZE="$(cat "$CFG" 2>/dev/null | tr -cd '0-9')"
        [ -n "$SIZE" ] && [ "$SIZE" != "0" ] || exit 0
        ours_active && exit 0
        say "== boot apply $SIZE"; apply "$SIZE" ;;
    status)
        echo "ACTIVE_MB=$(active_mb)"; echo "CONFIG_MB=$(cat "$CFG" 2>/dev/null | tr -cd '0-9')"
        echo "FOREIGN=$(foreign_swap)"; echo "MEM_MB=$MEM_MB" ;;
    *) echo "Usage: $0 {apply <MB>|disable|boot|status}"; exit 1 ;;
esac
