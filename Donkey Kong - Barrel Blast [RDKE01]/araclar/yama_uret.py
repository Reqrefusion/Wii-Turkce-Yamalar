#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Donkey Kong: Barrel Blast [RDKE01] Türkçe yama üreticisi.

Metin: DATA/files/data/text/*.bin (70 dosya)
  `u32 count` + `count × u32` ofset (değer UTF-16 kod birimi cinsinden,
  gerçek konum = (4+4*count) + 2*ofset) + NUL sonlu UTF-16BE havuzu.
  Dizelerde `FFFF` + komut dizileri ve geliştirici notları bulunur; çeviri
  ceviri/strings.csv (EN -> TR) ile yapılır, ofsetler/havuz yeniden kurulur.

Font: DATA/files/data/text/defaultfont.fnt
  0x00 başlık (0x40 bayt): içinde u16 count = 455.
  0x40: 455 `u16` kod tablosu.
  0x3ce: 456 × 2 bayt metrik (a = sol boşluk, c = bitmap genişliği px);
         tablo 1 fazla girişli: kod[k] -> metrik[k+1] ve bitmap[k].
  0x75e: 2 bayt dolgu (00 00), 0x760'tan itibaren bitmap akışı.
  Bitmap akışı: her kod için sırayla tw = ceil(c/8) adet 96 baytlık blok;
  her blok 8 px × 24 satır (3 adet 8×8 GX I4 tile, satır-major, yüksek
  nibble soldaki piksel); yön ekran yönüyle aynıdır (çevirme yok).
  Ç/ç/Ö/ö/Ü/ü kodları mevcut; ğ, Ğ, ı, İ, ş, Ş yoktur. Eksik 6 harf için
  metinlerde kullanılmayan 6 Yunan/kana kod noktası bu harflere çevrilir,
  metrikleri taban harften kopyalanır ve glifleri taban harften türetilir.

Çıktı: yama/riivolution/RDKE01.xml + 70 .bin + defaultfont.fnt = 71 dosya.
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import struct
import sys
from pathlib import Path

import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "RDKE01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "files" / "data" / "text"
if not KAYNAK.is_dir():
    fallback = Path.home() / "AppData/Local/Temp/opencode/wii/RDKE01/kaynak/files/data/text"
    if fallback.is_dir():
        KAYNAK = fallback
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
TOK = re.compile(r"⟦([0-9A-F]+)⟧")
TRKOD = {"ğ": 0x011F, "Ğ": 0x011E, "ı": 0x0131, "İ": 0x0130, "ş": 0x015F, "Ş": 0x015E}
TR_SIRA = ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]
TR_TABAN = {"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"}


# ---------------------------------------------------------------- metin
# Komut parametreleri sıfır veya yazdırılabilir karakter içerebilir.
# 001E: simge kimliği ve iki ayar; 0011: oyuncu indeksi.
COMMAND_UNITS = {0x000D: 2, 0x000C: 2, 0x0004: 2, 0x0011: 3,
                 0x0006: 3, 0x0007: 3, 0x0009: 3, 0x001E: 5}
DEBUG_FILES = {"allfont.bin", "testtext_jp.bin"}


def _string_end(blob, start, limit):
    i = start
    while i < limit:
        v = blob[i]
        if v == 0:
            return i
        if v == 0xFFFF:
            if i + 1 >= limit or blob[i + 1] not in COMMAND_UNITS:
                raise ValueError(f"Bilinmeyen veya eksik metin komutu: {i}")
            n = COMMAND_UNITS[blob[i + 1]]
            if i + n > limit:
                raise ValueError("Metin komutu dize sınırını aşıyor")
            i += n
        else:
            i += 1
    raise ValueError("Dize NUL ile sonlanmıyor")


def parse_file(b: bytes):
    if len(b) < 4:
        raise ValueError("Eksik metin başlığı")
    cnt = struct.unpack_from(">I", b, 0)[0]
    base = 4 + 4 * cnt
    if base > len(b) or (len(b) - base) % 2:
        raise ValueError("Geçersiz metin havuzu")
    offs = list(struct.unpack_from(">%dI" % cnt, b, 4))
    blob = list(struct.unpack_from(">%dH" % ((len(b) - base) // 2), b, base))
    if offs != sorted(set(offs)) or any(o >= len(blob) for o in offs):
        raise ValueError("Geçersiz dize ofsetleri")
    strings = []
    for i, o in enumerate(offs):
        limit = offs[i + 1] if i + 1 < cnt else len(blob)
        end = _string_end(blob, o, limit)
        strings.append(blob[o:end])
    return cnt, offs, blob, strings


def disp(us):
    out = []
    i = 0
    n = len(us)
    while i < n:
        u = us[i]
        if u == 0xFFFF:
            if i + 1 >= n or us[i + 1] not in COMMAND_UNITS:
                raise ValueError("Eksik veya bilinmeyen metin komutu")
            cmd = us[i + 1]
            ln = COMMAND_UNITS[cmd]
            if i + ln > n:
                raise ValueError("Eksik metin komut parametresi")
            if cmd == 0x000D:
                out.append("\n")
            else:
                out.append("⟦" + "".join("%04X" % x for x in us[i:i + ln]) + "⟧")
            i += ln
        elif 0x20 <= u < 0x7F:
            out.append(chr(u))
            i += 1
        else:
            j = i + 1
            while j < n and not (0x20 <= us[j] < 0x7F) and us[j] != 0xFFFF:
                j += 1
            out.append("⟦" + "".join("%04X" % x for x in us[i:j]) + "⟧")
            i = j
    return "".join(out)


def pack_text_file(b: bytes, tr_map: dict[str, str]) -> bytes:
    """Yalnız gerçek dizeleri değiştir; önek, NUL ve geliştirici notlarını koru."""
    cnt, offs, blob, strings = parse_file(b)
    if not cnt:
        return b
    newblob = list(blob[:offs[0]])
    newoffs = []
    for i, (o, us) in enumerate(zip(offs, strings)):
        limit = offs[i + 1] if i + 1 < cnt else len(blob)
        src = disp(us)
        tr = tr_map.get(src, src)
        # Satır sonu ayrı yazılsa da tüm diğer komut baytları aynen kalmalı.
        cmd = lambda t: re.findall(r"⟦FFFF[0-9A-F]+⟧|<[A-Z][A-Z0-9_]*>|%[a-zA-Z]", t)
        if cmd(src) != cmd(tr) or src.count("\n") != tr.count("\n"):
            raise ValueError(f"Kontrol komutu/satır sayısı değişti: {src[:60]!r}")
        target = undisp(tr)
        newoffs.append(len(newblob))
        newblob += target + blob[o + len(us):limit]
    out = struct.pack(">I", cnt) + struct.pack(">%dI" % cnt, *newoffs)
    out += struct.pack(">%dH" % len(newblob), *newblob)
    # Yeniden ayrıştır ve her dizeyi doğrula. Parametre içindeki sıfır geçerlidir.
    _, _, _, check = parse_file(out)
    if check != [undisp(tr_map.get(disp(u), disp(u))) for u in strings]:
        raise ValueError("Metin paketi doğrulaması başarısız")
    return out


def undisp(s: str):
    out = []
    i = 0
    for m in TOK.finditer(s):
        for ch in s[i:m.start()]:
            out += [0xFFFF, 0x000D] if ch == "\n" else [ord(ch)]
        h = m.group(1)
        out += [int(h[k:k + 4], 16) for k in range(0, len(h), 4)]
        i = m.end()
    for ch in s[i:]:
        out += [0xFFFF, 0x000D] if ch == "\n" else [ord(ch)]
    return out


def tr_temiz(s: str) -> str:
    rep = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-",
           "\u2014": "-", "\u2026": "...", "\u00a0": " ", "\u200b": ""}
    for a, b in rep.items():
        s = s.replace(a, b)
    return s


# ---------------------------------------------------------------- font
def tw_of(c: int) -> int:
    return (c + 7) // 8


def font_oku(b: bytes):
    nc = struct.unpack_from(">H", b, 0)[0]
    codes = list(struct.unpack_from(">%dH" % nc, b, 0x40))
    mstart = 0x40 + 2 * nc
    nmet = nc + 1
    mraw = b[mstart:mstart + 2 * nmet]
    met = [(mraw[2 * i], mraw[2 * i + 1]) for i in range(nmet)]
    p = mstart + 2 * nmet
    padend = 0x760
    assert p <= padend
    pad = b[p:padend]
    start = padend
    cur = 0
    glyphs = []
    for k in range(nc):
        tw = tw_of(met[k + 1][1])
        if tw == 0:
            glyphs.append(None)
            continue
        assert len(b) >= start + (cur + tw) * 96
        p0 = start + cur * 96
        m = np.zeros((24, tw * 8), np.uint8)
        for ty in range(3):
            for tx in range(tw):
                off = p0 + (ty * tw + tx) * 32
                for y in range(8):
                    for x in range(8):
                        byte = b[off + y * 4 + x // 2]
                        m[ty * 8 + y, tx * 8 + x] = ((byte >> 4) if x % 2 == 0 else (byte & 15)) * 17
        glyphs.append(m)
        cur += tw
    end = start + cur * 96
    return b[:0x40], codes, met, pad, glyphs, end


def font_yaz(header: bytes, codes, met, pad: bytes, glyphs) -> bytes:
    out = bytearray(header)
    for c in codes:
        out += struct.pack(">H", c)
    for a, c in met:
        out += bytes([a, c])
    out += pad
    for k, m in enumerate(glyphs):
        tw = tw_of(met[k + 1][1])
        if tw == 0:
            continue
        assert m is not None and m.shape == (24, tw * 8), (k, None if m is None else m.shape, tw)
        for ty in range(3):
            for tx in range(tw):
                for y in range(8):
                    for x in range(0, 8, 2):
                        v1 = int(m[ty * 8 + y, tx * 8 + x]) // 17
                        v2 = int(m[ty * 8 + y, tx * 8 + x + 1]) // 17
                        out.append(((v1 & 15) << 4) | (v2 & 15))
    return bytes(out)


def _bos(w):
    return np.zeros((24, w), np.uint8)


def _sutun(veri, x):
    return [int(v) for v in veri.get(x, [])]


def tr_glyf(taban: np.ndarray, ch: str) -> np.ndarray:
    """Taban glif matrisinden (24 × tw*8) Türkçe harfi türet."""
    m = taban.copy()
    h, w = m.shape
    if ch == "ı":
        # i'nin gövdesi satır 10-19; noktayı (satır 4-9) kaldır, gövdeyi 8'e uzat
        govde = m[10:20].copy()
        m[:] = 0
        m[8:9] = govde[0:1]
        m[9:10] = govde[0:1]
        m[10:20] = govde
    elif ch == "İ":
        # I gövdesi satır 4-19; 0-2 arasına nokta ekle (ortalanmış)
        m[:] = 0
        m[4:20] = taban[4:20]
        dot = [
            [0, 17, 68, 85, 51, 0, 0],
            [0, 85, 119, 153, 119, 68, 0],
            [0, 68, 119, 136, 85, 34, 0],
        ]
        for y, row in enumerate(dot):
            for x, v in enumerate(row):
                if x < w:
                    m[y, x] = max(m[y, x], v)
    elif ch == "ğ":
        # g: gövde 8-23; satır 2-5'e breve
        breve = [
            {2: 85, 3: 119, 8: 119, 9: 85},
            {2: 119, 3: 153, 4: 85, 7: 85, 8: 153, 9: 119},
            {3: 68, 4: 102, 5: 119, 6: 119, 7: 102, 8: 68},
            {4: 34, 5: 85, 6: 85, 7: 34},
        ]
        base = taban.copy()
        m[:] = base
        for dy, row in enumerate(breve):
            for x, v in row.items():
                if 0 <= x < w:
                    m[2 + dy, x] = max(m[2 + dy, x], v)
    elif ch == "Ğ":
        # G: gövde 4-19; satır 0-2'ye breve
        breve = [
            {4: 68, 5: 119, 9: 119, 10: 85},
            {4: 119, 5: 153, 6: 102, 8: 102, 9: 153, 10: 119},
            {5: 68, 6: 102, 7: 119, 8: 102, 9: 68},
        ]
        for dy, row in enumerate(breve):
            for x, v in row.items():
                if 0 <= x < w:
                    m[dy, x] = max(m[dy, x], v)
    elif ch in ("ş", "Ş"):
        # s: gövde 8-19, S: gövde 4-19; satır 20-23'e çengel
        ced = [
            {0: 51, 1: 119, 2: 170, 3: 238, 4: 170, 5: 102},
            {0: 34, 1: 102, 2: 119, 3: 170, 4: 119, 5: 85},
            {0: 17, 1: 85, 2: 119, 3: 119, 4: 85, 5: 34},
            {1: 34, 2: 85, 3: 85, 4: 34},
        ]
        xoff = 4 if ch == "ş" else 5
        for dy, row in enumerate(ced):
            for x, v in row.items():
                xx = xoff + x
                if 0 <= xx < w:
                    m[20 + dy, xx] = max(m[20 + dy, xx], v)
    else:
        raise ValueError(ch)
    return m


def font_turkce(b: bytes, kullanilan: set[int]):
    header, codes, met, pad, glyphs, end = font_oku(b)
    if end != len(b):
        raise ValueError(f"font boyut uyuşmuyor: {end} != {len(b)}")
    idx = {c: k for k, c in enumerate(codes)}
    if all(k in idx for k in TRKOD.values()):
        return b, []
    # 6 kullanılmayan, ASCII/TR olmayan kod seç (önce Yunan harfleri)
    adaylar = []
    for k, c in enumerate(codes):
        if c in kullanilan or c in TRKOD.values() or 0x20 <= c < 0x7F:
            continue
        if glyphs[k] is None:
            continue
        adaylar.append(k)
    adaylar.sort(key=lambda k: (0 if 0x391 <= codes[k] <= 0x3C9 else 1, k))
    if len(adaylar) < 6:
        raise ValueError(f"Yeterli boş kod yok: {len(adaylar)}")
    sec = adaylar[:6]
    rapor = []
    for k, ch in zip(sec, TR_SIRA):
        base_ch = TR_TABAN[ch]
        bk = idx[ord(base_ch)]
        from font_varliklari import load
        metric, yeni = load(b,k,codes[k],TRKOD[ch],ord(base_ch),met[k+1],kullanilan)
        codes[k] = TRKOD[ch]
        met[k + 1] = metric
        glyphs[k] = yeni
        rapor.append((hex(codes[k]), base_ch))
    out = font_yaz(header, codes, met, pad, glyphs)
    from font_varliklari import verify
    assert verify(b,out,kullanilan)==6
    return out, rapor


# ---------------------------------------------------------------- Ana
def main():
    if not KAYNAK.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    tr_map = {r["EN"]: tr_temiz(r["TR"]) for r in rows}
    # All source strings (including debug rows) must have an exact CSV key.
    source_keys = {disp(u) for path in KAYNAK.glob("*.bin") for u in parse_file(path.read_bytes())[3]}
    if len(tr_map) != len(rows) or source_keys != set(tr_map):
        raise ValueError("CSV key set differs from native source")
    tr_kodlari: set[int] = set()
    for v in tr_map.values():
        tr_kodlari.update(undisp(v))
    print(f"CSV: {len(rows)} benzersiz metin")

    (FILES / "data" / "text").mkdir(parents=True, exist_ok=True)

    kullanilan: set[int] = set()
    bin_files = sorted(KAYNAK.glob("*.bin"))
    for p in bin_files:
        b = p.read_bytes()
        if p.name in DEBUG_FILES:
            # Glif/komut test verileri oyun diyalogu değildir; bayt düzeyinde koru.
            out = b
        else:
            out = pack_text_file(b, tr_map)
            _, _, _, strings = parse_file(b)
            for us in strings:
                tr = tr_map.get(disp(us), disp(us))
                for ch in TOK.sub("", tr):
                    kullanilan.add(ord(ch))
        (FILES / "data" / "text" / p.name).write_bytes(out)
    print(f"  {len(bin_files)} metin dosyası yazıldı")

    fb = (KAYNAK / "defaultfont.fnt").read_bytes()
    yeni_fb, rapor = font_turkce(fb, kullanilan)
    (FILES / "data" / "text" / "defaultfont.fnt").write_bytes(yeni_fb)
    print(f"  defaultfont.fnt: {len(fb)} -> {len(yeni_fb)} bayt, eklenen: {rapor}")

    riivolution_xml.uret(
        ID6, YAMA, "Donkey Kong: Barrel Blast Türkçe Yama",
        "Türkçe metinler (data/text/*.bin) + defaultfont.fnt Türkçe glifleri (ğ, Ğ, ı, İ, ş, Ş)",
    )
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
