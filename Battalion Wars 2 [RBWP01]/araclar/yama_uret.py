#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Battalion Wars 2 [RBWP01] Türkçe yama üreticisi.

- Metin: DATA/files/Data/Strings/*English.str (71 dosya; başlık 16 bayt
  `{magic=0x0005A177, n, size, 0}`, ardından n × 56 baytlık kayıt (14 × u32);
  alan 1/2/3 ve 7 dize işaretçisi, ekran metni alan 7'de; havuz UTF-16LE,
  NUL sonlu). ceviri/strings.csv (EN→TR) ile havuz yeniden kurulur; diğer
  alanlar (zamanlama vb.) ve işaretçi alanları korunur.
- Font: yedi native FNC/BTF çifti additif Türkçe Unicode sayfaları.
- PAL UK/global ek bankaları, HOME ve güvenlik ekranları ayrı kaynak denetimiyle üretilir.
- Çıktı: yama/riivolution/RBWP01.xml + 163 gerçek dosya hedefi; kredi listeleri kaynak.
"""
from __future__ import annotations

import csv
import os
import re
import collections
import tempfile
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "RBWP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK_ALT = Path("opencode") / "wii" / ID6 / "kaynak" / "DATA" / "files" / "Data" / "Strings"
KAYNAK_ADAYLAR = [TEMP / KAYNAK_ALT, Path.home() / "AppData" / "Local" / "Temp" / KAYNAK_ALT]
KAYNAK = next((p for p in KAYNAK_ADAYLAR if p.is_dir()), KAYNAK_ADAYLAR[0])
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
RS = 56


def oku(b: bytes, o: int) -> str:
    if o < 0 or o >= len(b) or o % 2:
        raise ValueError(f"Gecersiz dize ofseti: {o}")
    q = o
    while q + 1 < len(b) and b[q:q + 2] != b"\x00\x00":
        q += 2
    if q + 1 >= len(b):
        raise ValueError(f"NUL sonu olmayan dize: {o}")
    return b[o:q].decode("utf-16-le")


def isle(b: bytes, cev: dict[str, str]):
    if len(b) < 16:
        raise ValueError("STR baslik eksik")
    magic, n, size, z = struct.unpack_from("<4I", b, 0)
    if magic != 0x0005A177 or size != len(b):
        raise ValueError("STR baslik/imza hatasi")
    pool = 0x10 + RS * n
    if pool > len(b):
        raise ValueError("STR kayit tablosu sinir disi")
    recs = [list(struct.unpack_from("<14I", b, 0x10 + RS * i)) for i in range(n)]
    # Bir ofset hem metadata hem ekran metninde kullanilsa bile iki alan ayrilir.
    eski = {}
    alan7 = set()
    for r in recs:
        for fi in (1, 2, 3, 7):
            o = r[fi]
            if fi == 7:
                alan7.add(o)
            if not o:
                continue
            if o < pool:
                raise ValueError(f"Dize ofseti kayit tablosunda: {o}")
            key = (o, fi == 7)
            if key not in eski:
                en = oku(b, o)
                tr = cev.get(en, "") if fi == 7 else ""
                eski[key] = tr if tr else en
    yeni = {}
    havuz = bytearray()
    for key in sorted(eski):
        yeni[key] = pool + len(havuz)
        havuz += eski[key].encode("utf-16-le") + b"\x00\x00"
    out = bytearray(b[:0x10])
    struct.pack_into("<I", out, 8, pool + len(havuz))
    for r in recs:
        r2 = list(r)
        for fi in (1, 2, 3, 7):
            o = r[fi]
            r2[fi] = yeni[(o, fi == 7)] if o else 0
        out += struct.pack("<14I", *r2)
    out += havuz
    return bytes(out), n, alan7, eski, yeni


def guvenli_yaz(hedef, veri):
    if hedef.is_file() and hedef.read_bytes() == veri:
        return
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=hedef.parent, prefix=".str-", suffix=".tmp", delete=False) as f:
        f.write(veri)
        gecici = Path(f.name)
    try:
        os.replace(gecici, hedef)
    finally:
        if gecici.exists():
            gecici.unlink()


def main():
    if not KAYNAK.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        if okuyucu.fieldnames != ["EN", "TR"]:
            raise ValueError("CSV basliklari EN,TR olmali")
        rows = list(okuyucu)
    if len({r["EN"] for r in rows}) != len(rows):
        raise ValueError("CSV yinelenen kaynak metin iceriyor")
    if any(r.get("TR") is None or "\0" in r["TR"] for r in rows):
        raise ValueError("CSV eksik TR veya NUL karakteri iceriyor")
    def kontrol(s):
        return collections.Counter(re.findall(r'\\c[A-Z0-9]{3}|%[1-9](?!\d)|\\n|\n|\r', s))
    for r in rows:
        if r["TR"] != "" and kontrol(r["EN"]) != kontrol(r["TR"]):
            raise ValueError(f"Kontrol kodlari uyusmuyor: {r['EN'][:80]!r}")
    def tr_temiz(s: str) -> str:
        rep = {"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
               "\u2013": "-", "\u2014": "-", "\u2026": "...",
               "\u0152": "OE", "\u0153": "oe",
               "\x82": "'", "\x84": '"', "\x85": "...", "\x91": "'", "\x92": "'",
               "\x93": '"', "\x94": '"', "\x96": "-", "\x97": "-",
               "\x8c": "OE", "\x9c": "oe", "\u201a": "'", "\u201e": '"'}
        for a, b in rep.items():
            s = s.replace(a, b)
        return s
    cev = {r["EN"]: (r["TR"] if r["TR"] == r["EN"] else tr_temiz(r["TR"])) for r in rows if r.get("TR", "") != ""}
    print(f"CSV: {len(rows)} satır, {len(cev)} dolu çeviri")

    dosyalar = sorted(KAYNAK.glob("*English.str"))
    if len(dosyalar) != 71 or not any(p.name == "creditsEnglish.str" for p in dosyalar):
        raise ValueError("Eksik kaynak STR dosyalari (71 bekleniyor)")
    uretilecek = {}
    kaynak_metinler = set()
    degisen = 0
    for p in dosyalar:
        if p.name == "creditsEnglish.str":
            continue  # kredi listesi İngilizce bırakıldı
        b = p.read_bytes()
        yeni_b, n, alan7, eski, yeni = isle(b, cev)
        # doğrulama
        magic, n2, size2, z = struct.unpack_from("<4I", yeni_b, 0)
        assert magic == 0x0005A177 and n2 == n and size2 == len(yeni_b)
        for i in range(n):
            r_new = struct.unpack_from("<14I", yeni_b, 0x10 + RS * i)
            ro = struct.unpack_from("<14I", b, 0x10 + RS * i)
            for fi in (1, 2, 3, 7):
                o, eski_o = r_new[fi], ro[fi]
                if not eski_o:
                    if o:
                        raise RuntimeError(f"{p.name} kayit {i} alan {fi}: bos ofset degisti")
                    continue
                if not o:
                    raise RuntimeError(f"{p.name} kayit {i} alan {fi}: ofset kayboldu")
                orij = oku(b, eski_o)
                if fi == 7:
                    kaynak_metinler.add(orij)
                bek = cev.get(orij, orij) if fi == 7 else orij
                if oku(yeni_b, o) != bek:
                    raise RuntimeError(f"{p.name} kayit {i} alan {fi}: dize degisimi hatali")
            for fi in range(14):
                if fi not in (1, 2, 3, 7) and r_new[fi] != ro[fi]:
                    raise RuntimeError(f"{p.name} kayit {i} alan {fi} degisti")
        uretilecek[FILES / "Data" / "Strings" / p.name] = yeni_b
        degisen += 1
        if degisen <= 5 or degisen % 20 == 0:
            print(f"  {p.name}: {len(b)} -> {len(yeni_b)} bayt")
    csv_kaynak = {r["EN"] for r in rows}
    if csv_kaynak != {t for t in kaynak_metinler if t.strip()}:
        raise ValueError("CSV ve STR kaynak metinleri uyusmuyor")
    import font_additive
    for name,blob in font_additive.build().items():uretilecek[FILES/"Data"/"font"/name]=blob
    import font_additive_more
    for name,blob in font_additive_more.build().items():uretilecek[FILES/"Data"/"font"/name]=blob
    from home import build_home
    for path,blob in build_home().items():uretilecek[FILES/path]=blob
    from strap import build_strap
    for path,blob in build_strap().items():uretilecek[FILES/path]=blob
    from locale_ek import build_locale
    for name,blob in build_locale(cev,tr_temiz,isle).items():uretilecek[FILES/"Data"/"Strings"/name]=blob
    fazla = [q for q in RI_KLASOR.rglob("*") if q.is_file() and q not in uretilecek]
    if fazla:
        raise RuntimeError(f"Beklenmeyen yama dosyalari: {fazla}")
    for hedef, veri in uretilecek.items():
        guvenli_yaz(hedef, veri)
    print(f"toplam {degisen} .str dosyasinin dogrulamasi tamamlandi")

    riivolution_xml.uret(
        ID6, YAMA, "Battalion Wars 2 Türkçe Yama",
        "Türkçe altyazı/başlık metinleri (Data/Strings/*English.str); Yedi native FNC fontta gerçek Unicode ĞğİıŞş sayfası",
    )
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
