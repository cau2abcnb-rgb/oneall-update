#!/usr/bin/env python3
"""Kiểm thử ngôn ngữ giao diện (v1.4.0): từ điển src/i18n.cpp.
- mỗi khóa tiếng Việt phải xuất hiện đúng trong mã nguồn (nếu không, bản dịch là vô dụng);
- không có khóa trùng; mọi bản tiếng Anh khác rỗng;
- tr() trả tiếng Việt khi gLang=vi và tiếng Anh khi gLang=en (chạy thật bằng g++).
Dùng (từ thư mục OneAll/):  python3 tests/i18n_test.py
"""
import glob, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, "src", "i18n.cpp"), encoding="utf-8").read()
pairs = re.findall(r'\{"((?:[^"\\]|\\.)*)","((?:[^"\\]|\\.)*)"\}', src, re.S)
# Chuỗi nhiều dòng: ghép lại các cặp tách dòng bằng khoảng trắng + xuống dòng
pairs += []
code = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "src", "*.cpp")) + glob.glob(os.path.join(ROOT, "src", "*.hpp"))
               if not f.endswith("i18n.cpp") and not f.endswith("i18n.hpp"))
fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    fails += 0 if ok else 1

check(f"đọc được từ điển ({len(pairs)} cặp)", len(pairs) >= 80, str(len(pairs)))
vis = [p[0] for p in pairs]
check("không có khóa tiếng Việt trùng", len(vis) == len(set(vis)))
check("mọi bản tiếng Anh không rỗng và khác bản Việt",
      all(p[1].strip() and p[1] != p[0] for p in pairs),
      ", ".join(p[0] for p in pairs if not p[1].strip() or p[1] == p[0])[:200])
missing = [v for v in vis if v not in code]
check("mọi khóa tiếng Việt có trong mã nguồn", not missing, "; ".join(missing)[:300])

# tr() chạy thật
with tempfile.TemporaryDirectory() as d:
    main = os.path.join(d, "m.cpp")
    open(main, "w", encoding="utf-8").write(r'''
#include "i18n.hpp"
#include <cstdio>
using namespace oneall;
int main(){
  gLang = kLangVi; std::printf("%s\n", tr("Cài đặt").c_str());
  gLang = kLangEn; std::printf("%s\n", tr("Cài đặt").c_str());
  std::printf("%s\n", tr("Chuỗi không có trong từ điển").c_str());
  return 0; }''')
    exe = os.path.join(d, "m")
    r = subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-I" + os.path.join(ROOT, "src"), "-o", exe, main,
                        os.path.join(ROOT, "src", "i18n.cpp")], capture_output=True, text=True)
    if r.returncode != 0:
        check("i18n.cpp biên dịch được", False, r.stderr[:300])
    else:
        out = subprocess.run([exe], capture_output=True, text=True).stdout.split("\n")
        check("gLang=vi giữ tiếng Việt", out[0] == "Cài đặt", out[0])
        check("gLang=en dịch sang tiếng Anh", out[1] == "Settings", out[1])
        check("chuỗi lạ giữ nguyên", out[2] == "Chuỗi không có trong từ điển", out[2])

print(f"\n--- i18n_test: {'OK' if fails == 0 else str(fails) + ' lỗi'}")
sys.exit(1 if fails else 0)
