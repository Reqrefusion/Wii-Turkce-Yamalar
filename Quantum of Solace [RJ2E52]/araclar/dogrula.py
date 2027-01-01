#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RJ2E52 (007: Quantum of Solace) Türkçe yama doğrulayıcısı.

Üretilen FastFile'ları kaynakla karşılaştırır, localize bloklarının bayt
uzunluğunu ve çevirileri denetler; Scaleform fontlarında Türkçe kod noktalarını,
glif eşlemelerini, atlas DDS sayfalarını ve Riivolution XML'ini kontrol eder.
Hata bulursa ayrıntı yazar ve HATA > 0 ile çıkar.
"""
from __future__ import annotations

import csv
from collections import Counter
import xml.etree.ElementTree as ET
import os
import re
import struct
import sys
import zlib
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OYUN / "araclar"))
sys.path.insert(0, str(OYUN.parent / "araclar"))
import yama_uret as Y  # noqa: E402
import font_patch as FP  # noqa: E402
from gfx_font_lib import gfx_read, parse_tags, parse_font_body, parse_fti, dds_read  # noqa: E402

HATA = 0
KONTROL = 0


def hata(msg):
    global HATA
    HATA += 1
    print("  HATA:", msg)


def ok(msg=""):
    global KONTROL
    KONTROL += 1
    if msg:
        print("  " + msg)


def ff_dogrula(fn, src_bytes, out_bytes, cev):
    ust_s, raw_s, _ = Y.ff_coz(src_bytes)
    ust_o, raw_o, _ = Y.ff_coz(out_bytes)
    if len(raw_s) != len(raw_o):
        hata(f"{fn}: decompressed boyut {len(raw_s)} -> {len(raw_o)}")
        return 0
    if ust_s != ust_o:
        hata(f"{fn}: FF ust basligi degisti")
    rs = Y._adaylar(raw_s)
    if len(rs) != Y._localize_sayisi(raw_s):
        hata(f"{fn}: kaynak kayit sayisi uyusmuyor: {len(rs)}")
        return 0
    # kaynak ardışık blokları
    rss = []
    cur = []
    pe = None
    for r in rs:
        st, inl, text, key, pre = r
        if pe is not None and st != pe:
            rss.append(cur)
            cur = []
        cur.append(r)
        pe = st + (8 + (len(text) + 1 if inl else 0)) + len(key) + 1
    rss.append(cur)

    def oku_ardisik(d, start, n):
        p = start
        out = []
        for _ in range(n):
            st = p
            if d[p:p + 8] == b"\xff" * 8:
                p += 8
                q = d.index(b"\x00", p)
                text = d[p:q]
                p = q + 1
            else:
                text = None
                p += 8
            q = d.index(b"\x00", p)
            key = d[p:q]
            p = q + 1
            out.append((st, text is not None, text, key, d[st:st + 4]))
        return out, p

    last = 0
    cevrilen = 0
    for run_s in rss:
        st0 = run_s[0][0]
        if raw_s[last:st0] != raw_o[last:st0]:
            hata(f"{fn}: blok disi veri degisti ({last:#x}-{st0:#x})")
        run_o, eno = oku_ardisik(raw_o, st0, len(run_s))
        en_s = run_s[-1][0] + (8 + (len(run_s[-1][2]) + 1 if run_s[-1][1] else 0)) + len(run_s[-1][3]) + 1
        if eno != en_s:
            hata(f"{fn}: blok bayt uzunlugu degisti {en_s - st0} -> {eno - st0} @ {st0:#x}")
        for a, b in zip(run_s, run_o):
            sta, ina, ta, ka, prea = a
            stb, inb, tb, kb, preb = b
            if ina != inb or ka != kb:
                hata(f"{fn}: kayit yapisi/anahtari farkli @ {sta:#x} {ka!r} -> {kb!r}")
                continue
            if not ina:
                if raw_s[sta:sta + 8 + len(ka) + 1] != raw_o[stb:stb + 8 + len(kb) + 1]:
                    hata(f"{fn}: anahtar-only kayit degisti @ {sta:#x} {ka!r}")
                continue
            k = ka.decode("latin1")
            if k not in cev:
                hata(f"{fn}: kayit CSV'de yok: {k}")
                continue
            en, tr = cev[k]
            if en.encode("latin1") != ta:
                hata(f"{fn}: kaynak EN uyusmuyor: {k}")
            if re.findall(rb"[\x01-\x1f]", ta) != re.findall(rb"[\x01-\x1f]", tb):
                hata(f"{fn}: native control bytes changed: {k}")
            if Counter(re.findall(rb"&&[0-9]+", ta)) != Counter(re.findall(rb"&&[0-9]+", tb)):
                hata(f"{fn}: numbered variables changed: {k}")
            if re.findall(rb"\^[0-9A-Za-z]|%[0-9.]*[A-Za-z]|\\[A-Za-z]", ta) != re.findall(rb"\^[0-9A-Za-z]|%[0-9.]*[A-Za-z]|\\[A-Za-z]", tb):
                hata(f"{fn}: format markers changed: {k}")
            bek = Y.tr_bayt(tr)
            if tb.rstrip(b" ") != bek.rstrip(b" "):
                hata(f"{fn}: ceviri uyusmuyor: {k}: {tb[:50]!r} != {bek[:50]!r}")
            if len(tb) < len(bek.rstrip(b" ")):
                hata(f"{fn}: ceviri kesilmis: {k}")
            cevrilen += 1
        last = en_s
    if raw_s[last:] != raw_o[last:]:
        hata(f"{fn}: blok sonrasi veri degisti")
    return cevrilen


def font_dogrula(ad, subset):
    src_p = Y.KAYNAK / "scaleform" / ad
    out_p = Y.FILES / "scaleform" / ad
    if not out_p.is_file():
        hata(f"font eksik: {ad}")
        return
    try:
        hdr_s, raw_s = gfx_read(str(src_p))
        hdr_o, raw_o = gfx_read(str(out_p))
    except Exception as e:
        hata(f"{ad}: gfx okunamadi: {e}")
        return
    def bilgi(raw):
        tags, end = parse_tags(raw)
        font = None
        ftis = []
        for pos, code, hl, body, tl in tags:
            if code == 75:
                font = parse_font_body(body)
            elif code == 1002:
                ftis.append(parse_fti(body))
        gmap = {}
        for t in ftis:
            for fid, gl in t.maps:
                for gi, ts in gl:
                    gmap[gi] = (t.tid, ts)
        return font, ftis, gmap
    fs, ftis_s, maps_s = bilgi(raw_s)
    fo, ftis_o, maps_o = bilgi(raw_o)
    if fo is None:
        hata(f"{ad}: DefineFont3 yok")
        return
    kodlar = set(fo.codes)
    for c in [0xC0, 0xC1, 0xC2, 0xC4, 0xC8, 0xC9]:
        if c not in kodlar:
            hata(f"{ad}: byte kod {c:#x} kod tablosunda yok")
    for c in [0x011F, 0x011E, 0x0131, 0x0130, 0x015F, 0x015E]:
        if c not in kodlar:
            hata(f"{ad}: Unicode Turkce kod U+{c:04X} kod tablosunda yok")
    # her turkce byte kodu ve Unicode kodu atlas eslemesine sahip mi?
    for ch, bc in [("ğ", 0xC0), ("Ğ", 0xC1), ("ı", 0xC2), ("İ", 0xC4), ("ş", 0xC8), ("Ş", 0xC9)]:
        gi = fo.codes.index(bc)
        if gi not in maps_o:
            hata(f"{ad}: {ch} byte glif indeksi {gi} atlas eslemesinde yok")
        uc = FP.UNI[ch]
        ui = fo.codes.index(uc)
        if ui not in maps_o:
            hata(f"{ad}: {ch} Unicode glif indeksi {ui} atlas eslemesinde yok")
        if subset and gi in maps_o and ui in maps_o and maps_o[gi] != maps_o[ui]:
            hata(f"{ad}: {ch} byte/Unicode glif atlas eslemesi farkli")
        # kaynakta byte kodu ayni atlas hucresine mi bakiyordu?
        if subset:
            gs = fs.codes.index(bc)
            if gs in maps_s and gi in maps_o and maps_s[gs] != maps_o[gi]:
                hata(f"{ad}: {ch} hedef atlas hucresi degismis")
    if not subset:
        # cm_ig_font1: byte kodunun glif indeksi, kaynaktaki Unicode Turkce glifin indeksine esit olmali
        for ch, bc in [("ğ", 0xC0), ("Ğ", 0xC1), ("ı", 0xC2), ("İ", 0xC4), ("ş", 0xC8), ("Ş", 0xC9)]:
            uc = FP.UNI[ch]
            if fs.codes.index(uc) != fo.codes.index(bc):
                hata(f"{ad}: {ch} byte kod eslemesi yanlis glife bakiyor")
    # DDS sayfalari: hedef dikdortgenlerde alfa dolu, disarida kaynakla ayni
    if subset:
        # hedef hücre rect'lerini kaynak fti'dan al
        hedefler = {}
        for t_s, t_o in zip(ftis_s, ftis_o):
            for ch, bc in [("ğ", 0xC0), ("Ğ", 0xC1), ("ı", 0xC2), ("İ", 0xC4), ("ş", 0xC8), ("Ş", 0xC9)]:
                gi = fo.codes.index(FP.UNI[ch])
                if gi in maps_o and maps_o[gi][0] == t_o.tid:
                    ts = maps_o[gi][1]
                    rect = tuple(int(round(x * 128)) for x in t_o.tgs[ts][:4])
                    hedefler.setdefault(t_o.name.decode(), []).append((ch, rect))
        for t_o in ftis_o:
            name = t_o.name.decode()
            p_s = Y.KAYNAK / "scaleform" / name
            p_o = Y.FILES / "scaleform" / name
            if name not in hedefler:
                continue
            if not p_o.is_file():
                hata(f"{ad}: atlas DDS eksik: {name}")
                continue
            hs, w, h, pix_s, _ = dds_read(str(p_s))
            ho, wo, hoh, pix_o, _ = dds_read(str(p_o))
            if (w, h) != (wo, hoh):
                hata(f"{ad}: {name} boyut degisti")
                continue
            ps = bytearray(pix_s); po = bytearray(pix_o)
            if len(ps) != len(po):
                hata(f"{ad}: {name} piksel boyutu degisti")
                continue
            for ch, (x0, y0, x1, y1) in hedefler[name]:
                alan = False
                for y in range(y0, y1):
                    for x in range(x0, x1):
                        idx = (y * w + x) * 4 + 3
                        if po[idx] > 40:
                            alan = True
                        # hedef dikdortgeni kaynakla ayni yap (disarisi karsilastirilacak)
                        ps[idx] = po[idx]
                        for c in range(3):
                            ps[(y * w + x) * 4 + c] = po[(y * w + x) * 4 + c]
                if not alan:
                    hata(f"{ad}: {name} {ch} glif hucresi bos")
            if bytes(ps) != bytes(po):
                hata(f"{ad}: {name} hedef hucresi disinda piksel degisti")
    ok(f"{ad}: {fo.ng} glif, Turkce byte+Unicode kodlari ve atlas dogrulandi")


def main():
    if not Y.CSV.is_file():
        hata(f"CSV yok: {Y.CSV}")
        print("HATA", HATA)
        return 1
    with Y.CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    cev = {r["KEY"]: (r["EN"], r["TR"]) for r in rows}
    print(f"CSV: {len(rows)} anahtar")
    for fn in Y.FF_DOSYALAR:
        sp = Y.KAYNAK / "english" / fn
        op = Y.FILES / "english" / fn
        if not op.is_file():
            hata(f"yama dosyasi eksik: {fn}")
            continue
        n = ff_dogrula(fn, sp.read_bytes(), op.read_bytes(), cev)
        ok(f"{fn}: {n} metin dogrulandi, tum bloklar kaynak boyutunda")
    for fn in Y.FONT_DOSYALAR:
        font_dogrula(fn, True)
    font_dogrula(Y.FONT_TAM, False)
    import native_font_inputs as NI
    NI.verify(Y.KAYNAK / "scaleform",Y.FILES / "scaleform")
    import font_dot_repair as DR
    DR.verify(Y.KAYNAK / "scaleform",Y.FILES / "scaleform")
    DR.verify_runtime(Y)
    # XML ve dosya listesi
    xml_p = Y.YAMA / "riivolution" / f"{Y.ID6}.xml"
    if not xml_p.is_file():
        hata("XML yok")
    else:
        xml = ET.parse(xml_p).getroot()
        dosyalar = sorted(x for x in Y.RI_KLASOR.rglob("*") if x.is_file())
        nodes = xml.findall("./patch/file")
        native = {"/" + x.relative_to(Y.FILES).as_posix(): Y.ID6 + "/files/" + x.relative_to(Y.FILES).as_posix() for x in dosyalar}
        refs = {x.attrib.get("disc"): x.attrib.get("external") for x in nodes}
        if refs != native or len(nodes) != len(refs):
            hata("XML native disk paths, external paths, or duplicates")
        for disc in native:
            if not (Y.KAYNAK / disc.lstrip("/")).is_file():
                hata(f"XML source path missing: {disc}")
        beklenen = len(Y.FF_DOSYALAR) + len(Y.FONT_DOSYALAR) + 1
        # kac DDS sayfasi uretildiyse
        dds_say = sum(1 for x in dosyalar if x.suffix.lower() == ".dds")
        if len(dosyalar) != len(Y.FF_DOSYALAR) + len(Y.FONT_DOSYALAR) + 1 + dds_say:
            hata(f"beklenmeyen dosya sayisi: {len(dosyalar)}")
        ok(f"XML: {len(dosyalar)} dosya referansi")
    print("KONTROL", KONTROL)
    print("HATA", HATA)
    return 1 if HATA else 0


if __name__ == "__main__":
    raise SystemExit(main())
