#!/usr/bin/env python3
"""Wii-Türkçe-Yamalar proje klasörü oluşturucu.

Envanterdeki her oyun için depo kökünde ayrı bir klasör ve `README.md`
oluşturur. README içindeki otomatik bölüm (OTOMATİK:BASLANGIC/SON arası)
her çalıştırmada güncellenir; bu bölümün dışındaki el yazısı notlara
dokunulmaz.

Kullanım:
    python araclar/proje_olustur.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ENVANTER = REPO / "raporlar" / "wbfs-envanter.json"
TARAMA = REPO / "raporlar" / "dosya-tarama.json"

BASLA = "<!-- OTOMATİK:BASLANGIC -->"
BITIR = "<!-- OTOMATİK:SON -->"

ADAY_ADLARI = {
    "msbt": "MSBT mesaj dosyası",
    "bmg": "BMG mesaj dosyası",
    "csv": "CSV tablo",
    "metin": "metin (txt/xml/json/ini)",
    "u8_arc": "U8 arşivi (.arc)",
    "yaz0_szs": "Yaz0 arşivi (.szs/.lz)",
    "brres": "BRRES kaynağı",
    "font": "font (brfnt/bfn)",
    "pac_pth": "PAC/PTH arşivi",
}


def durum_belirle(klasor: Path) -> str:
    if (klasor / "yama").exists() and any((klasor / "yama").rglob("*")):
        return "Üretim başladı — `yama/` altında çıktı var, test durumu README notlarında."
    if (klasor / "ceviri").exists() and any((klasor / "ceviri").rglob("*.csv")):
        return "Çeviri başladı — `ceviri/` tabloları var, üretim/test notlarında."
    if (klasor / "belgeler").exists() and any((klasor / "belgeler").glob("*.md")):
        return "İnceleme yapıldı — teknik notlar `belgeler/` altında."
    return "Planlandı — dosya taraması yapıldı, ayrıntılı inceleme bekliyor."


def otomatik_bolum(oyun: dict, tarama: dict) -> str:
    id6 = oyun["id6"]
    adaylar = tarama.get("adaylar", {})
    satirlar = [
        BASLA,
        "| Alan | Değer |",
        "|---|---|",
        f"| Oyun | {oyun['baslik']} |",
        f"| Title ID | `{id6}` |",
        f"| Bölge | {oyun['bolge']} |",
        f"| WBFS klasörü | `{oyun['klasor']}` |",
        f"| Kaynak imaj | `{oyun['wbfs_dosyalari'][0] if oyun.get('wbfs_dosyalari') else ''}` ({oyun['mib']} MiB) |",
        f"| Veri dosyası sayısı | {tarama.get('dosya_sayisi', 0)} |",
        f"| Durum | {durum_belirle(REPO / oyun['klasor'])} |",
    ]
    if adaylar:
        parcalar = [
            f"{ADAY_ADLARI.get(t, t)}: {s}"
            for t, s in sorted(adaylar.items(), key=lambda x: -x[1])
        ]
        satirlar.append("| Aday dosyalar | " + ", ".join(parcalar) + " |")
    else:
        satirlar.append("| Aday dosyalar | Taranacak veri dosyası bulunamadı |")
    satirlar += [
        f"| Dosya listesi | [`raporlar/dosya-listeleri/{id6}.txt`](../raporlar/dosya-listeleri/{id6}.txt) |",
        BITIR,
    ]
    return "\n".join(satirlar)


def icerik_uret(oyun: dict, tarama: dict) -> str:
    return f"""# {oyun['baslik']} Türkçe yama

{otomatik_bolum(oyun, tarama)}

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/{oyun['id6']}.xml` ve `riivolution/{oyun['id6']}/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Henüz özel bir inceleme notu yok. İlk adım: dosya listesinden çeviri adayı
dosyaları seç, `wit extract` ile çıkar, biçimi çöz ve `belgeler/` altına not al.
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Oyun klasörlerini ve README iskeletlerini üretir.")
    ap.add_argument("--id", help="Yalnız bu ID6 için çalış")
    args = ap.parse_args()

    oyunlar = json.loads(ENVANTER.read_text(encoding="utf-8"))
    tarama = json.loads(TARAMA.read_text(encoding="utf-8")) if TARAMA.exists() else {}
    if args.id:
        oyunlar = [o for o in oyunlar if o["id6"] == args.id]

    olusan = guncellenen = 0
    for oyun in oyunlar:
        klasor = REPO / oyun["klasor"]
        klasor.mkdir(parents=True, exist_ok=True)
        readme = klasor / "README.md"
        yeni_blok = otomatik_bolum(oyun, tarama.get(oyun["id6"], {}))
        if not readme.exists():
            readme.write_text(icerik_uret(oyun, tarama.get(oyun["id6"], {})), encoding="utf-8")
            olusan += 1
            continue
        metin = readme.read_text(encoding="utf-8")
        if BASLA in metin and BITIR in metin:
            once = metin.split(BASLA, 1)[0]
            sonra = metin.split(BITIR, 1)[1]
            readme.write_text(once + yeni_blok + sonra, encoding="utf-8")
            guncellenen += 1
        else:
            print(f"UYARI: {readme} otomatik bölüm işareti içermiyor, dokunulmadı.")

    print(f"{olusan} klasör oluşturuldu, {guncellenen} README güncellendi.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
