#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chay tren MAY TINH co mang: dong goi san danh sach phim + anh de ngay lan mo dau tien da hien.
    python3 tools/make_kh_seed.py
Tao Relax/GiaiTri/kh_seed.json va kh_seed_thumbs/, roi chep 2 muc nay vao cung cho tren the SD."""
import hashlib
import os
import sys

GT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "GiaiTri")
sys.path.insert(0, GT)
import kh_cache
import kiemhiep
import ui

app = ui.App.__new__(ui.App)          # chi dung phan tai danh sach, khong can man hinh
out = os.path.join(GT, "kh_seed.json")
store = kh_cache.Store(out)
thumbs = os.path.join(GT, "kh_seed_thumbs")
os.makedirs(thumbs, exist_ok=True)

for tab, label, _, _, _, _, genres in kiemhiep.TABS:
    for i, genre in enumerate(genres):
        try:
            items = app.kh_fetch(tab, i)
            store.put(app.kh_key(tab, i), items)
            for it in items[:8]:
                if it.get("plid"):
                    store.put("ep:" + it["plid"], kiemhiep.episodes(it["plid"]))
                if it.get("thumb"):
                    p = os.path.join(thumbs, hashlib.sha1(it["thumb"].encode()).hexdigest()[:20])
                    with open(p, "wb") as f:
                        f.write(ui.http_get(it["thumb"], timeout=15, limit=3 * 1024 * 1024))
            print("%s / %s: %d phim" % (label, genre[0], len(items)))
        except Exception as e:
            print("%s / %s: LOI %s" % (label, genre[0], e))
