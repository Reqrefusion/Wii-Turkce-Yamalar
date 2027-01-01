# -*- coding: utf-8 -*-
"""S2EP41 bağımsız doğrulama: ABE/EXP2.bf, metin listeleri, CSV, fontlar, XML."""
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
from yama_uret import lzo1x_coz, metin_oku, abe_kayitlar  # noqa: E402

ID6 = "S2EP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
if not (TEMP / "opencode" / "wii").is_dir():
    TEMP = Path.home() / "AppData" / "Local" / "Temp"
SRC = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "EXP2.bf"
RI = OYUN / "yama" / "riivolution" / ID6
DST = RI / "files" / "EXP2.bf"
CSV = OYUN / "ceviri" / "metinler.csv"
XML = OYUN / "yama" / "riivolution" / (ID6 + ".xml")
HEDEFLER = ["16304c48", "16304c63", "16304c6c", "16304c75"]
FONTLAR = ["ArialUnicodeMS_Latinfilter.brfnt", "ArialUnicodeMS_JapFilter.brfnt", "WiiBitmapFontType1.brfnt"]
hata = []


def chk(c, m):
    if not c:
        hata.append(m)


def blok_oku(f, off, uzunluk):
    f.seek(off)
    d = f.read(uzunluk)
    if len(d) != uzunluk:
        raise ValueError(("kısa okuma", hex(off), uzunluk, len(d)))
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
    # başlık + ad tablosu + Root kaydı (0x36fec) aynı olmalı
    onek = 0x36FEC
    # başlık + Root kaydı (0x14d8'e kadar) birebir aynı; ad tablosunda değişen
    # kayıtların ofset/boyut alanları ve sonraki kayıtların ofsetleri kayar
    chk(fs.read(0x14D8) == fd.read(0x14D8), "ABE başlık öneki farkı")
    chk(blok_oku(fs, 0x36F7C, 0x70) == blok_oku(fd, 0x36F7C, 0x70), "ABE Root kaydı farkı")
    fs.seek(0); fd.seek(0)

    ks = abe_kayitlar(blok_oku(fs, 0, onek))
    kd = abe_kayitlar(blok_oku(fd, 0, onek))
    chk(len(ks) == len(kd) == 1098, "ABE kayıt sayısı")
    chk([x["ad"] for x in ks] == [x["ad"] for x in kd], "ABE kayıt adları")
    for a, c in zip(ks, kd):
        chk(a["k"] == c["k"], "ABE kayıt sırası")
        if a["ad"] not in [h + ".bin" for h in HEDEFLER] + JF.FONT_KAYITLARI:
            chk((a["slot"],) == (c["slot"],), f"ABE değişmeyen slot alanı {a['ad']}")

    hedef_adlar = {h + ".bin": h for h in HEDEFLER}
    hedef_adlar.update({ad: ad[:-4] for ad in JF.FONT_KAYITLARI})
    degisen = 0
    veriler = {}
    toplam_slot = onek
    for c in kd:
        ad = c["ad"]
        if c["slot"] == 0:
            chk(ad == "", "boş slot adı")
            continue
        toplam_slot += c["slot"]
        if ad in hedef_adlar:
            degisen += 1
            hdr = blok_oku(fd, c["off"], 32)
            csize, usize, ref, typ = struct.unpack("<4I", hdr[:16])
            chk(typ == 2, f"{ad} tip2 değil")
            chk(csize == usize, f"{ad} csize!=usize")
            chk(hdr[16:32] == b"\xaa" * 16, f"{ad} başlık dolgusu")
            veri = blok_oku(fd, c["off"] + 32, csize)
            chk(len(veri) == usize, f"{ad} veri boyu")
            r = blok_oku(fd, 0x14D8 + 200 * c["k"], 200)
            chk(struct.unpack_from("<I", r, 128)[0] == len(veri), f"{ad} kayıt boyu alanı")
            veriler[ad] = veri
        else:
            a = next(x for x in ks if x["k"] == c["k"])
            chk(a["slot"] == c["slot"], f"ABE değişmeyen slot boyu {ad}")
            chk(blok_oku(fs, a["off"], a["slot"]) == blok_oku(fd, c["off"], c["slot"]),
                f"ABE değişmeyen bayt farkı {ad}")
    chk(degisen == len(hedef_adlar), f"değişen kayıt sayısı {degisen}")
    chk(toplam_slot == ldst, f"ABE dosya sonu {toplam_slot} != {ldst}")
    chk(ldst == lsrc + sum((32 + len(veriler[h + ".bin"]) + 64) - next(x["slot"] for x in ks if x["ad"] == h + ".bin") for h in hedef_adlar.values()),
        "ABE beklenen boyut")

    # Metin doğrulama
    TOK = re.compile(r"\[[^\]]*\]|\{[^}]*\}|%[sdif]|%[0-9.]+[sdif]|/S\d+/|/C[0-9A-Fa-f]{6}/|/Fw[0-9.]+/|//?l\d+/|[√≈π]|_[12]")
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
        chk(len(o0) == len(o1), f"{dosya} nesne sayısı")
        rr = by_dosya.get(dosya, [])
        chk(len(rr) == sum(len(o["entries"]) for o in o0 if o["kind"] != "stub"), f"{dosya} CSV satır sayısı")
        idx = 0
        for oi, (a, c) in enumerate(zip(o0, o1)):
            chk(a["kind"] == c["kind"], f"{dosya} nesne türü {oi}")
            if a["kind"] == "stub":
                chk(a["b"] == c["b"], f"{dosya} stub farkı {oi}")
                continue
            chk(a["key"] == c["key"], f"{dosya} nesne anahtarı {oi}")
            chk(len(a["entries"]) == len(c["entries"]), f"{dosya} girdi sayısı {oi}")
            chk(c["units"] == max([v + len(t) + 1 for v, t in c["phys"].items()] or [0]), f"{dosya} birim sayısı {oi}")
            for ei, ((ka, oa, ea), (kc, oc, ec)) in enumerate(zip(a["entries"], c["entries"])):
                chk(ka == kc, f"{dosya} girdi anahtarı {oi}/{ei}")
                chk(ea == ec, f"{dosya} girdi ek alanı {oi}/{ei}")
                en = a["phys"][oa]
                tr = c["phys"][oc]
                r = rr[idx] if idx < len(rr) else None
                idx += 1
                chk(r is not None, f"{dosya} CSV eksik {oi}/{ei}")
                if r is None:
                    continue
                chk(r["Nesne"] == str(oi) and r["Sira"] == str(ei), f"{dosya} CSV sıra {oi}/{ei}")
                chk(r["Key"] == f"{ka:08X}", f"{dosya} CSV anahtar {oi}/{ei}")
                chk(r["EN"] == en, f"{dosya} CSV EN {oi}/{ei}")
                chk(r["TR"] == tr, f"{dosya} TR eşleşmiyor {oi}/{ei}")
                chk(collections.Counter(TOK.findall(en)) == collections.Counter(TOK.findall(tr)),
                    f"{dosya} token imzası {oi}/{ei} {ka:08X}")
                if en.strip():
                    chk(tr.strip() != "", f"{dosya} boş TR {oi}/{ei}")
                toplam_dize += 1
                if en != tr:
                    degisen_dizeler += 1
                tr_karakterler.update(tr)
        # kaynak EN dizesi, aynı nesnedeki aynı anahtarlı TR çevirisiyle karşılaştırıldı
    tr_karakterler -= set("\n\r\t \xa0")

    # Fontlar
    tr_harfler = set("çğıİöşüÇĞÖŞÜâîû")
    for fn in FONTLAR:
        fp = RI / "files" / fn
        chk(fp.is_file(), f"font yok {fn}")
        if not fp.is_file():
            continue
        kaynak_font = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / fn
        fb = fp.read_bytes()
        import os
        if os.environ.get("S2EP41_FONT_MODE")!="generated":
            from font_work import validate
            validate(fn,kaynak_font.read_bytes(),fb)
        chk(len(fb) == kaynak_font.stat().st_size, f"font boyu değişmiş {fn}")
        font = BK.brfnt_bul(fb)
        bl = BK.bloklar(font)
        cm = BK.cmap_oku(font, bl)
        eksik_tr = sorted(ch for ch in tr_harfler if ord(ch) not in cm)
        chk(not eksik_tr, f"{fn} TR harf eksik: {''.join(eksik_tr)}")
        # TR metnindeki harf/rakam/noktalama eksiksiz mi (Wii sembolleri hariç)
        gerekli = sorted(set(ch for ch in tr_karakterler if ord(ch) < 0x2000 and ch not in "≈√π©"))
        eksik = [ch for ch in gerekli if ord(ch) not in cm]
        chk(not eksik, f"{fn} kapsama dışı: {''.join(eksik[:20])}")
        print(f"font {fn}: {len(cm)} kod, TR harf eksik {len(eksik_tr)}, kapsama dışı {len(eksik)}")

    # XML
    root = ET.parse(XML).getroot()
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import strap_ortak  # ortak bilek kayışı ekranı ayrı denetlenir
    strap_ortak.dogrula("S2EP41")
    for yama_dugumu in root.findall("patch"):
        for n in [n for n in yama_dugumu.findall("file") if strap_ortak.strap_mi(n.get("disc"))]:
            yama_dugumu.remove(n)
    for yama_dugumu in root.findall("patch"):  # HOME menüsü ayrı araçla eklenir
        for n in [n for n in yama_dugumu.findall("file") if "HomeButton2" in n.get("disc")]:
            yama_dugumu.remove(n)
    chk(root.find(".//id").get("game") == "S2EP", "XML game id")
    dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file() and not strap_ortak.strap_mi(p) and "HomeButton2" not in p.parts)
    xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
    chk(dosyalar == xml_dosyalar, f"XML dosyalar {xml_dosyalar}")
    disc = sorted(e.get("disc") for e in root.findall(".//file"))
    beklenen_disc = sorted(["/EXP2.bf"] + [f"/{fn}" for fn in FONTLAR])
    chk(disc == beklenen_disc, f"XML disc {disc}")

    print("ABE kayıt:", len(kd), "değişen:", degisen, f"boyut {lsrc} -> {ldst}")
    print("Metin: dosya", len(HEDEFLER), "dize", toplam_dize, "değişen", degisen_dizeler)
    print("XML dosyalar:", xml_dosyalar)
    print("HATA", len(hata))
    for h in hata[:25]:
        print(" -", h)
    return 1 if hata else 0


if __name__ == "__main__":
    raise SystemExit(main())
