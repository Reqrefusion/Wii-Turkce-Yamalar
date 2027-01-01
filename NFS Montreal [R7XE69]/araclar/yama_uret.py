#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wii Türkçe yama üreticisi — R7XE69 Need for Speed: Nitro.

Kaynak (geçici): %TEMP%\\opencode\\wii\\R7XE69\\kaynak\\DATA\\files
  LANGUAGES/English_Global.bin : EA "Global" metin tablosu
    başlık 0x24 bayt: [0x39000, h1, n, 0x1c, h4]; ardından n adet (u32 hash,
    u32 offset) kaydı; havuz 0x24+n*8 adresinden başlar. Labels_Global.bin
    aynı hash sırasındaki anahtar adlarını taşır.
  ceviri/English_Global.csv (ID, KEY, EN, TR) ile metinler Türkçe'ye çevrilir.
    Türkçe karakterler tek baytlık metin kodlamasında boş 0x87..0x8C
    kodlarına eşlenir (sırasıyla ğ Ğ ı İ ş Ş); fonta bu kodlarla glif eklenir.

  GLOBAL/GLOBALB.BUN : 8 bayt başlıklı (id, size) parça listesi.
    0xb3300000 TPK (GlobalTextures.tpk) içinde üç font atlası (512x256,
    GX I4 8x8 kutucuklu, 4bpp paletli) ve 0x30201 FEngFontDef parçaları
    içinde FNTG (EA FntG) metrik tabloları vardır. Her fonta 6 Türkçe glif
    (ğ, Ğ, ı, İ, ş, Ş => 0x87..0x8C) eklenir; dosya boyu büyümeden boş atlas
    alanına çizilir, FNTG kayıt tablosuna 6 kayıt eklenir, kern tablosu kayar.
  GLOBAL/GlobalB.lzc : GLOBALB.BUN'un JDLZ sıkıştırılmış kopyası; yeniden
    sıkıştırılır (oyun hangisini yüklerse ikisi de güncel olsun).

Çıktı: yama/riivolution/R7XE69.xml + files/LANGUAGES/English_Global.bin
       + files/GLOBAL/GLOBALB.BUN + files/GLOBAL/GlobalB.lzc
