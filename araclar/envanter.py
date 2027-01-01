#!/usr/bin/env python3
"""Wii-Türkçe-Yamalar envanter aracı.

Wiimms ISO Tools (wit) ile sabit diskteki (varsayılan E:\\wbfs) Wii/WBFS
imajlarını listeler ve depo kökündeki raporlar/ klasörüne makine tarafından
okunabilir bir envanter yazar.

Kullanım:
    python araclar/envanter.py
    python araclar/envanter.py --kaynak E:\\wbfs --json raporlar/wbfs-envanter.json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WIT = REPO / "araclar" / "wit" / "wit.exe"

# wit list -lll satırları:
#   RJ2E52 ---------- 2828 USA   007: Quantum of Solace
#        2 DU--         WBFS/WII /cygdrive/e/wbfs/Quantum of Solace [RJ2E52]/RJ2E52.wbfs/#0
BASLIK_RE = re.compile(
    r"^(?P<id>[A-Z0-9]{6})\s+(?P<tarih>\S+)\s+(?P<mib>\d+)\s+(?P<bolge>\S+)\s+(?P<ad>.+?)\s*$"
)
DOSYA_RE = re.compile(
    r"^\s+(?P<parca>\d+)\s+(?P<bilgi>\S+)\s+(?P<tur>\S+)\s+(?P<yol>.+?)\s*$"
)


def cygwin_yolu(yol: str) -> str:
    """/cygdrive/e/wbfs/... yolunu Windows yoluna çevir."""
    m = re.match(r"^/cygdrive/([a-z])/(.*)$", yol)
    if not m:
        return yol
    return f"{m.group(1).upper()}:\\" + m.group(2).replace("/", "\\")


def wit_listele(kaynak: str) -> str:
    komut = [str(WIT), "list", "-lll", "--utf-8", "--recurse", kaynak]
    sonuc = subprocess.run(komut, capture_output=True)
    metin = sonuc.stdout.decode("utf-8", "replace")
    if not metin.strip():
        hata = sonuc.stderr.decode("utf-8", "replace")
        raise RuntimeError(f"wit list çıktı vermedi: {hata[:500]}")
    return metin


def ayristir(metin: str) -> list[dict]:
    oyunlar: list[dict] = []
    for satir in metin.splitlines():
        m = BASLIK_RE.match(satir)
        if m:
            oyunlar.append(
                {
                    "id6": m.group("id"),
                    "tarih": m.group("tarih"),
                    "mib": int(m.group("mib")),
                    "bolge": m.group("bolge"),
                    "baslik": m.group("ad").strip(),
                    "dosyalar": [],
                    "parcalar": [],
                    "tur": "",
                }
            )
            continue
        d = DOSYA_RE.match(satir)
        if d and oyunlar:
            oyun = oyunlar[-1]
            yol = cygwin_yolu(d.group("yol"))
            # "#0" gibi partition ekini ayır
            parca_no = ""
            if "#" in yol:
                yol, parca_no = yol.rsplit("#", 1)
            yol = yol.rstrip("\\/")
            oyun["dosyalar"].append(yol)
            oyun["parcalar"].append(
                {"parca": d.group("parca"), "bilgi": d.group("bilgi"), "tur": d.group("tur"), "no": parca_no}
            )
    for oyun in oyunlar:
        # wbfs klasörü: wbfs içindeki ilk dizin adı
        yol = oyun["dosyalar"][0] if oyun["dosyalar"] else ""
        parca = Path(yol).parts
        oyun["klasor"] = ""
        oyun["wbfs_dosyalari"] = []
        for i, p in enumerate(parca):
            if p.lower() == "wbfs" and i + 1 < len(parca) - 1:
                oyun["klasor"] = parca[i + 1]
        # aynı klasördeki tüm .wbfs/.wbf1 parçaları
        if oyun["klasor"]:
            oyun["wbfs_dosyalari"] = sorted(
                {p for p in oyun["dosyalar"] if p.lower().endswith((".wbfs", ".wbf1", ".wbf2"))}
            )
        oyun["klasor_yolu"] = str(Path(yol).parent) if yol else ""
    return oyunlar


def md_yaz(oyunlar: list[dict], hedef: Path) -> None:
    satirlar = [
        "# Wii Oyun Envanteri",
        "",
        f"Kaynak: `E:\\wbfs` — **{len(oyunlar)} oyun**, "
        f"toplam {sum(o['mib'] for o in oyunlar) / 1024:.1f} GiB.",
        "",
        "Bu dosya `araclar/envanter.py` tarafından `wit list` çıktısından üretilir. Elle düzenlemeyin.",
        "",
        "| ID6 | Oyun | Bölge | Boyut (MiB) | WBFS klasörü |",
        "|---|---|---|---:|---|",
    ]
    for o in sorted(oyunlar, key=lambda x: x["baslik"].lower()):
        satirlar.append(
            f"| `{o['id6']}` | {o['baslik']} | {o['bolge']} | {o['mib']} | `{o['klasor']}` |"
        )
    hedef.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="WBFS/Wii imaj envanteri çıkarır.")
    ap.add_argument("--kaynak", default=r"E:\wbfs", help="wit kaynağı (varsayılan: E:\\wbfs)")
    ap.add_argument("--json", default=str(REPO / "raporlar" / "wbfs-envanter.json"))
    ap.add_argument("--md", default=str(REPO / "raporlar" / "Wii_Oyun_Envanteri.md"))
    args = ap.parse_args()

    if not WIT.exists():
        print(f"HATA: wit bulunamadı: {WIT}", file=sys.stderr)
        return 1

    metin = wit_listele(args.kaynak)
    oyunlar = ayristir(metin)
    if not oyunlar:
        print("HATA: envanter boş ayrıştırıldı.", file=sys.stderr)
        return 1

    hedef_json = Path(args.json)
    hedef_md = Path(args.md)
    hedef_json.parent.mkdir(parents=True, exist_ok=True)
    hedef_json.write_text(json.dumps(oyunlar, ensure_ascii=False, indent=2), encoding="utf-8")
    md_yaz(oyunlar, hedef_md)

    print(f"{len(oyunlar)} oyun bulundu, {sum(o['mib'] for o in oyunlar) / 1024:.1f} GiB.")
    print(f"Yazıldı: {hedef_json}")
    print(f"Yazıldı: {hedef_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
