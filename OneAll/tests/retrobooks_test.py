#!/usr/bin/env python3
"""Đọc truyện: mọi listener.X mà main.py dùng phải có trong lớp Listener (lỗi warm_up của 3.0.16)."""
import ast, os, sys

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "RetroBooks")
tree = lambda f: ast.parse(open(os.path.join(D, f), encoding="utf-8").read())
cls = next(n for n in tree("listen.py").body if isinstance(n, ast.ClassDef) and n.name == "Listener")
have = {n.name for n in cls.body if isinstance(n, ast.FunctionDef)}
have |= {n.attr for n in ast.walk(cls) if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)
         and isinstance(n.value, ast.Name) and n.value.id == "self"}
used = {n.attr for n in ast.walk(tree("main.py")) if isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name) and n.value.id == "listener"}
if used - have:
    sys.exit("LỖI: Listener thiếu: " + ", ".join(sorted(used - have)))
print("retrobooks_test: OK (%d thành phần)" % len(used))