"""
from __future__ import annotations

import csv
import os
import argparse
import re
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "R7XE69"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KOK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KOK.is_dir():
    KOK = Path.home() / "AppData/Local/Temp/opencode/wii" / ID6 / "kaynak/DATA/files"
LANG = KOK / "LANGUAGES"
BUN = KOK / "GLOBAL" / "GLOBALB.BUN"
CSV = OYUN / "ceviri" / "English_Global.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6

TR_KOD = {"ğ": 0x87, "Ğ": 0x88, "ı": 0x89, "İ": 0x8A, "ş": 0x8B, "Ş": 0x8C}
TR_SIRA = "ğĞıİşŞ"

# Font atlası: TPK veri parçası başlangıcına göre piksel tabanı kayması
ATLAS_KAYMA = 0x4478


# --------------------------------------------------------------------------
# Global.bin metin tablosu
# --------------------------------------------------------------------------
def global_oku(ham: bytes):
    magic, h1, n, h3, h4 = struct.unpack_from("<5I", ham, 0)
    if magic != 0x39000 or n <= 0:
        raise ValueError("Global.bin başlığı beklenmedik")
    base = 0x24 + n * 8
    ent = [struct.unpack_from("<II", ham, 0x24 + i * 8) for i in range(n)]
    return h1, n, base, ent


def tr_bayt(metin: str) -> bytes:
    out = bytearray()
    for ch in metin:
        if ch in TR_KOD:
            out.append(TR_KOD[ch])
        else:
            try:
                out.extend(ch.encode("latin-1"))
            except UnicodeEncodeError as e:
                raise ValueError(f"TR kodlanamayan karakter {ch!r}: {metin!r}") from e
    return bytes(out)


def dil_isle(ham: bytes, rows: list[dict]) -> tuple[bytes, dict]:
    h1, n, base, ent = global_oku(ham)
    if len(rows) != n:
        raise ValueError(("CSV satır sayısı", len(rows), n))
    chunk_end = h1 + 8
    assert base < chunk_end <= len(ham)
    # havuzdaki her kaydın metnini oku ve CSV ile karşılaştır
    def oku(off):
        assert 0 <= off < chunk_end - base
        e = ham.find(b"\0", base + off, chunk_end)
        assert e >= base + off
        return ham[base + off:e]

    # benzersiz offset sırasına göre yeni havuz üret (aynı offset paylaşılabilir)
    yeni = bytearray()
    yeni_off = {}
    yeni_metin = {}
    sig = lambda x: re.findall(r"%(?:\d+|[sdif]|%)|[\x01-\x1f\x7f-\x9f]|\^", x)
    for i, (h, off) in enumerate(ent):
        r = rows[i]
        if int(r["ID"]) != i:
            raise ValueError(("CSV ID sırası", i, r["ID"]))
        eski = oku(off)
        if eski != r["EN"].encode("latin-1","strict"):
            raise ValueError(("EN uyuşmuyor",i,eski[:40]))
        assert sig(r["EN"]) == sig(r["TR"]), (i,r["KEY"],"kontrol sırası")
        translated = tr_bayt(r["TR"])
        assert not any(0x87 <= ord(ch) <= 0x8c for ch in r["TR"]), (i,"çakışan kod")
        if off not in yeni_off:
            yeni_off[off] = len(yeni)
            yeni_metin[off] = translated
            yeni += translated + b"\0"
        elif yeni_metin[off] != translated:
            raise ValueError(("ortak kaynak ofseti farklı TR",i))
    # tablo ve metin havuzu
    tablo = bytearray(ham[:0x24])
    for h, off in ent:
        tablo += struct.pack("<II", h, yeni_off[off])
    # EA 0x39000 chunk has size at +4. The next native chunk originally
    # starts on a 32-byte boundary; retain its alignment and all tail bytes.
    max_end = max(base + off + len(oku(off)) + 1 for _, off in ent)
    assert max_end <= chunk_end and not any(ham[max_end:chunk_end])
    assert chunk_end % 32 == 0
    kuyruk = ham[chunk_end:]
    padding = (-(base + len(yeni))) % 32
    yeni += bytes(padding)
    out = bytearray(tablo) + yeni + kuyruk
    yeni_h1 = base + len(yeni) - 8
    struct.pack_into("<I", out, 4, yeni_h1)
    rapor = {"kayit": n, "eski_pool": chunk_end-base, "yeni_pool": len(yeni),
             "kuyruk": len(kuyruk), "h1": hex(yeni_h1), "dolgu": padding}
    return bytes(out), rapor


# --------------------------------------------------------------------------
# JDLZ (EA) sıkıştırma / açma
# --------------------------------------------------------------------------
def jdlz_ac(veri: bytes) -> bytes:
    if veri[:4] != b"JDLZ" or veri[4] != 2:
        raise ValueError("JDLZ değil")
    boyut, sik_boyut = struct.unpack_from("<II", veri, 8)
    if sik_boyut != len(veri):
        raise ValueError(("JDLZ boyut", sik_boyut, len(veri)))
    p = 16
    out = bytearray()
    f1 = f2 = 1
    n = len(veri)
    while p < n and len(out) < boyut:
        if f1 == 1:
            f1 = veri[p] | 0x100; p += 1
        if f2 == 1:
            f2 = veri[p] | 0x100; p += 1
        if f1 & 1:
            if f2 & 1:
                ln = (((veri[p] & 0xF0) << 4) | veri[p + 1]) + 3
                dist = (veri[p] & 0x0F) + 1
            else:
                ln = (veri[p] & 0x1F) + 3
                dist = (((veri[p] & 0xE0) << 3) | veri[p + 1]) + 17
            p += 2
            if dist > len(out):
                raise ValueError("JDLZ mesafe taşması")
            for _ in range(ln):
                out.append(out[-dist])
            f2 >>= 1
        else:
            out.append(veri[p]); p += 1
        f1 >>= 1
    if len(out) != boyut:
        raise ValueError(("JDLZ açılmış boyut", len(out), boyut))
    return bytes(out)


def jdlz_sik(veri: bytes) -> bytes:
    """zombie28 JDLZ sıkıştırıcının Python uyarlaması."""
    n = len(veri)
    out = bytearray(n + (n + 7) // 8 + 32)
    out[0:4] = b"JDLZ"; out[4] = 2; out[5] = 0x10
    struct.pack_into("<I", out, 8, n)
    op = 16
    f1pos = op; op += 1
    f2pos = op; op += 1
    f1 = f2 = 0
    b1 = 2; b2 = 1
    out[op] = veri[0]; op += 1
    pos = 1
    hash_pos = {}  # 3 bayt -> son konum
    MAXD = 2064
    while pos < n:
        best_len = 2
        best_dist = 0
        if pos + 3 <= n:
            key = veri[pos:pos + 3]
            mp = hash_pos.get(key, -1)
            hash_pos[key] = pos
            if mp >= 0 and pos - mp <= MAXD:
                dist = pos - mp
                limit = 4098 if dist <= 16 else 34
                maxl = min(n - pos, limit)
                if maxl > best_len:
                    ml = 0
                    while ml < maxl and veri[pos + ml] == veri[pos - dist + ml]:
                        ml += 1
                    if ml > best_len:
                        best_len = ml; best_dist = dist
        if best_len >= 3:
            f1 |= b1
            la = best_len - 3
            if best_dist < 17:
                f2 |= b2
                out[op] = ((best_dist - 1) & 0x0F) | ((la >> 4) & 0xF0)
                out[op + 1] = la & 0xFF
            else:
                da = best_dist - 17
                out[op] = (la & 0x1F) | ((da >> 3) & 0xE0)
                out[op + 1] = da & 0xFF
            op += 2
            pos += best_len
            b2 <<= 1
        else:
            out[op] = veri[pos]; op += 1
            pos += 1
        b1 <<= 1
        if b1 == 256:
            out[f1pos] = f1; f1 = 0
            f1pos = op; op += 1; b1 = 1
        if b2 == 256:
            out[f2pos] = f2; f2 = 0
            f2pos = op; op += 1; b2 = 1
    if b2 > 1:
        out[f2pos] = f2
    elif f2pos == op - 1:
        op = f2pos
    if b1 > 1:
        out[f1pos] = f1
    elif f1pos == op - 1:
        op = f1pos
    struct.pack_into("<I", out, 12, op)
    return bytes(out[:op])


# --------------------------------------------------------------------------
# FNTG ve atlas
# --------------------------------------------------------------------------
def gx_coz(ham: bytes) -> list[list[int]]:
    """512x256 GX I4 (8x8 kutucuk) -> 256 satır x 512 sütun nibble değerleri."""
    img = [[0] * 512 for _ in range(256)]
    for ty in range(32):
        for tx in range(64):
            blk = ham[(ty * 64 + tx) * 32:(ty * 64 + tx) * 32 + 32]
            for ry in range(8):
                row = img[ty * 8 + ry]
                for rx in range(0, 8, 2):
                    b = blk[ry * 4 + rx // 2]
                    row[tx * 8 + rx] = b >> 4
                    row[tx * 8 + rx + 1] = b & 15
    return img


def gx_yaz(ham: bytearray, img: list[list[int]]) -> None:
    for ty in range(32):
        for tx in range(64):
            base = (ty * 64 + tx) * 32
            for ry in range(8):
                row = img[ty * 8 + ry]
                for rx in range(0, 8, 2):
                    ham[base + ry * 4 + rx // 2] = ((row[tx * 8 + rx] & 15) << 4) | (row[tx * 8 + rx + 1] & 15)


def fntg_oku(fntg: bytes):
    if fntg[:4] != b"FNTG":
        raise ValueError("FNTG değil")
    count = struct.unpack_from(">H", fntg, 0x0A)[0]
    chartbl, kerntbl = struct.unpack_from(">II", fntg, 0x14)
    recs = [struct.unpack_from(">HBBHHbbbBHH", fntg, chartbl + i * 16) for i in range(count)]
    return chartbl, kerntbl, recs


def rec_pak(rec) -> bytes:
    idx, w, h, u, v, pad, xoff, yoff, z, k0, adv = rec
    return struct.pack(">HBBHHbbbBHH", idx, w, h, u, v, pad, xoff, yoff, z, k0, adv)


def bolge(rect, x0, y0, w, h, bg):
    """rect'in (x,y,w,h) içine bg ile dolu canvas döndür."""
    return [[bg] * w for _ in range(h)]


