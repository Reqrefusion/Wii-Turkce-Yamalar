#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zack & Wiki: Quest for Barbaros' Treasure [RTZP08] Türkçe yama üreticisi.

Kaynak (gerekirse wit ile WBFS'den çıkarılır):
  files/Message/msgENG.dat            TRES mesaj havuzu (UTF-8)
  files/Message/Font/UNBlew.brfnt     ana mesaj fontu (BRFNT, I4)
Çeviri: ceviri/msbt/RTZP08.csv (anahtar,EN,TR)
Çıktı:  yama/riivolution/RTZP08/files/... + yama/riivolution/RTZP08.xml
"""
from __future__ import annotations

import csv
import collections
import os
import re
import tempfile
import subprocess
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import riivolution_xml  # noqa: E402
import tres  # noqa: E402

ID6 = "RTZP08"
WBFS = Path(r"E:\wbfs\Zack and Wiki - Quest for Barbaros' Treasure [RTZP08]\RTZP08.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii") / ID6
K = GECICI / "kaynak" / "DATA" / "files"
CEVIRI = OYUN / "ceviri" / "msbt" / "RTZP08.csv"
YAMA = OYUN / "yama"
FONT = "Message/Font/UNBlew.brfnt"
TRES = "Message/msgENG.dat"


def kaynak_cikar():
    if (K / TRES).is_file() and (K / FONT).is_file():
        return
    (GECICI / "kaynak").mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--dest", str(GECICI / "kaynak"), "--overwrite",
                    "--files", "+/files/Message/msgENG.dat",
                    "--files", "+/files/Message/Font/UNBlew.brfnt"], check=True, capture_output=True)
    if not (K / TRES).is_file() or not (K / FONT).is_file():
        raise FileNotFoundError("TRES ve font kaynak dosyalari cikarilamadi.")


def metinleri_hazirla(g, rows):
    """CSV kayit sirasi, kaynak metni ve kontrol kodlarini dogrula."""
    kayitlar = g["kayitlar"]
    if len(rows) != len(kayitlar):
        raise ValueError("CSV/TRES kayit sayisi uyusmuyor")
    def etiketler(text):
        tokens=re.findall(r'<[^<>]+>|\\n|\n|\r',text)
        return collections.Counter(tokens),[t for t in tokens if t not in ("<L>","<R>")]
    yeni_metinler = []
    for i, (row, k) in enumerate(zip(rows, kayitlar)):
        en = k["metin"]
        if row.get("anahtar") != f"msg_{i}" or row.get("EN") != en:
            raise ValueError(f"CSV/TRES kaynak uyusmazligi: msg_{i}")
        tr = row.get("TR")
        if tr is None:
            raise ValueError(f"TR sutunu eksik: msg_{i}")
        tok = tr if tr.strip() else en
        if etiketler(en) != etiketler(tok):
            raise ValueError(f"Kontrol kodu uyusmazligi: msg_{i}")
        if "\0" in tok:
            raise ValueError(f"NUL karakteri: msg_{i}")
        yeni_metinler.append(tok)
    return yeni_metinler


def guvenli_yaz(hedef, veri):
    if hedef.is_file() and hedef.read_bytes() == veri:
        return
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=hedef.parent, prefix=".yama-", suffix=".tmp", delete=False) as f:
        f.write(veri)
        gecici = Path(f.name)
    try:
        os.replace(gecici, hedef)
    finally:
        if gecici.exists():
            gecici.unlink()


def main() -> int:
    kaynak_cikar()
    with CEVIRI.open(encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        if okuyucu.fieldnames != ["anahtar", "EN", "TR"]:
            raise ValueError("CSV basliklari anahtar,EN,TR olmali")
        rows = list(okuyucu)
    hedef_kok = YAMA / "riivolution" / ID6
    yazilan = hedef_kok / "files"

    # Once tum girdileri ve ciktilari bellekte dogrula.
    g = tres.oku((K / TRES).read_bytes())
    yeni_metinler = metinleri_hazirla(g, rows)
    degisen = sum(t != k["metin"] for t, k in zip(yeni_metinler, g["kayitlar"]))
    kul = set("".join(yeni_metinler))
    kul.update(chr(c) for c in range(0x20, 0x7F))
    import zalias
    yeni_metinler=zalias.encode(yeni_metinler)
    yeni_dat = tres.kur(g, yeni_metinler)
    g2 = tres.oku(yeni_dat)
    if [x["metin"] for x in g2["kayitlar"]] != yeni_metinler:
        raise RuntimeError("TRES doğrulama hatası")
    if [x["rec"][4:] for x in g2["kayitlar"]] != [x["rec"][4:] for x in g["kayitlar"]]:
        raise RuntimeError("TRES kayit bilgileri degisti")
    if g2["header"] != g["header"] or g2["onek"] != g["onek"]:
        raise RuntimeError("TRES baslik veya onek degisti")

    # ---- 2) Font --------------------------------------------------------------
    font_ham = (K / FONT).read_bytes()
    f0 = brfnt_tr.Font(font_ham)
    # Shared font serves all PAL languages. Preserve every original codepoint
    # (including en/em dash aliases) rather than consuming unused TR slots.
    kul.update(chr(c) for c in f0.cmap)
    yeni_font, rapor = brfnt_tr.font_isle(font_ham, kul)
    if os.environ.get('RTZP08_FONT_MODE')!='generated':
        from font_work import apply
        yeni_font=apply(font_ham,yeni_font)
    f2 = brfnt_tr.Font(yeni_font)
    for code,gid in f0.cmap.items():
        assert f2.cmap.get(code)==gid and f0.metrik(gid)==f2.metrik(gid) and brfnt_tr.glyph_planes(f0,gid)==brfnt_tr.glyph_planes(f2,gid),hex(code)
    for ch in "ğĞıİşŞ":
        if ord(ch) not in f2.cmap:
            raise RuntimeError(f"font: {ch} eklenemedi")
    for ch in "aGgSsIi":
        if ord(ch) not in f2.cmap:
            raise RuntimeError(f"font: {ch} kayboldu")
    for ch in "çöüÇÖÜşŞ":
        if ord(ch) in f0.cmap and ord(ch) not in f2.cmap:
            raise RuntimeError(f"font: {ch} kayboldu")
    # çevrilen metinlerde kullanılan karakterlerin tamamı fontta olmalı
    # Konsolun ayırdığı sabit alana sığmak için kullanılmayan altı Latin hücresini kullan.
    yeni_font=zalias.pack(font_ham,yeni_font)
    f2=brfnt_tr.Font(yeni_font)
    metin_kul = set()
    for s in yeni_metinler:
        metin_kul.update(s)
    eksik = [hex(ord(c)) for c in metin_kul if ord(c) not in f2.cmap and c not in "\r\n\t\u3000"]
    if eksik:
        raise RuntimeError(f"fontta eksik karakterler: {eksik[:10]}")
    # Diger dosyalari silme veya istemeden XML'e ekleme.
    brit='Message/msgBRI.dat'
    beklenen = {yazilan / TRES, yazilan / FONT, yazilan / brit}
    fazla = [q for q in hedef_kok.rglob("*") if q.is_file() and q not in beklenen]
    if fazla:
        raise RuntimeError(f"Beklenmeyen yama dosyalari: {fazla}")
    guvenli_yaz(yazilan / brit, yeni_dat)
    guvenli_yaz(yazilan / TRES, yeni_dat)
    guvenli_yaz(yazilan / FONT, yeni_font)

    xml = riivolution_xml.uret(ID6, YAMA, "Zack & Wiki: Quest for Barbaros' Treasure Türkçe Yama",
                               "TRES mesaj çevirisi + UNBlew fontuna Türkçe glifler")
    dosyalar = [q for q in hedef_kok.rglob("*") if q.is_file()]
    boyut = sum(q.stat().st_size for q in dosyalar) / 1048576
    print(f"TRES: {len(g['kayitlar'])} kayıt, {degisen} çevrildi; font: {len(font_ham)} -> {len(yeni_font)} bayt")
    print(f"Toplam {len(dosyalar)} dosya, {boyut:.2f} MB")
    print("XML:", xml)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
