#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kirby's Epic Yarn [RK5P01] Türkçe yama üreticisi.

Kaynak: %TEMP%\\opencode\\wii\\RK5P01\\kaynak\\DATA\\files
  - message/EnglishEU/*.bin  (GFMC; 15 dosya, StaffCredits hariç)
  - env/CommonEU/GameFont1.gfa, GameFont2.gfa (GFAC+GFCP/BPE içinde RFNT)
Çeviri: ceviri/sozluk.csv (satır bazlı İngilizce -> Türkçe)
Çıktı:  yama/riivolution/RK5P01/files/... + yama/riivolution/RK5P01.xml
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import gfa_bpe  # noqa: E402
import gfmc  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "RK5P01"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RK5P01\kaynak\DATA\files")
YAMA = OYUN / "yama"
SOZLUK = OYUN / "ceviri" / "sozluk.csv"
ATLANAN_MESAJ = {"DemoMessage_StaffCredits.bin"}  # kredi listesi; StaffRollFont1 fontu Türkçe içermiyor
FONTLAR = ["GameFont1.gfa", "GameFont2.gfa"]


def oku_csv(p):
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    result = {r["en"]: r["tr"] for r in rows}
    assert len(result) == len(rows), f"Yinelenen kaynak: {p}"
    return result


def main() -> int:
    sozluk = oku_csv(SOZLUK)
    duzeltmeler = oku_csv(OYUN / "ceviri/bloklar.csv")
    gorulen = set()
    def imza(t):
        return re.findall(r'<[^<>]+>|[①②③④⑤⑥⑦⑧⑨⑩ⒶⒷ→←↑↓]|\+|\*', t), t.count("\n")
    hedef = YAMA / "riivolution" / ID6
    yazilan = hedef / "files"

    # ---- 1) Mesaj dosyaları -------------------------------------------------
    toplam_kayit = toplam_blok = cevrilen = 0
    kullanilan: set[str] = set()
    for p in sorted((K / "message" / "EnglishEU").glob("*.bin")):
        if p.name in ATLANAN_MESAJ:
            continue
        g = gfmc.coz(p.read_bytes())
        yeni_recs = {}
        for o, bloklar in g["recs"].items():
            yb = []
            for s in bloklar:
                satirlar = s.split("\n")
                yeni_satirlar = []
                for ln in satirlar:
                    k = ln.strip()
                    if k in sozluk and sozluk[k]:
                        yeni_satirlar.append(sozluk[k])
                    else:
                        yeni_satirlar.append(ln)
                yeni = "\n".join(yeni_satirlar)
                if s in duzeltmeler and p.name != "ItemMessage_Sound.bin":
                    yeni = duzeltmeler[s]
                    gorulen.add(s)
                assert imza(s) == imza(yeni), (p.name, s, yeni)
                kullanilan.update(yeni)
                cevrilen += yeni != s
                yb.append(yeni)
            yeni_recs[o] = yb
        yeni = gfmc.kur(g["sec1_ham"], g["sec2_ham"], g["offsets"], g["sira"], yeni_recs)
        out = yazilan / "message" / "EnglishEU" / p.name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(yeni)
        toplam_kayit += g["n"]
        toplam_blok += sum(len(v) for v in g["recs"].values())

    assert gorulen == set(duzeltmeler), set(duzeltmeler) - gorulen

    # ---- 2) Fontlar ---------------------------------------------------------
    kullanilan.update(chr(c) for c in range(0x20, 0x7F))
    for ad in FONTLAR:
        p = K / "env" / "CommonEU" / ad
        gfa = gfa_bpe.gfa_oku(p)
        yeni_dec, rapor = brfnt_tr.font_isle(gfa["dec"], kullanilan)
        from font_varliklari import apply,plans,sha
        assert sha(p.read_bytes())==plans()[ad]["source_gfa_sha256"]
        yeni_dec=apply(gfa["dec"],yeni_dec,ad)
        yeni_gfa = gfa_bpe.gfa_yaz(gfa, yeni_dec)
        out = yazilan / "env" / "CommonEU" / ad
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(yeni_gfa)

    # ---- 3) Riivolution XML -------------------------------------------------
    xml = riivolution_xml.uret(ID6, YAMA, "Kirby's Epic Yarn Türkçe Yama",
                               "GFMC mesaj çevirisi + GameFont1/GameFont2 Türkçe glifler")
    dosyalar = [q for q in hedef.rglob("*") if q.is_file()]
    boyut = sum(q.stat().st_size for q in dosyalar) / 1048576
    print(f"Mesaj dosyası: {len(list((yazilan / 'message' / 'EnglishEU').glob('*.bin')))}")
    print(f"Kayıt: {toplam_kayit}, metin bloğu: {toplam_blok}, çevrilen blok: {cevrilen}")
    print(f"Font: {len(FONTLAR)} GFA; toplam {len(dosyalar)} dosya, {boyut:.2f} MB")
    print("XML:", xml)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

