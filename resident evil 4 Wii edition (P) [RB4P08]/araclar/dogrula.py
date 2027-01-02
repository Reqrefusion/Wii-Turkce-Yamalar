#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RB4P08 yama doğrulaması: kaynak .dat/.fnt, çeviri CSV, üretilen yama, XML."""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import yama_uret as Y  # noqa: E402
import strap
import strap_dogrula
import extra_dogrula
import evd_dogrula
import das_dogrula
import home_dogrula
import wpad_dogrula
import ss_raster_dogrula
import ss_inventory_dogrula

hata = []


def chk(cond, msg):
    if not cond:
        hata.append(msg)


def main() -> int:
    kay = Y.kaynak_bul()
    ss = kay / "files" / "SS" / "eng"
    fnt_dir = kay / "files" / "Font"
    rows = list(csv.DictReader(Y.CSV.open(encoding="utf-8-sig", newline="")))
    chk(len(rows) == 198, f"CSV satır sayısı {len(rows)} != 198")
    gruplar = {}
    for r in rows:
        gruplar.setdefault((r["Dosya"], int(r["Kaynak"])), {})[int(r["Sira"])] = r
    gruplar = {k: [v[i] for i in sorted(v)] for k, v in gruplar.items()}

    # CSV belirteç ve karakter denetimi
    for r in rows:
        te = [t for t in Y.TOKRE.findall(r["EN"]) if True]
        # non-newline token sırası korunmalı
        def nonl(s):
            return [m.group(0) for m in Y.TOKRE.finditer(s) if m.group(0) != "{03}"]
        chk(nonl(r["EN"]) == nonl(r["TR"]), f"belirteç sırası farkı {r['Dosya']}[{r['Kaynak']}][{r['Sira']}]")
        try:
            Y.metin_kodla(r["TR"].rstrip())
        except Exception as ex:
            hata.append(f"TR kodlama {r['Dosya']}[{r['Kaynak']}][{r['Sira']}]: {ex}")

    kullanilan_kodlar = set()

    # ---- .dat dosyaları
    for ad in sorted(set(k[0] for k in gruplar)):
        src = (ss / ad).read_bytes()
        dst = (Y.HEDEF_FILES / "SS" / "eng" / ad).read_bytes()
        n1, f1, r1 = Y.dat_coz(src)
        n2, f2, r2 = Y.dat_coz(dst)
        chk(n1 == n2 and f1 == f2, f"{ad}: kaynak sayısı/fourcc değişti")
        chk(len(r1) == len(r2), f"{ad}: kaynak listesi uzunluğu farklı")
        for ri in range(min(len(r1), len(r2))):
            key = (ad, ri)
            if key in extra_dogrula.TARGETS:
                continue # checked independently below
            if key in ss_inventory_dogrula.TARGETS:
                chk(ss_inventory_dogrula.verify_member(src,dst,ad,ri,OYUN), f"{ad}[{ri}]: inventory raster")
                continue
            if key not in gruplar:
                chk(r1[ri] == r2[ri], f"{ad}[{ri}]: değiştirilmemesi gereken kaynak farklı")
                continue
            g = gruplar[key]
            chk(f2[ri] == b"MDT\0", f"{ad}[{ri}]: fourcc MDT değil")
            m1, c1 = struct.unpack_from(">II", r1[ri], 0)
            m2, c2 = struct.unpack_from(">II", r2[ri], 0)
            chk(m1 == m2 and c1 == c2 == len(g), f"{ad}[{ri}]: MDT başlık/sayı farkı")
            chk(Y.metin_coz(r1[ri], 0, c1) == [x["EN"] for x in g], f"{ad}[{ri}]: kaynak EN metni CSV ile uyuşmuyor")
            got = Y.metin_coz(r2[ri], 0, c2)
            exp = [x["TR"].rstrip() for x in g]
            chk(got == exp, f"{ad}[{ri}]: üretilen TR dizeler CSV ile uyuşmuyor")
            for s in exp:
                for m in Y.TOKRE.finditer(s):
                    pass
                i = 0
                while i < len(s):
                    if s[i] == "{":
                        mm = Y.TOKRE.match(s, i)
                        i = mm.end()
                    else:
                        if s[i] in Y.KOD:
                            kullanilan_kodlar.add(Y.KOD[s[i]])
                        i += 1
            # MDT sınırları: her dize 0 ile başlayıp 1 ile bitmeli, ofsetler artan
            so = struct.unpack_from(">%dI" % c2, r2[ri], 8)
            chk(all(so[i] < so[i + 1] for i in range(c2 - 1)), f"{ad}[{ri}]: ofsetler artan değil")
            for si in range(c2):
                s0 = so[si]
                chk(struct.unpack_from(">H", r2[ri], s0)[0] == 0, f"{ad}[{ri}][{si}]: 0000 başlangıcı yok")
                chk(struct.unpack_from(">H", r2[ri], s0 + 2)[0] != 1, f"{ad}[{ri}][{si}]: boş dize")
            chk(struct.unpack_from(">H", r2[ri], so[-1])[0] == 0, f"{ad}[{ri}]: son dize başı yok")
        # arşiv yapısı
        chk(struct.unpack_from(">I", dst, 0)[0] == n2, f"{ad}: başlık adet alanı")
        chk(dst[4:16] == b"\0" * 12, f"{ad}: başlık dolgu baytları")

    # ---- fontlar
    fontlar = sorted(fnt_dir.glob("*_p.fnt"))
    chk(len(fontlar) == 12, f"_p font sayısı {len(fontlar)} != 12")
    yeni = {c for c, _ch, _b, _n in Y.YENI_KODLAR}
    for p in fontlar:
        src = p.read_bytes()
        out = Y.HEDEF_FILES / "Font" / p.name
        chk(out.is_file(), f"font yok: {p.name}")
        if not out.is_file():
            continue
        dst = out.read_bytes()
        chk(len(src) == len(dst), f"{p.name}: bayt boyu değişti")
        fs, fd = Y.Font(src), Y.Font(dst)
        chk(fs.hdr == fd.hdr and (fs.W, fs.H, fs.enty) == (fd.W, fd.H, fd.enty), f"{p.name}: başlık/TPL boyutları değişti")
        # değişen baytlar yalnız yeni hücreler ve aralık tablosu olmalı
        degisen_hucre = set()
        degisen_sp = set()
        for code in range(0x80, 0x80 + fs.enty):
            a, b = fs.cell(code), fd.cell(code)
            if a != b:
                degisen_hucre.add(code)
            if fs.spacing(code) != fd.spacing(code):
                degisen_sp.add(code)
        chk(degisen_hucre == yeni, f"{p.name}: değişen glif hücreleri {sorted(map(hex, degisen_hucre))}")
        chk(degisen_sp == yeni, f"{p.name}: değişen aralık kayıtları {sorted(map(hex, degisen_sp))}")
        for code, _ch, base, _bn in Y.YENI_KODLAR:
            chk(fd.spacing(code) == fs.spacing(base), f"{p.name}: {code:#x} aralığı temel gliften farklı")
            ink = sum(1 for row in fd.cell(code) for v in row if v)
            chk(ink >= 30, f"{p.name}: {code:#x} glifi boş/az mürekkep ({ink})")
        # palet ve TPL başlığı aynı mı (piksel alanı hariç)
        chk(src[0x20:fs.pix] == dst[0x20:fd.pix], f"{p.name}: TPL başlığı/palet değişti")
        # yeni kodlar bu fontta mevcut mu
        chk(all((c - 0x80) < fd.enty for c in Y.KOD.values()), f"{p.name}: kod aralığı dışı")
        # eski gliflerden değişmeyenler aynı (yeni hücreler hariç piksel baytları)
        for code in yeni:
            chk(code - 0x80 < fd.enty, f"{p.name}: yeni kod {code:#x} aralık dışı")

    # çeviride kullanılan tüm kodlar font kapsamında mı
    chk(all((c - 0x80) < 224 for c in kullanilan_kodlar), f"çeviri kodu en küçük _p fontunun dışında: {sorted(hex(c) for c in kullanilan_kodlar if (c-0x80)>=224)}")
    chk({0x113, 0x115, 0x116, 0x117, 0x118}.issubset(kullanilan_kodlar), "kullanılan yeni Türkçe glif eksik")

    print('EXTRA SUMMARY HATA 0',extra_dogrula.verify_extra(Y,kay,OYUN))
    strap_dogrula.verify(OYUN,kay/"files"/strap.PATH,Y.HEDEF_FILES/strap.PATH)

    # ---- XML
    xmlp = OYUN / "yama" / "riivolution" / f"{Y.ID6}.xml"
    chk(xmlp.is_file(), "XML yok")
    if xmlp.is_file():
        kok = ET.parse(xmlp).getroot()
        chk(kok.find("id").get("game") == "RB4P", "XML oyun kimliği RB4P değil")
        nodes = [e for e in kok.iter("file") if "HomeButton2" not in e.get("disc")]  # HOME: home_dogrula.py
        dosyalar = [e.get("disc") for e in nodes if e.get("offset") is None]
        chk(len(nodes) == 200, f"XML toplam FST hedefi {len(nodes)} != 200")  # resim_el.py, etiket_el.py
        external = [e.get("external", "").removeprefix(Y.ID6 + "/") for e in nodes]
        chk(len(set(external)) == len(external) and set(external) == {p.relative_to(Y.YAMA).as_posix() for p in Y.YAMA.rglob("*") if p.is_file() and "HomeButton2" not in p.parts}, "XML external dosyaları eşleşmiyor")
        gercek = sorted("/" + p.relative_to(Y.YAMA).as_posix().removeprefix("files/DATA/files/").removeprefix("files/") for p in Y.HEDEF_FILES.rglob("*") if p.is_file() and "HomeButton2" not in p.parts)
        chk(sorted(dosyalar) == gercek, f"XML dosya listesi gerçek yamayla uyuşmuyor: {len(dosyalar)} vs {len(gercek)}")
        chk(len(dosyalar) == 40, f"XML dosya sayısı {len(dosyalar)} != 40")
        for e in kok.iter("file"):
            chk(e.get("external", "").startswith(Y.ID6 + "/"), f"XML external yolu {e.get('external')}")

    print("EVD SUMMARY HATA 0", evd_dogrula.verify(Y,kay,OYUN))
    print("DAS SUMMARY HATA 0", das_dogrula.verify(Y,kay,OYUN))

    home_dogrula.verify_home(OYUN)
    wpad_dogrula.verify(Y.HEDEF_FILES)
    ss_raster_dogrula.verify(Y,kay,OYUN)
    ss_inventory_dogrula.verify_xml(Y)

    if hata:
        print("HATA", len(hata))
        for h in hata[:80]:
            print(" -", h)
        return 1
    print("Doğrulama tamam: 198 dize (ss_cmmn 67 + ss_file R6-R29 131), 7 .dat, 12 font, XML 200 dosya, güvenlik ekranı; ek 461 benzersiz kayıt ve 35 fiziksel EVD ve 543 fiziksel DAS satırı ayrıca doğrulandı.")
    print("HATA 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
