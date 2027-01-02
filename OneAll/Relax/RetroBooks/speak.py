"""Đổi chữ trong sách thành chữ đọc được: số, đơn vị, viết tắt, từ nước ngoài; bỏ dòng quảng cáo.

Chỉ đổi chữ đưa cho giọng đọc, chữ hiện trên trang giữ nguyên.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
DIGITS = "không một hai ba bốn năm sáu bảy tám chín".split()


def tens(n):
    if n < 10:
        return DIGITS[n]
    t, u = divmod(n, 10)
    head = "mười" if t == 1 else DIGITS[t] + " mươi"
    if not u:
        return head
    return head + " " + ("lăm" if u == 5 else "mốt" if u == 1 and t > 1 else DIGITS[u])


def group(n, full):
    """Ba chữ số; full: đứng sau hàng lớn hơn nên phải đọc cả "không trăm"."""
    h, r = divmod(n, 100)
    if not (h or full):
        return tens(r)
    out = DIGITS[h] + " trăm"
    if r:
        out += " " + ("linh " if r < 10 else "") + tens(r)
    return out


def number(n, full=False):
    if n >= 10 ** 9:
        head, rest = divmod(n, 10 ** 9)
        return number(head, full) + " tỷ" + (" " + number(rest, True) if rest else "")
    out = []
    for size, name in ((10 ** 6, " triệu"), (1000, " nghìn"), (1, "")):
        g = n // size % 1000
        if g:
            out.append(group(g, full or bool(out)) + name)
    return " ".join(out) or ("" if full else DIGITS[0])


def digits(s):
    return " ".join(DIGITS[int(c)] for c in s)


def say_number(m):
    a, b = m.group(1), m.group(2)
    # số bắt đầu bằng 0 (mã số) hoặc dài quá: đọc từng chữ số
    code = len(a) > 1 and a[0] == "0" or len(a) > 15 or len(a) >= 8 and not a.endswith("000")
    head = digits(a) if code else number(int(a))
    if b is None:
        return " %s " % head
    tail = number(int(b)) if len(b) <= 2 and b[0] != "0" else digits(b)
    return " %s phẩy %s " % (head, tail)


# ---- dòng quảng cáo, địa chỉ trang web ----
AD = re.compile(
    r"(?:(?:đọc|tải|xem)[^.!?:]{0,25}truyện[^.!?:]{0,25}|nguồn\s*)?(?:tại|ở)?\s*:?\s*"
    r"\b(?:DTV[\s\-_.]*EBOOK(?:\.com)?(?:\.vn)?|[a-z0-9\-]+(?:\.[a-z0-9\-]+)*\.(?:com|vn|net|org|info|xyz)\b)", re.I)


def strip_ads(text):
    low = text.lower()
    if "ebook" in low or ".com" in low or ".vn" in low or ".net" in low or ".org" in low:
        return AD.sub(" ", text)
    return text


UNITS = {"km²": "ki lô mét vuông", "km2": "ki lô mét vuông", "m²": "mét vuông", "m2": "mét vuông",
         "m³": "mét khối", "m3": "mét khối", "km": "ki lô mét", "cm": "xen ti mét", "mm": "mi li mét",
         "nm": "na nô mét", "kg": "ki lô gam", "mg": "mi li gam", "ml": "mi li lít", "m": "mét", "g": "gam"}
# từ hay gặp trong truyện mà từ điển chưa có hoặc phiên âm chưa hợp
WORDS = {"tivi": "ti vi", "sofa": "sô pha", "buff": "bắp", "bug": "bấc", "ok": "ô kê", "okay": "ô kê",
         "boss": "bót", "monkey": "măng ki", "yakuza": "da cu da", "gogogo": "gô gô gô", "kilômét": "ki lô mét", "kilogam": "ki lô gam", "xx": "ích ích", "app": "áp",
         "game": "ghêm", "level": "le vồ", "vip": "víp", "pk": "pê ca"}
ACRONYMS = {"TV": "ti vi", "MC": "em xi", "UBND": "ủy ban nhân dân", "CLB": "câu lạc bộ",
            "TNHH": "trách nhiệm hữu hạn", "TP": "thành phố", "NASA": "na sa", "FBI": "ép bi ai"}
LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",
                   ("a bê xê đê e ép giê hát i gi ca lờ mờ nờ o pê quy rờ ét tê u vê vê-kép ích i-dài dét").split()))
ROMAN = {"II": 2, "III": 3, "IV": 4, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "XI": 11, "XII": 12}
# chữ giả dạng (sách hay dùng để né bộ lọc, vd. "gϊết")
LOOKALIKE = str.maketrans("ϊīōūǐǒǔ", "iiouiou")
# âm tiết viết không dấu theo kiểu tiếng Việt: để espeak tự đọc, không tra từ điển ngoại
SYLLABLE = re.compile(
    r"(?:ngh|ng|nh|ch|gh|gi|kh|ph|th|tr|qu|b|c|d|g|h|k|l|m|n|p|r|s|t|v|x)?"
    r"(?:ieu|yeu|oai|oay|uay|uoi|uou|uya|uyu|uye|ai|ao|au|ay|eo|eu|ia|ie|iu|oa|oe|oi|oo|ua|ue|ui|uo|uy|ye|a|e|i|o|u|y)"
    r"(?:ch|ng|nh|c|m|n|p|t)?")
_foreign = None


def foreign():
    global _foreign
    if _foreign is None:
        _foreign = {}
        try:
            with open(os.path.join(HERE, "vi", "foreign.csv"), encoding="utf-8-sig") as f:
                for line in f:
                    k, _, v = line.strip().partition(",")
                    if v:
                        _foreign[k.lower()] = v.replace("-", " ")
        except OSError:
            pass
    return _foreign


def say_word(m):
    w = m.group(0)
    if w in ACRONYMS:
        return ACRONYMS[w]
    low = w.lower()
    if low in WORDS:
        return WORDS[low]
    if not w.isascii() or SYLLABLE.fullmatch(low):
        return w
    if w in ROMAN:
        return number(ROMAN[w])
    if re.fullmatch(r"x{3,}", low):
        return "bíp"
    if low in foreign():
        return foreign()[low]
    if len(w) <= 5 and (w.isupper() or not re.search(r"[aeiouy]", low)):   # viết tắt: đánh từng chữ cái là đúng
        return " ".join(LETTERS[c] for c in w.upper())
    return w


NUM = r"(\d+(?:[.,]\d+)?)"


def join_range(m):
    a, b = m.group(1), m.group(3)
    code = any(len(x) > 1 and x[0] == "0" and x[1] not in ".," for x in (a, b))   # mã số, không phải khoảng
    return a + (m.group(2) or "") + (" " if code else " đến ")


def speakable(text):
    t = strip_ads(text.translate(LOOKALIKE))
    t = re.sub(r"\b[Cc]hap(?:ter)?\b\.?\s*(?=\d)", "Chương ", t)
    t = re.sub(r"\bkm\s*/\s*h\b", "ki lô mét trên giờ", t)
    t = re.sub(r"\bkm\s*/\s*s\b", "ki lô mét trên giây", t)
    t = re.sub(r"(?<=\d)\s*m\s*/\s*s\b", " mét trên giây", t)
    t = re.sub(r"\b(mét)\s*/\s*(giây|giờ)\b", r"\1 trên \2", t)
    # 10.000 / 10,000 -> 10000
    t = re.sub(r"(?<![\d.,])[1-9]\d{0,2}(?:(?:\.\d{3})+|(?:,\d{3})+)(?![.,]?\d)",
               lambda m: re.sub(r"[.,]", "", m.group(0)), t)
    t = re.sub(NUM + r"(\s*%)?\s*[~\-–—―]+\s*(?=" + NUM + ")", join_range, t)
    t = re.sub(r"(\d)\s*(km²|km2|km|cm|mm|nm|m²|m2|m³|m3|kg|mg|ml|m|g)(?![\w²³])", lambda m: m.group(1) + " " + UNITS[m.group(2)], t)
    t = re.sub(r"(\d)h(?![\w])", r"\1 giờ", t)
    t = re.sub(r"(\d)s(?![\w])", r"\1 giây", t)
    t = re.sub(r"\b(km²|km|cm|mm|kg|ml)(?![\w²])", lambda m: UNITS[m.group(1)], t)
    t = re.sub(r"(?<=[\dt])\s+[x×]\s+(?=\d)|(?<=\d)[x×](?=\d)", " nhân ", t)
    t = t.replace("%", " phần trăm ")
    t = re.sub(r"(\d)\s*/\s*(?=\d)", r"\1 trên ", t)
    t = re.sub(r"\b([Tt]hứ|[Hh]ạng)\s+([14])(?![\d]|[.,]\d)", lambda m: m.group(1) + (" nhất" if m.group(2) == "1" else " tư"), t)
    t = re.sub(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", " ", t)
    t = re.sub(r"(\d+)(?:[.,](\d+))?", say_number, t)
    t = t.replace("&", " và ").replace("=", " bằng ")
    t = re.sub(r"\+", " cộng ", t)
    t = re.sub(r"[~—–―]+", ", ", t)
    t = re.sub(r"['`´\"]+", "", t)
    t = re.sub(r"[\-/\\|<>#^{}]+", " ", t)
    t = re.sub(r"[^\W\d_]+", say_word, t)
    t = re.sub(r"\s+([,.!?;:…])", r"\1", " ".join(t.split()))
    t = re.sub(r",(\s*,)+", ",", t)
    return re.sub(r"([.!?…:;]),", r"\1", t).strip(" ,")
