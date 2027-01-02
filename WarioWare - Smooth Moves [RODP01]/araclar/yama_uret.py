#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WarioWare: Smooth Moves [RODP01] Türkçe yama üreticisi.

- Font: files/Common/Font.tplp (LZ10 benzeri özel LZSS + TPL, 8 I4 görüntü).
  32×32 glif hücreli 7. görüntü (1024×320) düzenlenir. Batı dilleri için
  <code v=0xNN> kodları bu görüntüde NN + 0x37 hücresine denk gelir:
  0xC0..0xD5 → 247..268. Türkçe için kullanılmayan kodların hücreleri
  değiştirilir: C0=Ç, C1=Ö, C2=Ü, C3=ğ, C5=Ğ, C6=ı, C7=İ, C8=ş, C9=Ş;
  C4=ç, D1=ö, D5=ü zaten mevcuttur.
- Metin: files/Stage/Msg/*.msg (150 dosya; 25 konu + Tet_jp). Çeviri
  ceviri/msg_tr.csv'den alınır, satırlar 32 sütuna sarılır; <speed>, <wait>,
  <br>, <end> ve Türkçe harfler için <code v=0x..> etiketleriyle yazılır.
- Program içi metin (hikâye, menü, oyun adları): program_metni.py (ceviri/program_metni.csv,
  main.dol RAM yaması). Bu metinlerin kullandığı font sayfaları (0-4): font_sayfalar.py.
- Çıktı: yama/riivolution/RODP01/files/... + RODP01_metin/ + RODP01.xml
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
import textwrap
from pathlib import Path

import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml

ID6 = "RODP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData/Local/Temp/opencode/wii" / ID6 / "kaynak/DATA/files"
FONT_KAYNAK = KAYNAK / "Common" / "Font.tplp"
MSG_KAYNAK = KAYNAK / "Stage" / "Msg"
CSV = OYUN / "ceviri" / "msg_tr.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"

# ---------------------------------------------------------------- LZSS / TPL
def lz10_coz(raw: bytes) -> bytes:
    if raw[0] != 0x10:
        raise ValueError("Font.tplp LZ başlığı 0x10 değil")
    size = raw[1] | (raw[2] << 8) | (raw[3] << 16)
    out = bytearray()
    p = 4
    while len(out) < size:
        flags = raw[p]
        p += 1
        for i in range(8):
            if len(out) >= size:
                break
            if not (flags & (0x80 >> i)):
                out.append(raw[p])
                p += 1
            else:
                b = (raw[p] << 8) | raw[p + 1]
                p += 2
                ln = (b >> 12) + 3
                disp = (b & 0xFFF) + 1
                for _ in range(ln):
                    out.append(out[-disp])
    return bytes(out)


def lz10_pakla_literal(d: bytes) -> bytes:
    out = bytearray([0x10, len(d) & 0xFF, (len(d) >> 8) & 0xFF, (len(d) >> 16) & 0xFF])
    p = 0
    n = len(d)
    while p < n:
        chunk = d[p:p + 8]
        out.append(0)  # bit 0 = literal
        out.extend(chunk)
        p += 8
    return bytes(out)


def i4_coz(raw: bytes, h: int, w: int) -> np.ndarray:
    t = np.frombuffer(raw, dtype=np.uint8).reshape(h // 8, w // 8, 8, 4)
    return np.stack([t & 15, t >> 4], axis=-1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w).copy()


def i4_pakla(idx: np.ndarray) -> bytes:
    h, w = idx.shape
    t = idx.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 8, 4, 2)
    raw = (t[..., 0].astype(np.uint8) | (t[..., 1].astype(np.uint8) << 4)).reshape(-1)
    return raw.tobytes()


# ---------------------------------------------------------------- Font
def cell(img, ci):
    r, c = divmod(ci, 32)
    return img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32].copy()


def put_cell(img, ci, a):
    r, c = divmod(ci, 32)
    img[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] = a


def bbox(a):
    ys, xs = np.where(a > 0)
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def vscale_content(content, new_h, dst_top, x0):
    out = np.zeros((32, 32), np.uint8)
    sh, sw = content.shape
    for r in range(new_h):
        sr = int(round(r * (sh - 1) / max(1, new_h - 1)))
        out[dst_top + r, x0:x0 + sw] = content[sr]
    return out


def paste_accent(dst, wm, x0, y0, val=15):
    for yy in range(wm.shape[0]):
        for xx in range(wm.shape[1]):
            if wm[yy, xx]:
                ty, tx = y0 + yy, x0 + xx
                if 0 <= ty < 32 and 0 <= tx < 32:
                    dst[ty, tx] = max(dst[ty, tx], val)


def breve_mask(w=11, h=4):
    m = np.zeros((h, w), bool)
    m[0, 0:2] = True
    m[0, w - 2:w] = True
    m[1, 1:3] = True
    m[1, w - 3:w - 1] = True
    m[2, 2:4] = True
    m[2, w - 4:w - 2] = True
    m[3, 3:w - 3] = True
    return m


def font_legacy_payload():
    ham = FONT_KAYNAK.read_bytes()
    d = bytearray(lz10_coz(ham))
    magic, n, th = struct.unpack_from(">III", d, 0)
    if magic != 0x0020AF30 or n < 8:
        raise ValueError("Beklenmeyen Font.tplp/TPL yapısı")
    io, po = struct.unpack_from(">II", d, th + 8 * 7)
    h, w, fmt, doff = struct.unpack_from(">HHII", d, io)
    if fmt != 0 or (h, w) != (320, 1024):
        raise ValueError(f"7. font görüntüsü beklenenden farklı: {w}x{h} fmt {fmt}")
    size = w * h // 2
    idx7 = i4_coz(bytes(d[doff:doff + size]), h, w)
    src = lambda ci: cell(idx7, ci)
    new = {}
    new[247] = src(229)  # 0xC0 Ç (mevcut büyük Ç)
    new[248] = src(242)  # 0xC1 Ö
    new[249] = src(246)  # 0xC2 Ü
    # 0xC3 ğ: g + breve
    g = src(194)
    paste_accent(g, breve_mask(11, 4), 10, 3)
    new[250] = g
    # 0xC5 Ğ: G dikey sıkıştırılmış + breve
    G = src(168)
    x0, y0, x1, y1 = bbox(G)
    content = G[y0:y1 + 1, x0:x1 + 1]
    base = vscale_content(content, 15, 12, x0)
    paste_accent(base, breve_mask(11, 4), 11, 6)
    new[252] = base
    # 0xC6 ı: i noktasız
    i = src(196)
    i[:13, :] = 0
    new[253] = i
    # 0xC7 İ: Ï tabanı + tek merkez nokta
    pi = src(237)
    dot = pi[5:9, 16:20].copy()
    pi[:10, :] = 0
    pi[5:9, 13:17] = dot
    new[254] = pi
    # 0xC8 ş: s sıkıştırılmış + ç çengeli
    s = src(206)
    x0, y0, x1, y1 = bbox(s)
    content = s[y0:y1 + 1, x0:x1 + 1]
    base = vscale_content(content, 13, 9, x0)
    ced = src(251)
    base[22:27, :] = np.maximum(base[22:27, :], ced[22:27, :])
    new[255] = base
    # 0xC9 Ş: S sıkıştırılmış + Ç çengeli
    S = src(180)
    x0, y0, x1, y1 = bbox(S)
    content = S[y0:y1 + 1, x0:x1 + 1]
    base = vscale_content(content, 14, 8, x0)
    ced = src(229)
    base[22:27, :] = np.maximum(base[22:27, :], ced[22:27, :])
    new[256] = base

    for ci, a in new.items():
        put_cell(idx7, ci, a)
    enc = i4_pakla(idx7)
    assert len(enc) == size
    d[doff:doff + size] = enc
    tplp = lz10_pakla_literal(bytes(d))
    # tur ve doğrula
    assert lz10_coz(tplp) == bytes(d)
    return tplp

def font_payload():
    from font_varliklari import apply
    import font_sayfalar
    ham=FONT_KAYNAK.read_bytes()
    return lz10_pakla_literal(font_sayfalar.yamala(apply(ham,lz10_coz(ham))))

def font_yamala():
    tplp=font_payload()
    hedef = FILES / "Common" / "Font.tplp"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(tplp)
    return hedef


# ---------------------------------------------------------------- Metin
TR_KOD = {
    "Ç": "0xc0", "Ö": "0xc1", "Ü": "0xc2", "ğ": "0xc3",
    "ç": "0xc4", "Ğ": "0xc5", "ı": "0xc6", "İ": "0xc7",
    "ş": "0xc8", "Ş": "0xc9", "ö": "0xd1", "ü": "0xd5",
}
FALLBACK = {"’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", "–": "-", "—": "-", "â": "a", "î": "i", "û": "u", "ô": "o"}


def kelime_kodla(w):
    out = []
    for ch in w:
        if ch in TR_KOD:
            out.append(f"<code v=0x{TR_KOD[ch][2:]}>")
        elif ord(ch) < 128:
            out.append(ch)
        elif ch in FALLBACK:
            out.append(FALLBACK[ch])
        else:
            out.append("?")
    return "".join(out)


def mesaj_uret(paragraflar):
    init_wait = "210"
    hattat = textwrap.wrap
    satirlar = ["<speed cost=0>", f"<wait v={init_wait}>"]
    for pi, para in enumerate(paragraflar):
        satir_list = hattat(para, width=32, break_long_words=False, break_on_hyphens=False)
        if not satir_list:
            satir_list = [""]
        for li, satir in enumerate(satir_list):
            kelimeler = satir.split()
            if not kelimeler:
                continue
            for wi, kel in enumerate(kelimeler):
                kodlu = kelime_kodla(kel)
                wv = max(8, min(60, 5 * len(kel)))
                if kel and kel[-1] in ".,;:!?":
                    wv = min(80, wv + 15)
                if wi == len(kelimeler) - 1:
                    satirlar.append(f"{kodlu}<wait v={wv}><br>")
                else:
                    satirlar.append(f"{kodlu} <wait v={wv}>")
        if pi != len(paragraflar) - 1:
            satirlar.append("<br>")
    satirlar.append("<wait v=120>")
    satirlar.append("<end>")
    return "\r\n".join(satirlar) + "\r\n"


def metin_yamala():
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    tr_map = {}
    for r in rows:
        native=(MSG_KAYNAK/r['FILE']).read_bytes()
        assert native.count(b'\r\n')==native.count(b'\n')==native.count(b'\r')
        try: plain=native.decode('utf-8')
        except UnicodeDecodeError: plain=native.decode('cp932')
        assert re.sub(r'<[^>]*>|\s+','',plain)==re.sub(r'\s+','',r['EN']),r['FILE']
        base = r["FILE"].rsplit(".", 1)[0].rsplit("_", 1)[0]
        tr_map[base] = [p.strip() for p in r["TR"].split("\n\n") if p.strip()]
    hedef_dir = FILES / "Stage" / "Msg"
    hedef_dir.mkdir(parents=True, exist_ok=True)
    yazilan = 0
    for p in sorted(MSG_KAYNAK.glob("*.msg")):
        base = p.stem.rsplit("_", 1)[0]
        if base not in tr_map:
            raise KeyError(f"Çeviri yok: {p.name}")
        icerik = mesaj_uret(tr_map[base])
        (hedef_dir / p.name).write_bytes(icerik.encode("utf-8"))
        yazilan += 1
    return yazilan


def main():
    if not FONT_KAYNAK.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {FONT_KAYNAK}")
    font_yamala()
    adet = metin_yamala()
    riivolution_xml.uret(
        ID6, YAMA, "WarioWare: Smooth Moves Türkçe Yama",
        "Türkçe mesajlar + Font.tplp Türkçe glifleri",
    )
    import program_metni
    program_metni.main()
    dosyalar = sorted(p for p in RI_KLASOR.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar)
    print(f"{adet} mesaj dosyası; toplam {len(dosyalar)} dosya, {toplam / 1024 / 1024:.2f} MB -> {RI_KLASOR}")
    print(f"XML: {YAMA / 'riivolution' / (ID6 + '.xml')}")


if __name__ == "__main__":
    main()
