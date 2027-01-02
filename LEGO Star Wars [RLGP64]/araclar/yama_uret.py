#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""LEGO Star Wars: The Complete Saga [RLGP64] Türkçe yama üreticisi.

- Metin: files/Stuff/Text/<dil>.txt (anahtar "metin", UTF-8) dosyalarındaki
  metinler ceviri/metin_tr.csv çevirisiyle değiştirilir (9 dil dosyası).
- Font: files/Stuff/Text/STARWARS_FONT_NGC.FNT içindeki gömülü 512×512 C8
  doku (palet 256 RGB5A3) ve 177 gliflik tablo düzenlenir; 6 Türkçe glif
  (ğ, Ğ, ı, İ, ş, Ş) mevcut kullanılmayan glif hücrelerinden türetilir,
  charmap'teki sahte Ermeni (U+0531..U+0536) girdileri Türkçe kod
  noktalarına çevrilir.
- Çıktı: yama/riivolution/RLGP64/files/... + RLGP64.xml
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
from pathlib import Path

import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml

ID6 = "RLGP64"
TEMP = Path.home() / "AppData/Local/Temp"
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
TEXT_DIR = KAYNAK / "Stuff" / "Text"
CSV = OYUN / "ceviri" / "metin_tr.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files" / "Stuff" / "Text"

DILLER = ["english", "french", "german", "italian", "spanish",
          "danish", "japanese", "Polish", "Russian"]
EK_TR = {"574": "Sith'in İntikamı"}

# ---------------------------------------------------------------- Font NGC
W = H = 512
TEX_OFF = 0xbc0
TEX_SIZE = W * H
PAL_OFF = 0x40bc0
CHARMAP_OFF = 0x8ac
CHARMAP_N = 179
GLYPH_OFF = 0x60
GLYPH_N = 177