def kopya(img, rec):
    idx, w, h, u, v, *_ = rec
    return [img[v + y][u:u + w] for y in range(h)]


def glif_yap(img, recs, bg, tr_harf: str, fnt_font: str):
    """Türkçe glifin (piksel matrisi, w, h, xoff, yoff, advance) üretimi."""
    G = {r[0]: r for r in recs}

    def donor(ch):
        return G[ord(ch)]

    def bm(ch):
        return kopya(img, donor(ch))

    ink = 2 if bg == 15 else 15

    def yerlestir(canvas, src, dx, dy):
        for yy, row in enumerate(src):
            for xx, v in enumerate(row):
                if v != bg and 0 <= dy + yy < len(canvas) and 0 <= dx + xx < len(canvas[0]):
                    canvas[dy + yy][dx + xx] = v

    if tr_harf == "ı":
        r = donor("i"); b = bm("i")
        # nokta ile gövde arasındaki boş satırı bul
        gap = 0
        while gap < r[2] and any(v != bg for v in b[gap]):
            gap += 1
        while gap < r[2] and all(v == bg for v in b[gap]):
            gap += 1
        govde = b[gap:]
        h = len(govde)
        return govde, r[1], h, r[6], r[7] + gap, r[10]
    if tr_harf == "İ":
        r = donor("I"); b = bm("I")
        w = r[1]
        d = max(3, (w + 1) // 2)
        gap = 1
        h = d + gap + r[2]
        c = [[bg] * w for _ in range(h)]
        xoff = r[6]
        # nokta: gövde merkezine hizalı dolu yuvarlak
        cx = (w - 1) / 2.0
        yarı = max(1, d // 2)
        for yy in range(d):
            for xx in range(w):
                dx = xx - cx
                dy = yy - (d - 1) / 2.0
                if (dx / max(1.0, yarı)) ** 2 + (dy / max(1.0, d / 2.0)) ** 2 <= 1.0:
                    c[yy][xx] = ink
        yerlestir(c, b, 0, d + gap)
        yoff = 1 - (d + gap)
        return c, w, h, xoff, yoff, r[10]
    if tr_harf == "ğ":
        r = donor("g"); b = bm("g")
        bh = 8
        gap = 0
        w = max(r[1], bh * 2)
        h = bh + gap + r[2]
        c = [[bg] * w for _ in range(h)]
        _breve(c, w, 0, 0, bh * 2, bh, bg, ink)
        yerlestir(c, b, (w - r[1]) // 2, bh + gap)
        yoff = r[7] - bh - gap  # g'nin dikey konumu korunur
        return c, w, h, r[6], yoff, r[10]
    if tr_harf == "Ğ":
        r = donor("G"); b = bm("G")
        bh = 8
        gap = 1
        w = max(r[1], bh * 2)
        h = bh + gap + r[2]
        c = [[bg] * w for _ in range(h)]
        _breve(c, w, 0, 0, bh * 2, bh, bg, ink)
        yerlestir(c, b, (w - r[1]) // 2, bh + gap)
        yoff = r[7] - bh - gap
        return c, w, h, r[6], yoff, r[10]
    if tr_harf in ("ş", "Ş"):
        taban = "s" if tr_harf == "ş" else "S"
        ced = "ç" if tr_harf == "ş" else "Ç"
        r = donor(taban); b = bm(taban)
        rc = donor(ced); bc = bm(ced)
        bh = rc[2] - r[2]  # ç/Ç ile taban arasındaki fark = kuyruk yüksekliği
        kuyruk = bc[-bh:]
        w = max(r[1], rc[1])
        h = r[2] + bh
        c = [[bg] * w for _ in range(h)]
        yerlestir(c, b, (w - r[1]) // 2, 0)
        yerlestir(c, kuyruk, (w - rc[1]) // 2, r[2])
        return c, w, h, r[6], r[7], r[10]
    raise ValueError(tr_harf)


def _breve(c, w, x0, y0, bw, bh, bg, ink):
    t = max(1, bh // 4)
    xo = x0 + (w - bw) // 2
    for x in range(bw):
        tpos = x / max(1, bw - 1)
        k = abs(tpos - 0.5) * 2.0
        yc = int(round((1.0 - k ** 2.2) * (bh - t)))
        for y in range(yc, min(bh, yc + t)):
            if 0 <= x0 + x < len(c[0]) and y0 + y < len(c):
                c[y0 + y][xo + x] = ink


def en_buyuk_bos_dikdortgen(img, recs, bg):
    # mevcut glif kutularını işaretle
    mask = [[False] * 512 for _ in range(256)]
    for idx, w, h, u, v, *_ in recs:
        if w and h:
            for y in range(v, v + h):
                for x in range(u, u + w):
                    if 0 <= y < 256 and 0 <= x < 512:
                        mask[y][x] = True
    # en büyük boş dikdörtgen (histogram)
    yuk = [0] * 512
    en = (0, 0, 0, 0, 0)
    for y in range(256):
        for x in range(512):
            yuk[x] = yuk[x] + 1 if not mask[y][x] else 0
        st = []
        for x in range(513):
            hh = yuk[x] if x < 512 else 0
            start = x
            while st and st[-1][1] > hh:
                sx, sh = st.pop()
                alan = sh * (x - sx)
                if alan > en[0] and sh >= 30 and x - sx >= 100:
                    en = (alan, sx, y - sh + 1, x - sx, sh)
                start = sx
            if not st or st[-1][1] < hh:
                st.append((start, hh))
    return en[1], en[2], en[3], en[4]


def font_isle(ad: str, fntg: bytes, atlas: bytearray, img, bg: int):
    """6 Türkçe glifi atlasa çizer ve yeni FNTG baytlarını döndürür."""
    chartbl, kerntbl, recs = fntg_oku(fntg)
    rx, ry, rw, rh = en_buyuk_bos_dikdortgen(img, recs, bg)
    if rw < 60 or rh < 30:
        raise ValueError((ad, "boş atlas alanı yetersiz", rx, ry, rw, rh))
    yeni_recs = []
    cur = rx + 1
    for harf, kod in zip(TR_SIRA, [0x87, 0x88, 0x89, 0x8A, 0x8B, 0x8C]):
        if ad == "bold" and harf in "ğ":
            pass
        # fonta özgü dikey konum: yoff'lar donör kayıtlardan türetilir
        c, w, h, xoff, yoff, adv = glif_yap(img, recs, bg, harf, ad)
        if cur + w > rx + rw:
            raise ValueError((ad, "glif sığmadı", harf, cur, w, rx + rw))
        record=[kod,w,h,cur,ry,0,xoff,yoff,0,0,adv]
        from native_font_inputs import editable
        c=editable(ad,harf,fntg,bytes(atlas),record,c)
        # atlasa yaz
        for yy in range(h):
            for xx in range(w):
                img[ry + yy][cur + xx] = c[yy][xx]
        yeni_recs.append(record)
        cur += w + 2
    # kayıtları kod sırasına göre birleştir
    tum = [list(r) for r in recs] + yeni_recs
    tum.sort(key=lambda r: r[0])
    tablo = b"".join(rec_pak(tuple(r)) for r in tum)
    yeni_fntg = bytearray(fntg[:chartbl]) + tablo + fntg[kerntbl:]
    # başlık alanları: glif sayısı ve kern tablosu ofseti
    struct.pack_into(">H", yeni_fntg, 0x0A, len(tum))
    struct.pack_into(">I", yeni_fntg, 0x18, kerntbl + (len(tum) - len(recs)) * 16)
    return bytes(yeni_fntg), {"ad": ad, "bos": (rx, ry, rw, rh), "glif": [(hex(r[0]), r[1], r[2], r[3], r[4], r[6]) for r in yeni_recs]}


# --------------------------------------------------------------------------
# BUN (parça listesi)
# --------------------------------------------------------------------------
def bun_parcala(ham: bytes):
    parcalar = []
    p = 0
    while p + 8 <= len(ham):
        a, c = struct.unpack_from("<II", ham, p)
        if p + 8 + c > len(ham):
            raise ValueError(("BUN parça taşması", hex(p), hex(a), hex(c)))
        parcalar.append([a, bytearray(ham[p + 8:p + 8 + c])])
        p += 8 + c
    if p != len(ham):
        raise ValueError(("BUN son artık", hex(p), hex(len(ham))))
    return parcalar


def bun_birlestir(parcalar) -> bytes:
    out = bytearray()
    for a, payload in parcalar:
        out += struct.pack("<II", a, len(payload)) + payload
    return bytes(out)


def bun_isle(ham: bytes):
    from native_font_inputs import source_guard
    source_guard(ham)
    parcalar = bun_parcala(ham)
    # TPK1: 0xb3300000, içinde GLOBAL\GlobalTextures.tpk geçen büyük parça
    tpk_idx = None
    for i, (a, p) in enumerate(parcalar):
        if a == 0xB3300000 and b"GLOBAL\\GlobalTextures.tpk" in bytes(p[:0x200]) or (a == 0xB3300000 and b"GLOBALTEXTURES" in bytes(p[:0x200])):
            tpk_idx = i; break
    if tpk_idx is None:
        raise ValueError("GlobalTextures TPK bulunamadı")
    tpk = parcalar[tpk_idx][1]
    # TPK içindeki kayıtları oku: 0x33310004 alt parçası kayıtları
    # (ad, id, offset, w, h) listesi çıkar
    recs = {}
    p = 0x38
    md = None
    while p + 8 <= len(tpk):
        a, c = struct.unpack_from("<II", tpk, p)
        if a == 0xB3310000:
            q = p + 8
            while q + 8 <= p + 8 + c:
                aa, cc = struct.unpack_from("<II", tpk, q)
                if aa == 0x33310004:
                    md = (q + 8, cc)
                q += 8 + cc
        p += 8 + c
    if md is None:
        raise ValueError("TPK metadata yok")
    q = md[0] + 4
    end = md[0] + md[1]
    while q + 0x54 <= end:
        rid, tm, off, prev, f1, f2 = struct.unpack_from("<6I", tpk, q + 8)
        w, h = struct.unpack_from("<HH", tpk, q + 0x24)
        ln = tpk[q + 0x54]
        name = bytes(tpk[q + 0x55:q + 0x55 + ln]).decode("latin1").rstrip("\0").upper()
        recs[name] = (off, w, h)
        q += (0x54 + 1 + ln + 1 + 3) & ~3
    # font TPK verisinin BUN içindeki başlangıcı = TPK parça payload başlangıcı
    # (bun_parcala payload'ı 0x9608'den başlar)
    # atlas bağıl konumu = parçadaki ölçülen sabit (0x4478 + kayıt offseti)
    FONTLAR = [("_NFSBOLD", "bold", 15), ("_NFSCONDENSED", "cond", 8), ("_NFSMEDIUM", "med", 8)]
    font_verisi = {}
    for tpk_ad, kisa, bg in FONTLAR:
        off, w, h = recs[tpk_ad]
        if (w, h) != (512, 256):
            raise ValueError((tpk_ad, w, h))
        konum = off + ATLAS_KAYMA
        atlas = tpk[konum:konum + 0x10000]
        if len(atlas) != 0x10000:
            raise ValueError((tpk_ad, "atlas kısa"))
        img = gx_coz(bytes(atlas))
        font_verisi[kisa] = (konum, bytearray(atlas), img, bg)

    rapor = []
    for i, (a, p) in enumerate(parcalar):
        if a == 0x30201:
            # ad tablosu 0x200 bayt, ardından FNTG
            ad_alani = bytes(p[:0x200])
            adi = ad_alani.split(b"\0", 1)[0].decode("latin1").lstrip("_").lower()
            kisa = {"nfsbold": "bold", "nfscondensed": "cond", "nfsmedium": "med"}.get(adi)
            if kisa not in font_verisi:
                raise ValueError(("font adı", ad_alani[:20]))
            fntg = bytes(p[0x200:])
            if fntg[:4] != b"FNTG":
                raise ValueError(("FNTG ofseti", kisa))
            konum, atlas, img, bg = font_verisi[kisa]
            yeni_fntg, fr = font_isle(kisa, fntg, atlas, img, bg)
            parcalar[i][1] = bytearray(ad_alani) + yeni_fntg
            rapor.append(fr)
    if len(rapor) != 3:
        raise ValueError(("font parçası sayısı", len(rapor)))
    # atlasları TPK'ya geri yaz
    for kisa, (konum, atlas, img, bg) in font_verisi.items():
        gx_yaz(atlas, img)
        tpk[konum:konum + 0x10000] = atlas
    return bun_birlestir(parcalar), rapor


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--text-only",action="store_true",help="Yalnız yerel metin tablosunu üret; font/XML değişmez")
    args=ap.parse_args()
    for gerekli in (LANG / "English_Global.bin", LANG / "Labels_Global.bin", BUN, CSV):
        if not gerekli.is_file():
            raise SystemExit(f"Kaynak yok: {gerekli}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")

    # 1) metin
    en_ham = (LANG / "English_Global.bin").read_bytes()
    lb_ham = (LANG / "Labels_Global.bin").read_bytes()
    _, ln, lbase, lent = global_oku(lb_ham)
    _, en_n, _, eent = global_oku(en_ham)
    if [h for h, _ in eent] != [h for h, _ in lent]:
        raise ValueError("English/Labels hash sırası farklı")
    for i,(_,off) in enumerate(lent):
        end=lb_ham.index(0,lbase+off)
        assert lb_ham[lbase+off:end].decode("latin1")==rows[i]["KEY"],(i,"KEY")
    yeni_en, mr = dil_isle(en_ham, rows)
    print(f"  English_Global.bin: {len(en_ham)} -> {len(yeni_en)} bayt {mr}")

    if args.text_only:
        hedef=RI_KLASOR/"files/LANGUAGES/English_Global.bin"
        hedef.parent.mkdir(parents=True,exist_ok=True)
        hedef.write_bytes(yeni_en)
        return

    # 2) font + BUN
    bun_ham = BUN.read_bytes()
    yeni_bun, frs = bun_isle(bun_ham)
    print(f"  GLOBALB.BUN: {len(bun_ham)} -> {len(yeni_bun)} bayt")
    for fr in frs:
        print(f"    {fr['ad']}: boş alan {fr['bos']}, glifler {fr['glif']}")

    # 3) LZC
    lzc_once = (KOK / "GLOBAL" / "GlobalB.lzc").read_bytes() if (KOK / "GLOBAL" / "GlobalB.lzc").is_file() else None
    if lzc_once is not None:
        if jdlz_ac(lzc_once) != bun_ham:
            raise ValueError("GlobalB.lzc açılımı GLOBALB.BUN ile aynı değil")
    yeni_lzc = jdlz_sik(yeni_bun)
    if jdlz_ac(yeni_lzc) != yeni_bun:
        raise ValueError("JDLZ tur dönüşü başarısız")
    print(f"  GlobalB.lzc: {len(lzc_once) if lzc_once else 0} -> {len(yeni_lzc)} bayt")

    # 4) yaz
    cikti = {
        "files/LANGUAGES/English_Global.bin": yeni_en,
        "files/GLOBAL/GLOBALB.BUN": yeni_bun,
        "files/GLOBAL/GlobalB.lzc": yeni_lzc,
    }
    for rel, veri in cikti.items():
        hedef = RI_KLASOR / rel
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)
    riivolution_xml.uret(ID6, YAMA, "Need for Speed: Nitro Türkçe Yama",
                         "Türkçe metinler (English_Global.bin) ve Türkçe glifli font atlasta değişiklik (GLOBALB.BUN / GlobalB.lzc)")
    # Preserve this title's established CRLF XML representation byte-for-byte.
    xml_path=YAMA/'riivolution'/f'{ID6}.xml'
    xml_bytes=xml_path.read_bytes();xml_crlf=xml_bytes.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
    if xml_bytes!=xml_crlf:xml_path.write_bytes(xml_crlf)
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
