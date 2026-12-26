#!/bin/sh
# Kiem thu v2.0.7: chim tu bay ra menu may (muc Apps) NGAY KHI BAT MAY, khong can mo/thoat One All.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
bad=0
ok(){ if [ "$2" = 1 ]; then echo "PASS $1"; else echo "FAIL $1"; bad=$((bad+1)); fi; }
T=$(mktemp -d)
mk(){ # $1 = thu muc One All gia (chua chimbay/, launch.sh...), tao chimbay GIA ghi dau vao file ran
 mkdir -p "$1/chimbay" "$1/scripts"
 cp "$ROOT/chimbay/start.sh" "$ROOT/chimbay/boot_hook.sh" "$1/chimbay/"
 printf '#!/bin/sh\necho started >> "%s/ran"\nsleep 1\n' "$T" > "$1/chimbay/chimbay"; chmod +x "$1/chimbay/chimbay"
 cp "$ROOT/launch.sh" "$1/launch.sh"; printf '#!/bin/sh\nexit 0\n' > "$1/oneall"; chmod +x "$1/oneall"; echo '{}' > "$1/config.json"
}
ran(){ sleep 1.3; [ -s "$T/ran" ] && echo 1 || echo 0; }
hook_from(){ # $1 = goc the SD -> chay hook trong System/starts nhu luc khoi dong
 rm -f "$T/ran"; mkdir -p "$1/System/starts"; cp "$ROOT/chimbay/boot_hook.sh" "$1/System/starts/03_oneall_chim.sh"
 ( cd / && sh "$1/System/starts/03_oneall_chim.sh" ); echo "rc=$?" > "$T/rc"; }
# 1) hook tim One All o ba kieu bo tri thu muc
for lay in Apps/ONE_ALL Apps/OneAll App/ONE_ALL Tools/tg5040/OneAll.pak; do
  SD="$T/s_$(echo $lay | tr / _)"; mk "$SD/$lay"; hook_from "$SD"
  ok "luc bat may: hook thay One All o $lay -> chim chay" $(ran)
done
# 2) khong co One All -> khong loi, khong treo
SD="$T/none"; mkdir -p "$SD/Apps"; hook_from "$SD"; ok "khong co One All: thoat sach (rc=0)" $([ "$(cat $T/rc)" = "rc=0" ] && echo 1 || echo 0)
# 3) file off tat chim
SD="$T/offtest"; mk "$SD/Apps/ONE_ALL"; touch "$SD/Apps/ONE_ALL/chimbay/off"; hook_from "$SD"; ok "co chimbay/off -> chim KHONG chay" $([ "$(ran)" = 0 ] && echo 1 || echo 0)
# 4) mo/thoat One All tu cai hook (mac dinh, khong can System/starts co san)
SD="$T/fresh"; mk "$SD/Apps/ONE_ALL"; rm -f "$T/ran"
( cd / && sh "$SD/Apps/ONE_ALL/launch.sh" >/dev/null 2>&1 )
ok "launch.sh tao System/starts + 03_oneall_chim.sh du khong co san" $([ -x "$SD/System/starts/03_oneall_chim.sh" ] && cmp -s "$SD/System/starts/03_oneall_chim.sh" "$ROOT/chimbay/boot_hook.sh" && echo 1 || echo 0)
ok "thoat One All -> chim bay ra" $(ran)
# 5) hook cu (duong dan cung) duoc thay bang hook moi
SD="$T/old"; mk "$SD/Apps/ONE_ALL"; mkdir -p "$SD/System/starts"; printf '#!/bin/sh\nsh "/mnt/SDCARD/Apps/ONE_ALL/chimbay/start.sh"\n' > "$SD/System/starts/03_oneall_chim.sh"
( cd / && sh "$SD/Apps/ONE_ALL/launch.sh" >/dev/null 2>&1 )
ok "hook cu bi thay bang hook tu tim duong dan" $(cmp -s "$SD/System/starts/03_oneall_chim.sh" "$ROOT/chimbay/boot_hook.sh" && echo 1 || echo 0)
# 6) hook san trong goi (System/starts o goc zip) giong chimbay/boot_hook.sh
ZH="$ROOT/../System/starts/03_oneall_chim.sh"
[ -f "$ZH" ] && ok "hook san trong goi giong boot_hook.sh" $(cmp -s "$ZH" "$ROOT/chimbay/boot_hook.sh" && echo 1 || echo 0)
# 7) khung chu: nen trong suot that (alpha nen < 50%, chu dac)
python3 - "$ROOT/chimbay/bubble.raw" <<'PY' && ok "bubble.raw: nen khung trong suot (alpha nen ~39%), chu dac" 1 || ok "bubble.raw: nen khung trong suot" 0
import struct, sys
d = open(sys.argv[1], "rb").read(); w, h = struct.unpack("<II", d[:8]); px = d[8:]
H = h // 14
fr = px[3 * H * w * 4:(3 * H + H) * w * 4]            # khung "Suy nghi...."
al = [fr[i + 3] for i in range(0, len(fr), 4)]
inner = [fr[((H // 2 + dy) * w + x) * 4 + 3] for dy in (-24, 24) for x in range(30, w - 30, 7)]   # vung nen, tranh chu
assert max(inner) <= 110 and max(inner) >= 80, (min(inner), max(inner))
assert sum(1 for a in al if a == 255) > 200            # co net chu dac
PY
rm -rf "$T"; echo "--- chim_boot_hook_test: $bad loi"; [ "$bad" = 0 ]
