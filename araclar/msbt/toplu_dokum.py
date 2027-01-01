#!/usr/bin/env python3
"""MSBT klasörünü çok dilli CSV tablolarına döker.

Bir oyunun `mess/bin` benzeri klasöründe dil klasörleri (EU_English, EU_French,
...) aynı dosya adlarıyla durur. Bu araç birincil dilden başlar, diğer dillerin
aynı etiketli metinlerini yan sütunlara ekler ve her dosya için tek CSV üretir:

    anahtar,EN,DE,ES,FR,IT,NL,TR

Kaynak dil (EN) en dolu olandır; TR sütunu boş bırakılır.

Kullanım:
    python araclar/msbt/toplu_dokum.py --kok <mess/bin> \
        --dil EN=EU_English --dil DE=EU_German --dil ES=EU_Spanish \
        --dil FR=EU_French --dil IT=EU_Italian --dil NL=EU_Dutch \
        --hedef "Wii Play - Motion [SC8P01]/ceviri/msbt"
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msbt_arac  # noqa: E402

UZANTILAR = (".msbt.lz", ".msbt", ".mstl.lz", ".mstl")


def dosya_eslesmeleri(klasor: Path) -> dict[str, Path]:
    sonuc = {}
    for p in sorted(klasor.iterdir()):
        if p.is_file() and p.name.endswith(UZANTILAR):
            sonuc[p.name] = p
    return sonuc


def main() -> int:
    ap = argparse.ArgumentParser(description="Klasördeki MSBT dosyalarını çok dilli CSV'ye döker")
    ap.add_argument("--kok", required=True, help="Dil klasörlerini içeren dizin (ör. .../mess/bin)")
    ap.add_argument("--dil", action="append", required=True, help="KOL=KLASOR (ör. EN=EU_English)")
    ap.add_argument("--hedef", required=True, help="CSV çıktı klasörü")
    ap.add_argument("--ana-dil", default=None, help="Birincil dil kolu (varsayılan ilk --dil)")
    args = ap.parse_args()

    diller: list[tuple[str, str]] = []
    for d in args.dil:
        kol, klasor = d.split("=", 1)
        diller.append((kol.upper(), klasor))
    ana_kol = (args.ana_dil or diller[0][0]).upper()
    kok = Path(args.kok)
    hedef = Path(args.hedef)
    hedef.mkdir(parents=True, exist_ok=True)

    dosyalar = {kol: dosya_eslesmeleri(kok / klasor) for kol, klasor in diller}
    ana_dosyalar = dosyalar[ana_kol]
    toplam_mesaj = 0
    for ad, ana_yol in ana_dosyalar.items():
        try:
            ana, _ = msbt_arac.dosya_oku(ana_yol)
        except Exception as hata:  # noqa: BLE001
            print(f"ATLA {ad}: {hata}", flush=True)
            continue
        # diğer dilleri etikete göre topla
        diller_metin: dict[str, dict[str, str]] = {}
        for kol, _ in diller:
            if kol == ana_kol:
                continue
            yol = dosyalar[kol].get(ad)
            if not yol:
                continue
            try:
                m, _ = msbt_arac.dosya_oku(yol)
            except Exception as hata:  # noqa: BLE001
                print(f"UYARI {ad}: {kol} okunamadı: {hata}", flush=True)
                continue
            if m.etiketler != ana.etiketler:
                print(f"UYARI {ad}: {kol} etiketleri ana dille aynı değil, atlandı", flush=True)
                continue
            diller_metin[kol] = {
                e: msbt_arac.ham_metin(h, m.endian, m.kodlama) for e, h in zip(m.etiketler, m.metinler_ham)
            }

        sutunlar = ["anahtar", ana_kol] + [k for k, _ in diller if k != ana_kol] + ["TR"]
        cikti = hedef / (Path(ad).stem.replace(".msbt", "") + ".csv")
        with cikti.open("w", encoding="utf-8-sig", newline="") as f:
            yaz = csv.DictWriter(f, fieldnames=sutunlar, lineterminator="\n")
            yaz.writeheader()
            for etiket, ham in zip(ana.etiketler, ana.metinler_ham):
                satir = {"anahtar": etiket, ana_kol: msbt_arac.ham_metin(ham, ana.endian, ana.kodlama), "TR": ""}
                for kol in diller_metin:
                    satir[kol] = diller_metin[kol].get(etiket, "")
                yaz.writerow(satir)
        toplam_mesaj += len(ana.etiketler)
        print(f"{ad}: {len(ana.etiketler)} mesaj, diller: {ana_kol}+{','.join(diller_metin)} -> {cikti.name}")

    print(f"Bitti: {len(ana_dosyalar)} dosya, {toplam_mesaj} mesaj -> {hedef}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
