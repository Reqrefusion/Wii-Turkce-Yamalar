# -*- coding: utf-8 -*-
"""SJTP41 bağımsız doğrulama."""
import collections
import csv
import struct
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brfnt_kapsama as BK  # noqa: E402
from yama_uret import lzo1x_coz  # noqa: E402

import os
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
if not (TEMP / "opencode" / "wii").is_dir():
    TEMP = Path.home() / "AppData" / "Local" / "Temp"
SRC_DIR = TEMP / "opencode" / "wii" / "SJTP41" / "kaynak" / "DATA" / "files"
SRC = SRC_DIR / "JD3BESTOF.bf"
SRC_FONT = SRC_DIR / "WiiBitmapFontType1.brfnt"
RI = OYUN / "yama" / "riivolution" / "SJTP41"
DST = RI / "files" / "JD3BESTOF.bf"
DST_FONT = RI / "files" / "WiiBitmapFontType1.brfnt"
XML = OYUN / "yama" / "riivolution" / "SJTP41.xml"
CSV = OYUN / "ceviri" / "localisation.csv"
EK_CSV = OYUN / "ceviri" / "ek_dosyalar.csv"
HEDEFLER = ["1730021a", "1730021b", "1730021f"]
NAME_TAB = 0x14D8
NAME_REC = 200

hata = []
def chk(c, m):
    if not c:
        hata.append(m)


def abe_tablo(b):
    sayi = struct.unpack_from("<I", b, 0x24)[0]
    out = []
    for k in range(sayi):
        r = b[NAME_TAB + NAME_REC * k: NAME_TAB + NAME_REC * (k + 1)]
        ad = r[12:92].split(b"\0")[0].decode("latin1")
        off = struct.unpack_from("<I", r, 120)[0]
        if not ad and off == 0:
            continue
        out.append({"k": k, "ad": ad,
                    "depo": struct.unpack_from("<I", r, 100)[0],
                    "off": off,
                    "hiza": struct.unpack_from("<I", r, 124)[0],
                    "usize": struct.unpack_from("<I", r, 128)[0],
                    "alanlar": r[96:148]})
    return out


def abe_oku(b, kt):
    off = kt["off"]
    csize, usize, _ref, typ = struct.unpack_from("<4I", b, off)
    if typ == 4:
        one, nblk = struct.unpack_from("<2I", b, off + 32)
        chk(one == 1, f"tip4 başlık {kt['ad']}")
        sizes = struct.unpack_from("<%dI" % nblk, b, off + 40)
        p = off + 40 + 4 * nblk
        v = b""
        for s in sizes:
            v += lzo1x_coz(b[p:p + s]); p += s
        chk(len(v) == usize, f"tip4 boyut {kt['ad']}")
        return v
    if typ == 2:
        chk(csize == usize, f"tip2 boyut {kt['ad']}")
        return b[off + 32: off + 32 + usize]
    raise ValueError((typ, kt["ad"]))


