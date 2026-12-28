# -*- coding: utf-8 -*-
"""Ban luu danh sach phim thuyet minh: mo muc la co ngay ten + anh, mang chi dung de cap nhat ngam.
data/kh_lists.json = ban luu tren may; kh_seed.json (neu co) = danh sach dong goi san (tools/make_kh_seed.py)."""
import json
import os
import threading
import time

LIST_TTL = 6 * 3600        # danh sach phim cu hon the nay thi cap nhat ngam
EP_TTL = 3600              # danh sach tap: kiem tra tap moi thuong hon
MAX_EP = 120               # so bo phim giu danh sach tap


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return {k: v for k, v in d.items() if isinstance(v, dict) and isinstance(v.get("items"), list)}
    except Exception:
        return {}


class Store:
    def __init__(self, path, seed=""):
        self.path, self.lock = path, threading.Lock()
        self.data = _read(seed) if seed else {}
        self.data.update(_read(path))

    def get(self, key):
        """Ban sao cac muc (giao dien co sua truong 'sub'), [] neu chua co."""
        with self.lock:
            return [dict(x) for x in (self.data.get(key) or {}).get("items", [])]

    def fresh(self, key, ttl=LIST_TTL):
        with self.lock:
            e = self.data.get(key)
            return bool(e) and 0 <= time.time() - e.get("ts", 0) < ttl

    def put(self, key, items):
        """Khong ghi de ban dang co bang ket qua rong / thieu qua nua (mang chap chon)."""
        with self.lock:
            old = (self.data.get(key) or {}).get("items", [])
            if not items or len(items) * 2 < len(old):
                return False
            self.data.pop(key, None)
            self.data[key] = {"ts": time.time(), "items": [dict(x) for x in items]}
            eps = [k for k in self.data if k.startswith("ep:")]
            for k in eps[:max(0, len(eps) - MAX_EP)]:
                del self.data[k]
            try:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                with open(self.path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(self.data, f, ensure_ascii=False)
                os.replace(self.path + ".tmp", self.path)
            except Exception:
                pass
            return True