def pal_oku(pal_b: bytes) -> np.ndarray:
    out = np.zeros((256, 4), np.uint8)
    for i in range(256):
        c = struct.unpack_from(">H", pal_b, i * 2)[0]
        if c & 0x8000:
            r, g, b = (c >> 10) & 31, (c >> 5) & 31, c & 31
            out[i] = [r * 255 // 31, g * 255 // 31, b * 255 // 31, 255]
        else:
            r, g, b = (c >> 8) & 15, (c >> 4) & 15, c & 15
            a = (c >> 12) & 7
            out[i] = [r * 17, g * 17, b * 17, a * 255 // 7]
    return out


def font_coz(data: bytes):
    glyphs = []
    for i in range(GLYPH_N):
        x, y, w = struct.unpack_from(">3f", data, GLYPH_OFF + 12 * i)
        glyphs.append([float(x), float(y), float(w)])
    entries = []
    for i in range(CHARMAP_N):
        c, g = struct.unpack_from(">HH", data, CHARMAP_OFF + 4 * i)
        entries.append([c, g])
    raw = np.frombuffer(data[TEX_OFF:TEX_OFF + TEX_SIZE], np.uint8)
    idx = raw.reshape(H // 4, W // 8, 4, 8).transpose(0, 2, 1, 3).reshape(H, W).copy()
    return glyphs, entries, idx


def font_kaydet(data: bytearray, glyphs, entries, idx):
    for i, (x, y, w) in enumerate(glyphs):
        struct.pack_into(">3f", data, GLYPH_OFF + 12 * i, x, y, w)
    for i, (c, g) in enumerate(entries):
        struct.pack_into(">HH", data, CHARMAP_OFF + 4 * i, c, g)
    enc = idx.reshape(H // 4, 4, W // 8, 8).transpose(0, 2, 1, 3).reshape(-1)
    data[TEX_OFF:TEX_OFF + TEX_SIZE] = bytes(enc.astype(np.uint8))


def kutu_al(idx, glyphs, ch_kod, entries):
    g = dict((c, g) for c, g in entries if c).get(ch_kod)
    x, y, w = glyphs[g]
    X, Y, Wd = int(round(x)), int(round(y)), int(round(w))
    return g, idx[Y:Y + 48, X:X + Wd].copy()


def dikey_sikistir(icerik, yeni_h, ust):
    w = icerik.shape[1]
    out = np.full((48, w), 3, np.uint8)
    sh = icerik.shape[0]
    for r in range(yeni_h):
        sr = int(round(r * (sh - 1) / max(1, yeni_h - 1)))
        out[ust + r] = icerik[sr]
    return out


def genislet(mask, r=1):
    out = mask.copy()
    h, w = mask.shape
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx == 0 and dy == 0:
                continue
            sh = np.zeros_like(mask)
            yd = slice(max(0, dy), h + min(0, dy))
            ys = slice(max(0, -dy), h + min(0, -dy))
            xd = slice(max(0, dx), w + min(0, dx))
            xs = slice(max(0, -dx), w + min(0, -dx))
            sh[yd, xd] = mask[ys, xs]
            out |= sh
    return out


def yerlestir(dst, mask, x0, y0, deger):
    h, w = mask.shape
    for yy in range(h):
        ty = y0 + yy
        if ty < 0 or ty >= dst.shape[0]:
            continue
        for xx in range(w):
            tx = x0 + xx
            if 0 <= tx < dst.shape[1] and mask[yy, xx]:
                dst[ty, tx] = deger


def breve_mask(w=14, h=7):
    m = np.zeros((h, w), bool)
    for x in range(w):
        t = (x - (w - 1) / 2) / ((w - 1) / 2)
        yc = 1.0 + 2.6 * (t * t)
        y0 = int(round(yc))
        m[y0:y0 + 2, x] = True
    return m


def isaret_ekle(box, wm, x0, y0, kalinlik=2):
    full = np.zeros(box.shape, bool)
    h, w = wm.shape
    full[y0:y0 + h, x0:x0 + w] = wm
    dm = genislet(full, kalinlik)
    box[dm] = 2
    box[full] = 1


def tr_glifleri_uret(idx, glyphs, entries):
    out = {}
    # ı: i'nin noktasını kaldır, gövdeyi koru
    _, bi = kutu_al(idx, glyphs, ord("i"), entries)
    box = np.full((48, 12), 3, np.uint8)
    top = np.where(bi[14] != 3, 2, 3).astype(np.uint8)
    box[12] = top
    box[13] = top
    box[14:41] = bi[14:41, :12]
    out["ı"] = (box, 12)

    # İ: I'yı 32 satıra sıkıştır, üstüne nokta ekle
    _, bI = kutu_al(idx, glyphs, ord("I"), entries)
    src = np.where((bI != 3).any(axis=1))[0]
    icerik = bI[src.min():src.max() + 1, :]
    box = dikey_sikistir(icerik, 32, 11)[:, :13]
    wm = np.zeros((5, 5), bool)
    wm[:, :] = True
    isaret_ekle(box, wm, 4, 3, 2)
    out["İ"] = (box, 13)

    # ğ: g + breve
    _, bg = kutu_al(idx, glyphs, ord("g"), entries)
    box = bg.copy()
    bm = breve_mask(14, 7)
    isaret_ekle(box, bm, 1, 1, 2)
    out["ğ"] = (box, 30)

    # Ğ: G'yi 32 satıra sıkıştır + breve
    _, bG = kutu_al(idx, glyphs, ord("G"), entries)
    src = np.where((bG != 3).any(axis=1))[0]
    icerik = bG[src.min():src.max() + 1, :]
    box = dikey_sikistir(icerik, 32, 11)[:, :33]
    bm = breve_mask(17, 8)
    isaret_ekle(box, bm, 8, 1, 2)
    out["Ğ"] = (box, 33)

    # ş: s + ç'den çengel
    _, bs = kutu_al(idx, glyphs, ord("s"), entries)
    _, bc = kutu_al(idx, glyphs, ord("ç"), entries)
    box = bs.copy()
    ced = bc[40:48]
    for yy in range(ced.shape[0]):
        for xx in range(ced.shape[1]):
            v = ced[yy, xx]
            if v != 3 and 4 <= xx <= 21:
                ty, tx = 40 + yy, xx + 1
                if 0 <= ty < 48 and 0 <= tx < 27:
                    box[ty, tx] = v
    out["ş"] = (box, 27)

    # Ş: S + Ç'den çengel
    _, bS = kutu_al(idx, glyphs, ord("S"), entries)
    _, bC = kutu_al(idx, glyphs, ord("Ç"), entries)
    box = bS.copy()
    ced = bC[40:48]
    for yy in range(ced.shape[0]):
        for xx in range(ced.shape[1]):
            v = ced[yy, xx]
            if v != 3 and 5 <= xx <= 27:
                ty, tx = 40 + yy, xx
                if 0 <= ty < 48 and 0 <= tx < 34:
                    box[ty, tx] = v
    out["Ş"] = (box, 34)
    return out


# (Türkçe karakter, Unicode, kurban glif id, yeni genişlik)
TR_ATAMA = [
    ("ğ", 0x011F, 137, 30),
    ("Ğ", 0x011E, 170, 33),
    ("ı", 0x0131, 156, 12),
    ("İ", 0x0130, 124, 13),
    ("ş", 0x015F, 153, 27),
    ("Ş", 0x015E, 27, 34),
]
ESKI_ERMENI = [0x0531, 0x0532, 0x0533, 0x0534, 0x0535, 0x0536]


def font_yamala():
    data = bytearray((TEXT_DIR / "STARWARS_FONT_NGC.FNT").read_bytes())
    original=bytes(data)
    glyphs, entries, idx = font_coz(original)
    gl = tr_glifleri_uret(idx, glyphs, entries)
    # charmap'teki sahte Ermeni girdilerini Türkçe kod noktalarına çevir
    for (ch, kod, gid, yeni_w), eski in zip(TR_ATAMA, ESKI_ERMENI):
        idx_e = next(i for i, (c, g) in enumerate(entries) if c == eski)
        entries[idx_e] = [kod, gid]
        box, bw = gl[ch]
        assert bw == yeni_w
        import native_glyphs as E
        box=E.load(original,kod,gid,bw,box)
        x, y, eski_w = glyphs[gid]
        X, Y, EW = int(round(x)), int(round(y)), int(round(eski_w))
        assert box.shape == (48, bw)
        assert bw <= EW
        idx[Y:Y + 48, X:X + EW] = 3
        idx[Y:Y + 48, X:X + bw] = box
        glyphs[gid][2] = float(bw)
    font_kaydet(data, glyphs, entries, idx)
    FILES.mkdir(parents=True, exist_ok=True)
    (FILES / "STARWARS_FONT_NGC.FNT").write_bytes(bytes(data))
    return entries


# ---------------------------------------------------------------- Metin
# Keep original line boundaries, including mixed CRLF/LF and optional inline comments.
SATIR = re.compile(r'^([ \t]*)(\d+)([ \t]+)(.*)$')
ANAHTAR = re.compile(r'^[ \t]*\d+(?:[ \t]+|$)')
KOMUT = re.compile(r'~[^~\r\n]*~~')
TOKEN = re.compile(r'~[^~\r\n]*~~|\[(?:%?[A-Za-z0-9_]+)\]|%(?:[-+0-9.]*[A-Za-z]|%)')


def tr_yukle():
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        assert TOKEN.findall(r["EN"]) == TOKEN.findall(r["TR"]), (r["KEY"], "control token mismatch")
    tr = {r["KEY"]: r["TR"] for r in rows if r["TR"]}
    if len({r["KEY"] for r in rows}) != len(rows):
        raise ValueError("CSV anahtarları yineleniyor")
    tr.update({k: v for k, v in EK_TR.items() if k not in tr})
    return tr


def metin_temizle(yeni, izinli):
    # Button markup is interpreted by the game rather than the font.
    temiz = []
    cursor = 0
    for m in KOMUT.finditer(yeni):
        temiz.append(_glif_temizle(yeni[cursor:m.start()], izinli))
        temiz.append(m.group())
        cursor = m.end()
    temiz.append(_glif_temizle(yeni[cursor:], izinli))
    return "".join(temiz)


def _glif_temizle(yeni, izinli):
    yeni = yeni.replace('"', "'").replace("\\", "/")
    temiz = []
    for ch in yeni:
        if ch in izinli or ch == "~":
            temiz.append(ch)
        elif ch in "–—−":
            temiz.append("-")
        else:
            raise ValueError(f"Fontta olmayan karakter: U+{ord(ch):04X}")
    return "".join(temiz)


def _satir_ayir(line):
    body = line.rstrip("\r\n")
    return body, line[len(body):]


def metin_donustur(ham, tr, izinli, strict=False):
    bom = ham.startswith(b"\xef\xbb\xbf")
    lines = ham.decode("utf-8-sig").splitlines(keepends=True)
    cikti = []
    degisen = 0
    i = 0
    while i < len(lines):
        body, nl = _satir_ayir(lines[i])
        m = SATIR.match(body)
        if not m or not m[4].strip():
            cikti.append(lines[i])
            i += 1
            continue
        key, content = m[2], m[4]
        first = i
        # Broken foreign records can lack opening or closing quotes. Never
        # consume the next numbered record. Genuine multiline records end
        # before another number, comment, or blank line.
        if content.startswith('"'):
            while content.count('"') == 1 and i + 1 < len(lines):
                nextbody, nextnl = _satir_ayir(lines[i + 1])
                if not nextbody.strip() or ANAHTAR.match(nextbody) or nextbody.lstrip().startswith((";", "//")):
                    break
                content += nl + nextbody
                i += 1
                nl = nextnl
        old = "".join(lines[first:i + 1])
        i += 1
        if key not in tr:
            cikti.append(old)
            continue
        # Last quote delimits the value: inner quotes in source prose are
        # data and not a delimiter. Preserve a legitimate trailing comment.
        suffix = ""
        if '"' in content:
            suffix = content[content.rfind('"') + 1:]
            if suffix.strip() and not suffix.lstrip().startswith((";", "//")):
                suffix = re.search(r"[ \t]*$", suffix).group()
        else:
            suffix = re.search(r"[ \t]*$", content).group()
        if strict:
            assert TOKEN.findall(content) == TOKEN.findall(tr[key]), (key, TOKEN.findall(content), TOKEN.findall(tr[key]))
        yeni = metin_temizle(tr[key], izinli)
        rendered = f'{m[1]}{key}{m[3]}"{yeni}"{suffix}{nl}'
        cikti.append(rendered)
        degisen += rendered != old
    out = "".join(cikti).encode("utf-8")
    return ((b"\xef\xbb\xbf" + out) if bom else out), degisen


def metin_yamala(tr, entries_font):
    izinli = set(chr(c) for c, g in entries_font if c) | set("\n\r\t")
    FILES.mkdir(parents=True, exist_ok=True)
    rapor = {}
    # Validate all nine sources in memory before writing any text file.
    outputs = {}
    with (OYUN / "ceviri" / "locale_overrides.csv").open(encoding="utf-8-sig", newline="") as f:
        overrides = list(csv.DictReader(f))
    assert len({(r["locale"], r["KEY"]) for r in overrides}) == len(overrides)
    assert all(r["locale"] in DILLER and r["KEY"] in tr for r in overrides)
    for dil in DILLER:
        name = dil + ".txt"
        local = dict(tr)
        local.update({r["KEY"]:r["TR"] for r in overrides if r["locale"] == dil})
        outputs[name], rapor[dil] = metin_donustur((TEXT_DIR / name).read_bytes(), local, izinli, strict=True)
    for name, out in outputs.items():
        (FILES / name).write_bytes(out)
    return rapor


# main.dol içindeki metinler (dil seçiminden önce görünür): "Nunchuk'u bağlayın" uyarısı ve "English" etiketi.
# "Türkçe" 8 bayt olup yerine sığmadığından Fransızca uyarının yerine yazılır, etiket işaretçisi oraya çevrilir.
BELLEK = [
    '    <memory offset="0x8041cdc8" value="576969204b756d616e64617961204e756e6368756b20656b6c6579696e00" original="436f6e6e65637420746865204e756e6368756b20746f2074686520576969" />',
    '    <memory offset="0x8041cdf0" value="54c3bc726bc3a76500" original="566575696c6c657a20" />',
    '    <memory offset="0x806cfff0" value="8041cdf0" original="806cffe8" />',
]


def bellek_ekle(xml):
    veri = xml.read_bytes()
    nl = b"\r\n" if b"\r\n" in veri else b"\n"
    i = veri.rindex(b"\n", 0, veri.index(b"</patch>")) + 1
    xml.write_bytes(veri[:i] + b"".join(x.encode() + nl for x in BELLEK) + veri[i:])


def main():
    if not TEXT_DIR.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {TEXT_DIR} (önce wii_cek.py ile çıkarın)")
    entries = font_yamala()
    tr = tr_yukle()
    rapor = metin_yamala(tr, entries)
    riivolution_xml.uret(
        ID6, YAMA, "LEGO Star Wars: The Complete Saga Türkçe Yama",
        "Türkçe metinler + STARWARS_FONT_NGC.FNT Türkçe glifleri",
    )
    dosyalar = sorted(p for p in RI_KLASOR.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar)
    print("Değişen satırlar:", rapor)
    print(f"{len(dosyalar)} dosya, {toplam / 1024:.1f} KB -> {RI_KLASOR}")
    bellek_ekle(YAMA / "riivolution" / (ID6 + ".xml"))
    print(f"XML: {YAMA / 'riivolution' / (ID6 + '.xml')}")


if __name__ == "__main__":
    main()
