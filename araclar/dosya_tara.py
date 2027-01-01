#!/usr/bin/env python3
"""Wii-Türkçe-Yamalar dosya tarama aracı.

Envanterdeki her oyun için `wit files --recurse` çalıştırır, oyunun dosya
sistemini (partition'lar dahil) `raporlar/dosya-listeleri/<ID6>.txt` dosyasına
yazar ve çeviri açısından aday dosya türlerini sayar.

Kullanım:
    python araclar/dosya_tara.py
    python araclar/dosya_tara.py --yenile
    python araclar/dosya_tara.py --id SC8P01
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WIT = REPO / "araclar" / "wit" / "wit.exe"
ENVANTER = REPO / "raporlar" / "wbfs-envanter.json"
LISTELER = REPO / "raporlar" / "dosya-listeleri"
CIKTI_JSON = REPO / "raporlar" / "dosya-tarama.json"
CIKTI_MD = REPO / "raporlar" / "DOSYA_TARAMASI.md"

# Çeviri adayı sayılan dosya türleri: (tür adı, dosya adına uygulanan regex)
ADAYLAR = {
    "msbt": re.compile(r"\.msbt(\.lz)?$", re.I),
    "bmg": re.compile(r"\.bmg(\.lz)?$", re.I),
    "csv": re.compile(r"\.csv$", re.I),
    "metin": re.compile(r"\.(txt|xml|json|ini|po|strings|msg|s)$", re.I),
    "u8_arc": re.compile(r"\.(arc|u8)$", re.I),
    "yaz0_szs": re.compile(r"\.(szs|rarc|lz)$", re.I),
    "brres": re.compile(r"\.brres$", re.I),
    "font": re.compile(r"\.(brfnt|brfna|bfn|fnt)$", re.I),
    "pac_pth": re.compile(r"\.(pac|pth)$", re.I),
}
DIL_RE = re.compile(
    r"(?:^|/)((?:EU|US|JP|UK|FR|DE|IT|ES|NL|KR|CN|TW)_[A-Za-z]+|English|French|German|Italian|Spanish)(?:/|$)",
    re.I,
)


def dosya_listesi_oku(metin: str) -> list[str]:
    """wit files çıktısından yol satırlarını ayır."""
    yollar: list[str] = []
    for satir in metin.splitlines():
        s = satir.strip()
        if not s or s.startswith("-") or s.startswith("path"):
            continue
        if s.startswith(("DATA/", "UPDATE/", "CHANNEL/", "INSTALL/", "./")):
            yollar.append(s)
    return yollar


def tara(oyun: dict, yenile: bool) -> dict:
    id6 = oyun["id6"]
    hedef = LISTELER / f"{id6}.txt"
    if yenile or not hedef.exists():
        # Çok parçalı WBFS'de asıl imaj .wbfs dosyasıdır; .wbf1 devam parçasıdır.
        kaynak = next(
            (p for p in oyun["wbfs_dosyalari"] if p.lower().endswith(".wbfs")),
            oyun["wbfs_dosyalari"][0],
        )
        sonuc = subprocess.run(
            [str(WIT), "files", "--recurse", kaynak],
            capture_output=True,
        )
        metin = sonuc.stdout.decode("utf-8", "replace")
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_text(metin, encoding="utf-8")
        yollar = dosya_listesi_oku(metin)
    else:
        yollar = dosya_listesi_oku(hedef.read_text(encoding="utf-8", errors="replace"))

    # UPDATE (sistem güncellemesi) ve _sys wad dosyaları çeviri değil
    veri = [
        y
        for y in yollar
        if not y.startswith("UPDATE/") and not y.endswith("/") and "/_sys/" not in y
    ]
    uzantilar = Counter()
    adaylar = Counter()
    diller = Counter()
    for y in veri:
        ad = y.rsplit("/", 1)[-1]
        uzantilar[Path(ad).suffix.lower() or "(uzantisiz)"] += 1
        for tur, rx in ADAYLAR.items():
            if rx.search(ad):
                adaylar[tur] += 1
                break
        for m in DIL_RE.finditer(y):
            diller[m.group(1)] += 1
    return {
        "id6": id6,
        "dosya_sayisi": len(veri),
        "adaylar": dict(adaylar),
        "uzantilar": dict(uzantilar.most_common(12)),
        "diller": dict(diller.most_common(12)),
        "liste": f"raporlar/dosya-listeleri/{id6}.txt",
    }


def md_yaz(oyunlar: list[dict], tarama: dict, hedef: Path) -> None:
    satirlar = [
        "# Wii Dosya Taraması",
        "",
        "`araclar/dosya_tara.py` her oyunun dosya sistemini `wit files` ile listeler ve",
        "çeviri adayı dosya türlerini sayar. Aday sayıları yalnızca ön taramadır;",
        "dosyanın gerçekten metin içerip içermediği oyun klasöründeki çalışmayla doğrulanır.",
        "",
        "| ID6 | Oyun | Veri dosyası | msbt | bmg | csv | metin | font | arşiv |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for o in sorted(oyunlar, key=lambda x: x["baslik"].lower()):
        t = tarama.get(o["id6"], {})
        a = t.get("adaylar", {})
        arsiv = a.get("u8_arc", 0) + a.get("yaz0_szs", 0) + a.get("brres", 0) + a.get("pac_pth", 0)
        satirlar.append(
            f"| `{o['id6']}` | {o['baslik']} | {t.get('dosya_sayisi', 0)} | "
            f"{a.get('msbt', 0)} | {a.get('bmg', 0)} | {a.get('csv', 0)} | "
            f"{a.get('metin', 0)} | {a.get('font', 0)} | {arsiv} |"
        )
    hedef.write_text("\n".join(satirlar) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Oyun dosya sistemlerini tarar.")
    ap.add_argument("--yenile", action="store_true", help="Önbellekteki listeleri yok say")
    ap.add_argument("--id", help="Yalnız bu ID6 için tara")
    args = ap.parse_args()

    if not WIT.exists():
        print(f"HATA: wit bulunamadı: {WIT}", file=sys.stderr)
        return 1
    oyunlar = json.loads(ENVANTER.read_text(encoding="utf-8"))
    if args.id:
        oyunlar = [o for o in oyunlar if o["id6"] == args.id]
        if not oyunlar:
            print(f"HATA: {args.id} envanterde yok", file=sys.stderr)
            return 1

    tarama: dict = {}
    if CIKTI_JSON.exists():
        try:
            tarama = json.loads(CIKTI_JSON.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            tarama = {}

    basla = time.time()
    for i, oyun in enumerate(oyunlar, 1):
        t0 = time.time()
        try:
            sonuc = tara(oyun, args.yenile)
        except Exception as hata:  # noqa: BLE001 - tek oyun tüm taramayı bozmasın
            print(f"[{i}/{len(oyunlar)}] {oyun['id6']} HATA: {hata}", flush=True)
            continue
        tarama[oyun["id6"]] = sonuc
        print(
            f"[{i}/{len(oyunlar)}] {oyun['id6']} {sonuc['dosya_sayisi']} dosya "
            f"({time.time() - t0:.1f} sn) adaylar={sonuc['adaylar']}",
            flush=True,
        )

    CIKTI_JSON.parent.mkdir(parents=True, exist_ok=True)
    CIKTI_JSON.write_text(json.dumps(tarama, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    md_yaz(json.loads(ENVANTER.read_text(encoding="utf-8")), tarama, CIKTI_MD)
    print(f"Bitti: {time.time() - basla:.1f} sn. Yazıldı: {CIKTI_JSON}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
