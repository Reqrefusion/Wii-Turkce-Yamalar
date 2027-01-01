# -*- coding: utf-8 -*-
"""SMOY41 bagimsiz dogrulama: ABE/MJ.bf, metin listeleri, CSV, fontlar, XML."""
import collections
import csv
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_kapsama as BK  # noqa: E402
import jade_font_tr as JF  # noqa: E402
from yama_uret import (abe_kayitlar, abe_sabitler, lzo1x_coz,  # noqa: E402
                       metin_oku)

ID6 = "SMOY41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
if not (TEMP / "opencode" / "wii").is_dir():
    TEMP = Path.home() / "AppData" / "Local" / "Temp"
SRC = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "MJ.bf"
RI = OYUN / "yama" / "riivolution" / ID6
DST = RI / "files" / "MJ.bf"
CSV = OYUN / "ceviri" / "metinler.csv"
XML = OYUN / "yama" / "riivolution" / (ID6 + ".xml")
HEDEFLER = ["28017c60", "28017c65", "28017c6a", "28017c6f", "28017c74", "28017c79", "28017c7e"]
FONTLAR = ["ArialUnicodeMS_Latinfilter.brfnt", "ArialUnicodeMS_JapFilter.brfnt", "WiiBitmapFontType1.brfnt"]
hata = []


def chk(c, m):
    if not c:
        hata.append(m)


def blok_oku(f, off, uzunluk):
    f.seek(off)
    d = f.read(uzunluk)
    if len(d) != uzunluk:
        raise ValueError(("kisa okuma", hex(off), uzunluk, len(d)))
    return d


def abe_veri(f, kt):
    off = kt["off"]
    hdr = blok_oku(f, off, 32)
    csize, usize, ref, typ = struct.unpack("<4I", hdr[:16])
    if typ == 2:
        return blok_oku(f, off + 32, csize)
    if typ == 4:
        one, nblk = struct.unpack("<2I", blok_oku(f, off + 32, 8))
        chk(one == 1, "tip4 ilk alan")
        sizes = struct.unpack("<%dI" % nblk, blok_oku(f, off + 40, 4 * nblk))
        pos = off + 40 + 4 * nblk
        parca = []
        for s in sizes:
            parca.append(lzo1x_coz(blok_oku(f, pos, s)))
            pos += s
        veri = b"".join(parca)
        chk(len(veri) == usize, f"tip4 boyut {kt['ad']}")
        return veri
    raise ValueError(f"beklenmeyen tip {typ}")


