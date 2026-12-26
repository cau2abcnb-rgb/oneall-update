#!/bin/sh
# Kiểm thử chọn con vật Chim / Phượng / Rồng (v2.0.7).  Chạy từ máy tính, thư mục OneAll/:   sh tests/skin_test.sh
# Cần: python3 + Pillow, g++/gcc; phần 2 cần thêm libsdl2-dev (không có thì bỏ qua phần 2).
#   1. Bộ ảnh biểu cảm assets/bird/{bird,phuong,rong}_{happy,blink,sad,bored,think,talk}.png
#   2. App: Cài đặt > Con vật bay ở menu máy (gọi đúng mã One All, SDL "dummy"), đổi tức thì, tên mặc định, dự phòng khi thiếu ảnh
#   3. chimbay thật (dịch cho máy tính, ghi vào màn hình giả): đọc skin / skin.default / file hỏng / thiếu ảnh
cd "$(dirname "$0")/.." || exit 2
T=$(mktemp -d /tmp/oneall_skin_XXXXXX); trap 'rm -rf "$T"' EXIT
FAIL=0
HAVE_PIL=$(python3 -c "import PIL" 2>/dev/null && echo 1)   # không có Pillow (vd máy CI tối giản) thì bỏ qua phần cần ảnh, không báo lỗi
ok(){ echo "  ok   $1"; }
bad(){ echo "  LỖI  $1"; FAIL=$((FAIL+1)); }

echo "== 1. Ảnh biểu cảm (18 ảnh)"
[ -n "$HAVE_PIL" ] || echo "  bỏ qua (cần Pillow)"
[ -z "$HAVE_PIL" ] || python3 - <<'PY' || FAIL=$((FAIL+1))
import os, struct, sys
from PIL import Image, ImageChops
bad = 0
def rawimg(name):
    d = open("chimbay/" + name, "rb").read(); w, h = struct.unpack("<II", d[:8])
    return Image.frombytes("RGBA", (w, h), d[8:], "raw", "BGRA")
moods = ["happy", "blink", "sad", "bored", "think", "talk"]
for skin in ("bird", "phuong", "rong"):
    base = None
    for m in moods:
        p = f"assets/bird/{skin}_{m}.png"
        if not os.path.exists(p): print("  LỖI  thiếu", p); bad += 1; continue
        im = Image.open(p).convert("RGBA")
        if im.size != (161, 128): print("  LỖI  sai cỡ", p, im.size); bad += 1; continue
        if im.getchannel("A").getextrema()[1] < 250: print("  LỖI  ảnh trống", p); bad += 1
        if m == "happy": base = im
        elif skin != "bird":
            diff = ImageChops.difference(base, im).convert("RGB").getbbox()
            n = ImageChops.difference(base, im).convert("L").point(lambda v: 255 if v > 12 else 0).histogram()[255]
            if not diff or n < 25: print(f"  LỖI  {p} gần như giống happy ({n} điểm khác)"); bad += 1
for skin, raw in (("phuong", "fly_phuong.raw"), ("rong", "fly_rong.raw")):   # happy = đúng sprite chim bay ở menu máy
    a = Image.open(f"assets/bird/{skin}_happy.png").convert("RGBA"); b = rawimg(raw)
    if ImageChops.difference(a, b).getbbox(): print(f"  LỖI  {skin}_happy.png khác {raw}"); bad += 1
# mỗi biểu cảm khác nhau giữa các biểu cảm của cùng con vật (trừ blink/happy của phượng, chỉ khác tư thế nhẹ)
for skin in ("phuong", "rong"):
    seen = {}
    for m in moods:
        k = Image.open(f"assets/bird/{skin}_{m}.png").convert("RGBA").tobytes()
        if k in seen: print(f"  LỖI  {skin}_{m} trùng {skin}_{seen[k]}"); bad += 1
        seen[k] = m
print("  ok   18 ảnh đủ, đúng cỡ, mỗi biểu cảm khác nhau; happy = sprite menu máy" if not bad else f"  {bad} lỗi")
sys.exit(1 if bad else 0)
PY

echo "== 2. App (Cài đặt > Con vật, biểu cảm trong app)"
if command -v sdl2-config >/dev/null 2>&1; then
  SRC="src/ui.cpp src/ui_extra.cpp src/ui_guard.cpp src/ui_settings.cpp src/ui_wifi.cpp src/ui_bg.cpp src/wifi.cpp src/verify.cpp src/app_manager.cpp src/system_monitor.cpp src/pngdec.cpp src/jpegdec.cpp src/imagefile.cpp src/iconstyle.cpp src/i18n.cpp"
  if g++ -std=c++17 -O0 -fno-access-control -Isrc $(sdl2-config --cflags) tests/skin_app_test.cpp $SRC -x c src/third_party/monocypher.c src/third_party/monocypher-ed25519.c -Isrc/third_party -o "$T/skin_app_test" $(sdl2-config --libs) 2>"$T/cc.log"; then
    if SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$T/skin_app_test" 2>/dev/null | tee "$T/app.out" | grep -q " 0 loi"; then ok "$(tail -1 "$T/app.out")"; else bad "app: $(grep -E 'FAIL|dat' "$T/app.out" | head -5 | tr '\n' ' ')"; fi
  else bad "không dịch được bài test app: $(grep error "$T/cc.log" | head -2)"; fi
else echo "  bỏ qua (không có libsdl2-dev)"; fi

