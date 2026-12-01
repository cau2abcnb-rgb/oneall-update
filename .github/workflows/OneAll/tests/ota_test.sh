#!/bin/sh
# Kiểm thử từ chối cập nhật OTA (scripts/ota.sh). Không cần thiết bị ARM.
# Dùng (từ thư mục OneAll/):  sh tests/ota_test.sh
# Lưu ý: trường hợp "cài thành công" cần binary ARM64 thật và không nằm trong bộ test này.
set -u
ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
PKG="$(CDPATH= cd -- "$ROOT/.." && pwd)"
SIGN="$PKG/OneAll_PC_Tools/oneall_sign.py"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
PASS=0; FAIL=0

# Tạo cây thư mục ứng dụng giả: ota.sh + VERSION 1.2.0 + oneall giả (dùng verify_helper.py)
new_app(){ # $1 = thư mục app
  A="$1"; rm -rf "$A"; mkdir -p "$A/scripts" "$A/.ota" "$A/sd"
  cp "$ROOT/scripts/ota.sh" "$A/scripts/ota.sh"
  echo 1.2.0 > "$A/VERSION"
  cp "$ROOT/tests/verify_helper.py" "$A/oneall"; chmod +x "$A/oneall"
  printf 'sh\n' > "$A/launch.sh"
}
# Đóng gói OneAll/ (zip) có VERSION và oneall tùy chọn
make_zip(){ # $1 = zip đích, $2 = version, $3 = nội dung oneall (file)
  W="$TMP/w$$"; rm -rf "$W"; mkdir -p "$W/OneAll"
  echo "$2" > "$W/OneAll/VERSION"; cp "$3" "$W/OneAll/oneall"; echo 'sh' > "$W/OneAll/launch.sh"
  (cd "$W" && zip -q -r "$1" OneAll) ; rm -rf "$W"
}
run_ota(){ # $1 = app, rồi ota.sh local với SD=$1/sd
  ONEALL_SD="$1/sd" sh "$1/scripts/ota.sh" local >/dev/null 2>&1; return 0
}
check(){ # $1 = tên, $2 = điều kiện (chuỗi shell đã đánh giá)
  if [ "$2" = 1 ]; then PASS=$((PASS+1)); echo "PASS $1"; else FAIL=$((FAIL+1)); echo "FAIL $1"; fi
}
result(){ cat "$1/ota.result" 2>/dev/null; }

# Khóa thử
KEYS="$TMP/keys"; mkdir -p "$KEYS"
python3 "$SIGN" keygen --dir "$KEYS" >/dev/null 2>&1 || { echo "không tạo được khóa thử (cần cryptography)"; exit 1; }
cp "$KEYS/update_pubkey.hex" "$TMP/pub.hex"
ELF_FAKE="$TMP/fake_oneall"; printf 'not an elf\n' > "$ELF_FAKE"

# T1: sha256 sai
A="$TMP/t1"; new_app "$A"; make_zip "$A/sd/oneall_update.zip" 1.2.1 "$ELF_FAKE"
echo "0000000000000000000000000000000000000000000000000000000000000000" > "$A/sd/oneall_update.zip.sha256"
run_ota "$A"
check "T1 sha256 sai bị từ chối (.failed)" "$([ -f "$A/sd/oneall_update.zip.failed" ] && echo 1 || echo 0)"
check "T1 báo lỗi checksum" "$(result "$A" | grep -q 'Sai checksum' && echo 1 || echo 0)"

# T2: gói không mới hơn (cùng 1.2.0) -> skipped, không cài
A="$TMP/t2"; new_app "$A"; make_zip "$A/sd/oneall_update.zip" 1.2.0 "$ELF_FAKE"
run_ota "$A"
check "T2 gói cùng phiên bản bị bỏ qua (.skipped)" "$([ -f "$A/sd/oneall_update.zip.skipped" ] && echo 1 || echo 0)"
check "T2 không ghi đè VERSION" "$([ "$(cat "$A/VERSION")" = 1.2.0 ] && echo 1 || echo 0)"

# T3: có khóa công khai nhưng gói không có chữ ký -> từ chối
A="$TMP/t3"; new_app "$A"; cp "$TMP/pub.hex" "$A/scripts/update_pubkey.hex"
make_zip "$A/sd/oneall_update.zip" 1.2.1 "$ELF_FAKE"
run_ota "$A"
check "T3 thiếu chữ ký bị từ chối" "$(result "$A" | grep -q 'không có chữ ký' && echo 1 || echo 0)"
check "T3 gói không được cài (VERSION vẫn 1.2.0)" "$([ "$(cat "$A/VERSION")" = 1.2.0 ] && echo 1 || echo 0)"

# T4: chữ ký của gói khác (sửa gói sau khi ký) -> từ chối
A="$TMP/t4"; new_app "$A"; cp "$TMP/pub.hex" "$A/scripts/update_pubkey.hex"
make_zip "$TMP/good4.zip" 1.2.1 "$ELF_FAKE"; python3 "$SIGN" sign "$TMP/good4.zip" --key "$KEYS/oneall_signing.key" >/dev/null 2>&1
cp "$TMP/good4.zip" "$A/sd/oneall_update.zip"; cp "$TMP/good4.zip.sig" "$A/sd/oneall_update.zip.sig"
printf 'tamper' >> "$A/sd/oneall_update.zip"
run_ota "$A"
check "T4 gói bị sửa sau khi ký bị từ chối" "$(result "$A" | grep -q 'Chữ ký số không hợp lệ' && echo 1 || echo 0)"

# T5: chữ ký hợp lệ nhưng oneall không phải ELF AArch64 -> từ chối ở bước kiểm tra ELF
A="$TMP/t5"; new_app "$A"; cp "$TMP/pub.hex" "$A/scripts/update_pubkey.hex"
make_zip "$TMP/good5.zip" 1.2.1 "$ELF_FAKE"; python3 "$SIGN" sign "$TMP/good5.zip" --key "$KEYS/oneall_signing.key" >/dev/null 2>&1
cp "$TMP/good5.zip" "$A/sd/oneall_update.zip"; cp "$TMP/good5.zip.sig" "$A/sd/oneall_update.zip.sig"
run_ota "$A"
check "T5 chữ ký đúng nhưng không phải ELF AArch64 bị từ chối" "$(result "$A" | grep -q 'không phải ELF AArch64' && echo 1 || echo 0)"

# T6: VERSION không hợp lệ (1..2) -> từ chối
A="$TMP/t6"; new_app "$A"; make_zip "$A/sd/oneall_update.zip" "1..2" "$ELF_FAKE"
run_ota "$A"
check "T6 VERSION '1..2' bị từ chối" "$(result "$A" | grep -q 'không hợp lệ' && echo 1 || echo 0)"

# T7: rollback khi chưa có bản sao lưu -> báo lỗi, không đụng file
A="$TMP/t7"; new_app "$A"
sh "$A/scripts/ota.sh" rollback >/dev/null 2>&1
check "T7 rollback không có backup báo lỗi" "$(result "$A" | grep -q 'Không có bản sao lưu' && echo 1 || echo 0)"

echo "----"; echo "Kết quả: $PASS đạt, $FAIL lỗi"
[ "$FAIL" -eq 0 ]