def main():
    rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    by_dosya = {}
    for r in rows:
        if r["Dosya"] not in HEDEFLER or None in r or r["TR"] is None:
            raise ValueError(("CSV dosyası veya sütun hatası", r.get("Dosya")))
        by_dosya.setdefault(r["Dosya"], []).append(r)

    fs = SRC.open("rb")
    fd = DST.open("rb")
    fs.seek(0, 2); fd.seek(0, 2)
    lsrc, ldst = fs.tell(), fd.tell()
    fs.seek(0); fd.seek(0)
    onek = 0x14D8
    chk(fs.read(onek) == fd.read(onek), "ABE baslik oneki farki")
    fs.seek(0); fd.seek(0)
    hs = blok_oku(fs, 0, 0x40)
    hd = blok_oku(fd, 0, 0x40)
    sayi_s, veri_basi_s = abe_sabitler(hs)
    sayi_d, veri_basi_d = abe_sabitler(hd)
    chk(sayi_s == sayi_d == 694, f"ABE kayit sayisi {sayi_s}/{sayi_d}")
    chk(veri_basi_s == veri_basi_d, "ABE veri baslangici farki")
    # kok kaydi (veri_basi - 0x70) ayni olmali
    chk(blok_oku(fs, veri_basi_s - 0x70, 0x70) == blok_oku(fd, veri_basi_d - 0x70, 0x70), "ABE Root kaydi farki")

    ks = abe_kayitlar(blok_oku(fs, 0, veri_basi_s), sayi_s)
    kd = abe_kayitlar(blok_oku(fd, 0, veri_basi_d), sayi_d)
    chk([x["ad"] for x in ks] == [x["ad"] for x in kd], "ABE kayit adlari")
    hedef_adlar = {h + ".bin": h for h in HEDEFLER}
    for a, c in zip(ks, kd):
        chk(a["k"] == c["k"], "ABE kayit sirasi")
        if a["ad"] not in hedef_adlar and a["ad"] not in JF.FONT_KAYITLARI:
            chk(a["slot"] == c["slot"], f"ABE degismeyen slot alani {a['ad']}")

    hedef_adlar.update({ad: ad[:-4] for ad in JF.FONT_KAYITLARI})
    degisen = 0
    veriler = {}
    toplam_slot = veri_basi_d
    for c in kd:
        ad = c["ad"]
        if c["slot"] == 0:
            chk(ad == "", "bos slot adi")
            continue
        toplam_slot += c["slot"]
        if ad in hedef_adlar:
            degisen += 1
            hdr = blok_oku(fd, c["off"], 32)
            csize, usize, ref, typ = struct.unpack("<4I", hdr[:16])
            chk(typ == 2, f"{ad} tip2 degil")
            chk(csize == usize, f"{ad} csize!=usize")
            chk(hdr[16:32] == b"\xaa" * 16, f"{ad} baslik dolgusu")
            veri = blok_oku(fd, c["off"] + 32, csize)
            chk(len(veri) == usize, f"{ad} veri boyu")
            r = blok_oku(fd, onek + 200 * c["k"], 200)
            chk(struct.unpack_from("<I", r, 128)[0] == len(veri), f"{ad} kayit boyu alani")
            veriler[ad] = veri
        else:
            a = next(x for x in ks if x["k"] == c["k"])
            chk(a["slot"] == c["slot"], f"ABE degismeyen slot boyu {ad}")
            chk(blok_oku(fs, a["off"], a["slot"]) == blok_oku(fd, c["off"], c["slot"]),
                f"ABE degismeyen bayt farki {ad}")
    chk(degisen == len(hedef_adlar), f"degisen kayit sayisi {degisen}")
    chk(toplam_slot == ldst, f"ABE dosya sonu {toplam_slot} != {ldst}")
    chk(ldst == lsrc + sum((32 + len(veriler[h + ".bin"]) + 64) - next(x["slot"] for x in ks if x["ad"] == h + ".bin") for h in hedef_adlar.values()),
        "ABE beklenen boyut")

    # Metin dogrulama
    TOK = re.compile(r"\[\d{4},\d{2}-\d{4},\d{2}\]|\[[^\]]*\]|\{[^}]*\}|<br\s*/?>|%[sdif]|%[0-9.]+[sdif]|/S\d+(?:\.\d+)?/|/s\d+(?:\.\d+)?/|/C[0-9A-Fa-f]{6}/|/Fw[0-9.]+/|//?l\d+/|//|[√π≈]")
    tr_karakterler = set()
    degisen_dizeler = 0
    toplam_dize = 0
    for dosya in HEDEFLER:
        ad = dosya + ".bin"
        kt = next(x for x in ks if x["ad"] == ad)
        src_veri = abe_veri(fs, kt)
        dst_veri = veriler[ad]
        o0 = metin_oku(src_veri)
        o1 = metin_oku(dst_veri)
        chk(len(o0) == len(o1), f"{dosya} nesne sayisi")
        rr = by_dosya.get(dosya, [])
        chk(len(rr) == sum(len(o["entries"]) for o in o0 if o["kind"] != "stub"), f"{dosya} CSV satir sayisi")
        idx = 0
        for oi, (a, c) in enumerate(zip(o0, o1)):
            chk(a["kind"] == c["kind"], f"{dosya} nesne turu {oi}")
            if a["kind"] == "stub":
                chk(a["b"] == c["b"], f"{dosya} stub farki {oi}")
                continue
            chk(a["key"] == c["key"], f"{dosya} nesne anahtari {oi}")
            chk(len(a["entries"]) == len(c["entries"]), f"{dosya} girdi sayisi {oi}")
            chk(c["units"] == max([v + len(t) + 1 for v, t in c["phys"].items()] or [0]), f"{dosya} birim sayisi {oi}")
            for ei, ((ka, oa, ea), (kc, oc, ec)) in enumerate(zip(a["entries"], c["entries"])):
                chk(ka == kc, f"{dosya} girdi anahtari {oi}/{ei}")
                chk(ea == ec, f"{dosya} girdi ek alani {oi}/{ei}")
                en = a["phys"][oa]
                tr = c["phys"][oc]
                r = rr[idx] if idx < len(rr) else None
                idx += 1
                chk(r is not None, f"{dosya} CSV eksik {oi}/{ei}")
                if r is None:
                    continue
                chk(r["Nesne"] == str(oi) and r["Sira"] == str(ei), f"{dosya} CSV sira {oi}/{ei}")
                chk(r["Key"] == f"{ka:08X}", f"{dosya} CSV anahtar {oi}/{ei}")
                chk(r["EN"] == en, f"{dosya} CSV EN {oi}/{ei}")
                chk(r["TR"] == tr, f"{dosya} TR eslesmiyor {oi}/{ei}")
                chk(collections.Counter(TOK.findall(en)) == collections.Counter(TOK.findall(tr)),
                    f"{dosya} token imzasi {oi}/{ei} {ka:08X}")
                chk(en.count("\n") == tr.count("\n"), f"{dosya} satir sayisi {oi}/{ei} {ka:08X}")
                if en.strip():
                    chk(tr.strip() != "", f"{dosya} bos TR {oi}/{ei}")
                toplam_dize += 1
                if en != tr:
                    degisen_dizeler += 1
                tr_karakterler.update(tr)
    tr_karakterler -= set("\n\r\t \xa0\u221a\u03c0\u2248")

    # Fontlar
    for fn in FONTLAR:
        fp = RI / "files" / fn
        chk(fp.is_file(), f"font yok {fn}")
        if not fp.is_file():
            continue
        kaynak_font = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / fn
        fb = fp.read_bytes()
        import os
        if os.environ.get("SMOY41_FONT_MODE")!="generated":
            from font_work import validate
            validate(fn,kaynak_font.read_bytes(),fb)
        chk(len(fb) == kaynak_font.stat().st_size, f"font boyu degismis {fn}")
        font = BK.brfnt_bul(fb)
        bl = BK.bloklar(font)
        cm = BK.cmap_oku(font, bl)
        for tr in "\u011f\u011e\u0131\u0130\u015f\u015e":
            chk(ord(tr) in cm, f"{fn} TR harf eksik: {tr}")
        eksik = sorted(ch for ch in tr_karakterler if ord(ch) not in cm)
        chk(not eksik, f"{fn} kapsama disi: {''.join(eksik[:20])}")
        print(f"font {fn}: {len(cm)} kod, kapsama disi {len(eksik)}")

    # XML
    root = ET.parse(XML).getroot()
    chk(root.find(".//id").get("game") == "SMOY", "XML game id")
    dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file())
    xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import jd_strap
    chk(jd_strap.dogrula("SMOY41") > 0, "strap TPL")
    for yama_dugumu in root.findall("patch"):  # HOME menüsü ayrı araçla eklenir
        for n in [n for n in yama_dugumu.findall("file") if "HomeButton2" in n.get("disc")]:
            yama_dugumu.remove(n)
    dosyalar = [p for p in dosyalar if "HomeButton2" not in p]
    xml_dosyalar = [p for p in xml_dosyalar if "HomeButton2" not in p]
    dosyalar = [p for p in dosyalar if not jd_strap.strap_mi(p)]
    xml_dosyalar = [p for p in xml_dosyalar if not jd_strap.strap_mi(p)]
    chk(dosyalar == xml_dosyalar, f"XML dosyalar {xml_dosyalar}")
    disc = sorted(e.get("disc") for e in root.findall(".//file") if not jd_strap.strap_mi(e.get("disc")))
    beklenen_disc = sorted(["/MJ.bf"] + [f"/{fn}" for fn in FONTLAR])
    chk(disc == beklenen_disc, f"XML disc {disc}")

    print("ABE kayit:", len(kd), "degisen:", degisen, f"boyut {lsrc} -> {ldst}")
    print("Metin: dosya", len(HEDEFLER), "dize", toplam_dize, "degisen", degisen_dizeler)
    print("XML dosyalar:", xml_dosyalar)
    print("HATA", len(hata))
    for h in hata[:25]:
        print(" -", h)
    return 1 if hata else 0


if __name__ == "__main__":
    raise SystemExit(main())