echo "== 3. chimbay thật trên màn hình giả"
E="$T/e2e"; mkdir -p "$E"
if [ -z "$HAVE_PIL" ]; then echo "  bỏ qua (cần Pillow)"
elif gcc -x c -O2 -DFB_PATH="\"$E/fakefb\"" -c chimbay/chimbay.c -o "$E/chimbay.o" 2>"$T/cc2.log" \
   && g++ -std=c++17 -O2 -c chimbay/pngload.cpp -o "$E/pngload.o" && g++ -std=c++17 -O2 -c src/pngdec.cpp -o "$E/pngdec.o" \
   && g++ -o "$E/chimbay_x86" "$E/chimbay.o" "$E/pngload.o" "$E/pngdec.o" -lm; then
  cat > "$E/fb.py" <<'PY'
import sys
from PIL import Image
mode = sys.argv[1]
W, H = 1024, 768
if mode == "make":
    bg = Image.new("RGBA", (W, H), (16, 24, 48, 255)); ic = Image.open("icon.png").convert("RGBA")
    ic = ic.resize((180, 180 * ic.height // ic.width), Image.BILINEAR); bg.alpha_composite(ic, (300, 300))
    open(sys.argv[2], "wb").write(bg.tobytes("raw", "BGRA"))
else:   # classify: màu chủ đạo của các điểm khác nền (ngoài ô icon)
    a = Image.frombytes("RGBA", (W, H), open(sys.argv[2], "rb").read(), "raw", "BGRA").convert("RGB")
    b = Image.frombytes("RGBA", (W, H), open(sys.argv[3], "rb").read(), "raw", "BGRA").convert("RGB")
    r = g = bl = n = pu = 0; pa, pb = a.load(), b.load()
    for y in range(60, 700):
        for x in range(60, 760):
            if 296 <= x <= 484 and 296 <= y <= 484: continue
            p, q = pa[x, y], pb[x, y]
            if abs(p[0]-q[0]) + abs(p[1]-q[1]) + abs(p[2]-q[2]) > 60: r += p[0]; g += p[1]; bl += p[2]; n += 1; pu += (p[2] > 150 and p[1] < 95 and p[2] > p[0] + 30)
    if n < 400: print("none"); sys.exit(0)
    R, G, B = r/n, g/n, bl/n
    print("phuong" if pu / n >= 0.012 else "chim" if B > R + 15 else "rong" if R >= B else "unknown")
PY
  case_run(){   # tên | skin | skin.default | có raw rồng? | mong đợi log | mong đợi hình
    NAME="$1"; W="$E/w"; rm -rf "$W"; mkdir -p "$W/chimbay" "$W/.guard"
    cp chimbay/*.raw "$W/chimbay/"; cp icon.png icon_update.png "$W/"; cp "$E/chimbay_x86" "$W/chimbay/chimbay"
    [ -n "$2" ] && printf '%s\n' "$2" > "$W/chimbay/skin"; [ -n "$3" ] && printf '%s\n' "$3" > "$W/chimbay/skin.default"
    [ "$4" = "no" ] && rm -f "$W/chimbay/fly_rong.raw"
    python3 "$E/fb.py" make "$E/fakefb"; cp "$E/fakefb" "$E/bg.bgra"
    ( cd "$W/chimbay" && CHIM_ALWAYS=1 timeout 40 ./chimbay 2>chimbay.err ) &
    echo $! > "$E/pid"
    BEST=none; for i in 1 2 3 4 5 6 7 8 9 10; do sleep 0.8; cp "$E/fakefb" "$E/s.bgra"; c=$(python3 "$E/fb.py" classify "$E/s.bgra" "$E/bg.bgra"); if [ "$c" != none ]; then BEST=$c; { [ -z "$6" ] || [ "$c" = "$6" ]; } && break; fi; done   # đợi tới khi thấy đúng con vật mong đợi (khung hình vẽ dở khi máy quá tải thì bỏ qua; sai con vật thì không bao giờ khớp)
    touch "$W/chimbay/off"; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do kill -0 "$(cat "$E/pid")" 2>/dev/null || break; sleep 0.5; done
    if kill -0 "$(cat "$E/pid")" 2>/dev/null; then kill "$(cat "$E/pid")"; bad "$NAME: chimbay không thoát khi có file off"; fi
    LOG=$(grep "con vat:" "$W/chimbay/chimbay.err" | head -1)
    if [ "$LOG" = "con vat: $5" ] && { [ -z "$6" ] || [ "$BEST" = "$6" ]; }; then ok "$NAME  ($LOG, hình: $BEST)"; else bad "$NAME: log='$LOG' mong đợi 'con vat: $5'; hình='$BEST' mong đợi '$6'"; fi
  }
  case_run "không có skin, không skin.default -> chim"                 ""       ""     yes fly.raw        chim
  case_run "chỉ có skin.default=rong (bản cài mới) -> rồng"            ""       rong   yes fly_rong.raw   rong
  case_run "skin=chim thắng skin.default=rong -> chim"                 chim     rong   yes fly.raw        chim
  case_run "skin=phuong -> phượng"                                     phuong   rong   yes fly_phuong.raw phuong
  case_run "skin=rong -> rồng"                                         rong     ""     yes fly_rong.raw   rong
  case_run "skin hỏng (xyz) -> chim, không rơi về mặc định"            xyz      rong   yes fly.raw        chim
  case_run "thiếu fly_rong.raw -> dùng chim, không sập"                rong     ""     no  fly.raw        chim
else bad "không dịch được chimbay cho máy tính: $(grep -i error "$T/cc2.log" | head -2)"; fi

echo
if [ "$FAIL" -eq 0 ]; then echo "skin_test: TẤT CẢ ĐẠT"; else echo "skin_test: $FAIL LỖI"; exit 1; fi