def loc_oku(b):
    """Bağımsız LyN localisation ayrıştırıcı: başlık boyunu X = boy - (h-12) bağıntısıyla bulur."""
    n = len(b)
    secs = []
    p = 0
    while p < n:
        bulundu = None
        for h in (20, 24, 28):
            if p + h > n:
                continue
            cnt = struct.unpack_from("<I", b, p + h - 4)[0]
            if not (1 <= cnt <= 5000):
                continue
            pp = p + h + cnt * 28
            if pp + 4 > n:
                continue
            units = struct.unpack_from("<I", b, pp)[0]
            end = pp + 4 + units * 2
            if end > n or units < 2:
                continue
            boy = end - p
            if h == 20:
                x = struct.unpack_from("<I", b, p + 4)[0]
                y = struct.unpack_from("<I", b, p + 8)[0]
                xb, yb = boy - 8, None
            elif h == 24:
                x = struct.unpack_from("<I", b, p + 8)[0]
                y = struct.unpack_from("<I", b, p + 12)[0]
                xb, yb = boy - 12, None
            else:
                x = struct.unpack_from("<I", b, p + 12)[0]
                y = struct.unpack_from("<I", b, p + 16)[0]
                xb, yb = boy - 16, None
            if x != xb:
                continue
            if y != x + 8 * cnt - 4:
                continue
            bulundu = (h, cnt, pp, units, end)
            break
        if bulundu is None:
            raise ValueError(("localisation ayrıştırılamadı", hex(p), hex(n)))
        h, cnt, pp, units, end = bulundu
        recs = []
        for i in range(cnt):
            o = p + h + 28 * i
            tag, val = struct.unpack_from("<II", b, o)
            recs.append((tag, val, b[o + 8:o + 28]))
        pool = b[pp + 4:pp + 4 + units * 2]
        segs = []
        q = 0
        while q < len(pool):
            e = q
            while e + 1 < len(pool) and pool[e:e + 2] != b"\x00\x00":
                e += 2
            segs.append(pool[q:e].decode("utf-16-le"))
            q = e + 2
        chk(q == len(pool), "havuz NUL sonu")
        secs.append({"start": p, "h": h, "hdr": struct.unpack_from("<%dI" % (h // 4), b, p),
                     "recs": recs, "segs": segs, "units": units})
        p = end
    chk(p == n, "localisation dosya sonu")
    return secs


def sec_strs(s):
    seg_ind = {}
    u = 0
    for idx, t in enumerate(s["segs"]):
        seg_ind[u] = idx
        u += len(t) + 1
    out = {}
    for tag, val, _rest in s["recs"]:
        out[tag] = None if val == 0xFFFFFFFF else s["segs"][seg_ind[val]]
    return out


def main():
    sb = SRC.read_bytes()
    import font_dogrula
    import ui_native
    font_base = ui_native.verify(DST.read_bytes(), sb)
    db = font_dogrula.verify_snapshot(font_base)
    st = abe_tablo(sb)
    dt = abe_tablo(db)
    chk(len(st) == len(dt) == 1299, f"ABE kayıt sayısı {len(st)}/{len(dt)}")
    chk([x["ad"] for x in st] == [x["ad"] for x in dt], "ABE ad sırası")
    degisenler = set(HEDEFLER)
    degisen_say = 0
    for a, c in zip(st, dt):
        ad = a["ad"]
        if ad[:-4] in degisenler and ad.endswith(".bin"):
            degisen_say += 1
            chk(a["hiza"] == c["hiza"], f"hiza {ad}")
            # +104..+120 öncesi alanlar (off hariç) korunmalı
            chk(a["alanlar"][:4] == c["alanlar"][:4], f"kayıt alanları {ad}")
            chk(a["alanlar"][8:12] == c["alanlar"][8:12], f"kayıt alanları2 {ad}")
            chk(c["usize"] == len(abe_oku(db, c)), f"usize {ad}")
            chk(c["depo"] == 32 + c["usize"] + 64, f"ham blok boyu {ad}")
            chk(db[c["off"] + 12:c["off"] + 16] == struct.pack("<I", 2), f"tip2 {ad}")
            chk(a["usize"] == len(abe_oku(sb, a)), f"kaynak usize {ad}")
        else:
            da = sb[a["off"]:a["off"] + a["depo"]]
            dc = db[c["off"]:c["off"] + c["depo"]]
            chk(da == dc, f"değişmeyen kayıt baytları {ad}")
            chk(a["depo"] == c["depo"] and a["usize"] == c["usize"], f"değişmeyen boy {ad}")
    chk(degisen_say == 3, f"değişen kayıt sayısı {degisen_say}")
    # değişmeyen kayıtlar için blok dışı boşluk dağılımı: kaynak ve hedefte ad tablosu dışındaki tüm baytlar
    print("ABE kayıt:", len(dt), "değişen:", degisen_say, f"boyut {len(sb)} -> {len(db)}")

    # çeviri tabloları
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    with EK_CSV.open(encoding="utf-8-sig", newline="") as fh:
        ek_rows = list(csv.DictReader(fh))
    ana = {}
    en2tr = {}
    for r in rows:
        ana[(int(r["BOLUM"]), int(r["ID"], 16))] = (r["EN"], r["TR"])
        if r["EN"] and r["EN"] not in en2tr:
            en2tr[r["EN"]] = r["TR"]
    ek = {}
    for r in ek_rows:
        ek[(r["Dosya"], int(r["BOLUM"]), int(r["ID"], 16))] = (r["EN"], r["TR"])
    chk(len(rows) == 3227 and len(ek_rows) == 37, f"CSV satır {len(rows)}/{len(ek_rows)}")
    s_ad = {x["ad"]: x for x in st}
    d_ad = {x["ad"]: x for x in dt}
    toplam_degisen = 0
    tum_tr = []
    for ad in HEDEFLER:
        dosya = ad
        s = abe_oku(sb, s_ad[ad + ".bin"])
        d = abe_oku(db, d_ad[ad + ".bin"])
        ss = loc_oku(s)
        ds = loc_oku(d)
        chk(len(ss) == len(ds) == 9, f"{dosya} bölüm sayısı")
        deg = 0
        for si, (s0, s1) in enumerate(zip(ss, ds)):
            chk(s0["h"] == s1["h"], f"{dosya} b{si} başlık boyu")
            chk([r[0] for r in s0["recs"]] == [r[0] for r in s1["recs"]], f"{dosya} b{si} tag sırası")
            chk([r[2] for r in s0["recs"]] == [r[2] for r in s1["recs"]], f"{dosya} b{si} ek alanlar")
            a0 = sec_strs(s0)
            a1 = sec_strs(s1)
            for tag, src in a0.items():
                dst = a1[tag]
                if (dosya, si, tag) in ek:
                    chk(ek[(dosya, si, tag)][0] == src, f"{dosya} b{si} {tag:x} ek EN")
                    beklenen = ek[(dosya, si, tag)][1]
                elif (si, tag) in ana and ana[(si, tag)][0] == src:
                    beklenen = ana[(si, tag)][1]
                elif src in en2tr:
                    beklenen = en2tr[src]
                else:
                    beklenen = src
                chk(dst == beklenen, f"{dosya} b{si} {tag:x} TR beklenen değil")
                if dst != src:
                    deg += 1
            # başlık bağıntıları
            boy = (s1["units"] * 2 + 4 + len(s1["recs"]) * 28 + s1["h"])
            hdr = s1["hdr"]
            if s1["h"] == 20:
                chk(hdr[1] == boy - 8 and hdr[2] == hdr[1] + 8 * len(s1["recs"]) - 4, f"{dosya} b{si} X/Y")
            elif s1["h"] == 24:
                chk(hdr[2] == boy - 12 and hdr[3] == hdr[2] + 8 * len(s1["recs"]) - 4, f"{dosya} b{si} X/Y")
            else:
                chk(hdr[3] == boy - 16 and hdr[4] == hdr[3] + 8 * len(s1["recs"]) - 4, f"{dosya} b{si} X/Y")
        chk(struct.unpack_from("<I", d, 0)[0] == len(d) - 4, f"{dosya} kök boy alanı")
        toplam_degisen += deg
        tum_tr += [t for sec in ds for t in sec["segs"] if t]
        print(f"  {dosya}: {len(s)} -> {len(d)} bayt, {len(ds)} bölüm, {deg} dize değişti")
    chk(toplam_degisen == 1021 + 1020 + 1035, f"toplam değişen dize {toplam_degisen}")

    # font
    fb0 = SRC_FONT.read_bytes()
    fb1 = DST_FONT.read_bytes()
    chk(len(fb0) == len(fb1), "font boyu")
    cm0 = BK.cmap_oku(fb0, BK.bloklar(fb0))
    cm1 = BK.cmap_oku(fb1, BK.bloklar(fb1))
    for ch in "ğĞıİşŞ":
        chk(ord(ch) not in cm0 and ord(ch) in cm1, f"font TR glif {ch}")
    kullanilan = set("".join(tum_tr)) - {"\n", "\r", "\t", " ", "\u00a0", "\u200b"}
    eksik = sorted(ch for ch in kullanilan if ord(ch) not in cm1)
    chk(set(eksik) <= {"≈", "◊"}, f"font kapsama dışı: {''.join(eksik)}")
    chk(all(ord(c) in cm0 for c in "çöüÇÖÜâîûÂÎÛ"), "kaynak font temel Latin")
    chk(len(fb0) > 0 and fb1[:4] == b"RFNT" or fb1.find(b"RFNT") >= 0, "RFNT imzası")
    print("Font:", len(fb1), "bayt; eşleme", len(cm0), "->", len(cm1), "; TR metin karakteri", len(kullanilan),
          "; eksik:", "".join(eksik) or "-")

    # XML
    root = ET.parse(XML).getroot()
    chk(root.find(".//id").get("game") == "SJTP", "XML game id")
    dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file())
    xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import jd_strap
    chk(jd_strap.dogrula("SJTP41") > 0, "strap TPL")
    dosyalar = [p for p in dosyalar if not jd_strap.strap_mi(p)]
    xml_dosyalar = [p for p in xml_dosyalar if not jd_strap.strap_mi(p)]
    disc = sorted(e.get("disc") for e in root.findall(".//file") if not jd_strap.strap_mi(e.get("disc")))
    from home_extra import HASHES as EXTRA_HASHES
    from home_extra_dogrula import verify as verify_extra
    verify_extra(RI/'files')
    expected = {'JD3BESTOF.bf','WiiBitmapFontType1.brfnt'} | set(EXTRA_HASHES)
    chk(dosyalar == xml_dosyalar == sorted('SJTP41/files/'+p for p in expected),
        f"XML dosyalar {xml_dosyalar}")
    chk(disc == sorted('/'+p for p in expected), f"XML disc {disc}")
    print("XML dosyalar:", xml_dosyalar)
    print("HATA", len(hata))
    for h in hata[:25]:
        print(" -", h)
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
