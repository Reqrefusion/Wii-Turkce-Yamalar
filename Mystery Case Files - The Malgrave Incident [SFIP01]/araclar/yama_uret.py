#!/usr/bin/env python3
"""Mystery Case Files: The Malgrave Incident [SFIP01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS imajından YALNIZCA gereken dosyaları (10 MSBT + GUI/Fonts)
   geçici dizine çıkarır.
2. `ceviri/msbt/Strings.csv` tablosundaki TR sütununu 10 dil MSBT dosyasına yazar.
   Türkçe glifler bitmap fontlarda alias kod noktalarıyla taşındığı için metin
   yazılırken `ALIAS` dönüşümü uygulanır (ğ→«, Ğ→™, ı→©, İ→®, ş→ª, Ş→»).
3. BeachBold (FontDefault) ve ValleyBOLD (CaseFilesFont) bitmap fontlarının EU
   atlas + harita dosyalarına Türkçe glifleri çizer.
4. `yama/riivolution/SFIP01.xml` dosyasını üretir.

Kullanım:
    python "araclar/yama_uret.py"
    python "araclar/yama_uret.py" --yeniden-cikar
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import msbt_arac  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "SFIP01"
WBFS = Path(r"E:\wbfs\Mystery Case Files - The Malgrave Incident [SFIP01]\SFIP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DISC_UI = "files/Scripts/common/UI"
DISC_FONT = "files/GUI/Fonts"
DIL_DOSYALARI = [
    "Strings_Dutch.msbt", "Strings_EU_English.msbt", "Strings_EU_French.msbt",
    "Strings_EU_German.msbt", "Strings_EU_Italian.msbt", "Strings_EU_Spanish.msbt",
    "Strings_JP_Japanese.msbt", "Strings_US_English.msbt", "Strings_US_French.msbt",
    "Strings_US_Spanish.msbt",
]
# Türkçe harf -> bitmap font alias kod noktası (her iki fontta aynı).
ALIAS = {"ğ": "«", "Ğ": "™", "ı": "©", "İ": "®", "ş": "ª", "Ş": "»"}
GERI_ALIAS = {v: k for k, v in ALIAS.items()}
FONT_YOK = str.maketrans({"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"})

FONTLAR = {
    "BeachBold": {
        "tga": "BeachBold_EU_01.tga", "bmp": "BeachBold_EU_01.bmp",
        "ttf": r"C:\Windows\Fonts\georgiab.ttf", "size": 39, "baseline": 54, "rgb": (255, 255, 255),
        "kutular": {"«": (175, 18, 199, 63), "™": (62, 18, 96, 63), "©": (106, 18, 146, 63),
                    "®": (205, 18, 237, 63), "ª": (154, 18, 172, 63), "»": (309, 18, 333, 63)},
    },
    "ValleyBOLD": {
        "tga": "ValleyBOLD_EU_01.tga", "bmp": "Valley_EU_01.bmp",
        "ttf": r"C:\Windows\Fonts\ariblk.ttf", "size": 16, "baseline": 28, "rgb": (30, 30, 30),
        "kutular": {"«": (102, 12, 116, 31), "™": (50, 12, 67, 31), "©": (70, 12, 80, 31),
                    "®": (122, 10, 132, 31), "ª": (83, 12, 96, 31), "»": (165, 12, 178, 31)},
    },
}


def kaynak_var() -> bool:
    return (KAYNAK / "DATA" / DISC_UI / "Strings_US_English.msbt").is_file() and (KAYNAK / "DATA" / DISC_FONT / "BeachBold_EU_01.tga").is_file()


def kaynak_cikar(yenile: bool = False) -> None:
    if kaynak_var() and not yenile:
        return
    print("Gereken dosyalar WBFS imajından çıkarılıyor (mesajlar + GUI fontları)...")
    KAYNAK.mkdir(parents=True, exist_ok=True)
    sonuc = subprocess.run(
        [str(WIT), "extract", str(WBFS),
         "--files", "+/files/Scripts/common/UI/*",
         "--files", "+/files/GUI/Fonts/*",
         "--dest", str(KAYNAK), "--overwrite"],
        capture_output=True,
    )
    if not kaynak_var():
        raise RuntimeError("wit extract başarısız: " + sonuc.stderr.decode("utf-8", "replace")[-500:])


def glif_uret(font: ImageFont.FreeTypeFont, ch: str, max_w: int):
    b = font.getbbox(ch, anchor="ls")
    x0, y0, x1, y1 = b
    w, h = x1 - x0, y1 - y0
    canvas = Image.new("L", (w + 8, h + 8), 0)
    ImageDraw.Draw(canvas).text((4 - x0, 4 - y0), ch, font=font, fill=255, anchor="ls")
    mask = canvas.crop((4, 4, 4 + w, 4 + h))
    if w > max_w:
        mask = mask.resize((max_w, h), Image.Resampling.LANCZOS)
    return mask, (x0, y0)


def fontlari_yamala() -> int:
    hedef_klasor = YAMA / "riivolution" / ID6 / DISC_FONT
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    for ad, ayar in FONTLAR.items():
        tga = Image.open(KAYNAK / "DATA" / DISC_FONT / ayar["tga"]).convert("RGBA")
        bmp = Image.open(KAYNAK / "DATA" / DISC_FONT / ayar["bmp"]).convert("RGB")
        ta, ba = np.array(tga), np.array(bmp)
        import os
        if os.environ.get("SFIP01_FONT_MODE")!="generated":
            from font_work import apply
            src=KAYNAK / "DATA" / DISC_FONT
            ta,ba=apply(ad,(src/ayar["tga"]).read_bytes(),(src/ayar["bmp"]).read_bytes(),ta,ba)
            Image.fromarray(ta, "RGBA").save(hedef_klasor / ayar["tga"])
            Image.fromarray(ba, "RGB").save(hedef_klasor / ayar["bmp"])
            continue
        font = ImageFont.truetype(ayar["ttf"], ayar["size"])
        for tr, alias in ALIAS.items():
            x1, y1, x2, y2 = ayar["kutular"][alias]
            old_w = x2 - x1 + 1
            b = font.getbbox(tr, anchor="ls")
            ink_w = b[2] - b[0]
            target_w = min(ink_w + 2, old_w)
            mask, (gx0, gy0) = glif_uret(font, tr, max(1, target_w - 1))
            gy = ayar["baseline"] + gy0
            if gy < y1 or gy + mask.height - 1 > y2:
                raise RuntimeError(f"{ad}/{tr}: dikey taşma gy={gy} h={mask.height} kutu={(x1,y1,x2,y2)}")
            ta[y1:y2 + 1, x1:x2 + 1, 3] = 0
            ta[y1:y2 + 1, x1:x2 + 1, 0:3] = ayar["rgb"]
            m = np.array(mask)
            px = x1 + 1
            ta[gy:gy + mask.height, px:px + mask.width, 0:3] = ayar["rgb"]
            ta[gy:gy + mask.height, px:px + mask.width, 3] = np.maximum(
                ta[gy:gy + mask.height, px:px + mask.width, 3], m
            )
            ba[y1:y2 + 1, x1:x2 + 1] = (0, 0, 0)
            nx2 = x1 + target_w - 1
            ba[y1, x1:nx2 + 1] = (0, 255, 0)
            ba[y2, x1:nx2 + 1] = (0, 255, 0)
            ba[y1:y2 + 1, x1] = (0, 255, 0)
            ba[y1:y2 + 1, nx2] = (0, 255, 0)
            print(f"FONT {ad}: {tr} -> {alias} kutu=({x1},{y1},{nx2},{y2}) glif={mask.width}x{mask.height}")
        Image.fromarray(ta, "RGBA").save(hedef_klasor / ayar["tga"])
        Image.fromarray(ba, "RGB").save(hedef_klasor / ayar["bmp"])
    return len(FONTLAR)


def main() -> int:
    ap = argparse.ArgumentParser(description="Mystery Case Files: The Malgrave Incident (SFIP01) Türkçe yama üreticisi")
    ap.add_argument("--yeniden-cikar", action="store_true", help="Geçici kaynağı yeniden çıkar")
    args = ap.parse_args()
    kaynak_cikar(yenile=args.yeniden_cikar)

    URETIM.mkdir(parents=True, exist_ok=True)
    yama_dosya_klasoru = YAMA / "riivolution" / ID6
    # Only overwrite the known 14 files; never recursively delete a patch directory.
    expected_paths = {DISC_UI + "/" + f for f in DIL_DOSYALARI} | {DISC_FONT + "/" + a[k] for a in FONTLAR.values() for k in ("tga", "bmp")}
    if yama_dosya_klasoru.exists():
        actual = {p.relative_to(yama_dosya_klasoru).as_posix() for p in yama_dosya_klasoru.rglob("*") if p.is_file()}
        assert actual <= expected_paths, ("Beklenmedik yama dosyaları", actual - expected_paths)

    with (CEVIRI / "Strings.csv").open(encoding="utf-8-sig", newline="") as f:
        satirlar = list(csv.DictReader(f))
    tr_map = {s["anahtar"]: (s.get("TR") or "") for s in satirlar}
    source, _ = msbt_arac.dosya_oku(KAYNAK / "DATA" / DISC_UI / "Strings_US_English.msbt")
    assert len(satirlar) == len(tr_map) == len(source.etiketler) == 2425
    sig = lambda t: re.findall(r"\\n|\\(?!n)|[@~*]|XX", t)
    for row, key, raw in zip(satirlar, source.etiketler, source.metinler_ham):
        en = msbt_arac.ham_metin(raw, source.endian, source.kodlama)
        assert row["anahtar"] == key and row["EN"] == en
        assert bool(row["TR"]) == bool(en) and sig(row["TR"]) == sig(en), key
    for ad in DIL_DOSYALARI:
        assert (KAYNAK / "DATA" / DISC_UI / ad).is_file(), ad
    for tr in tr_map.values():
        for a in ALIAS.values():
            if a in tr:
                raise RuntimeError(f"TR metninde alias çakışması: {a!r}")

    def msbt_metni(metin: str) -> str:
        return "".join(ALIAS.get(c, c) for c in metin)

    uretilen = dogrulanan = 0
    for ad in DIL_DOSYALARI:
        sablon = KAYNAK / "DATA" / DISC_UI / ad
        assert sablon.is_file(), sablon
        m, _ = msbt_arac.dosya_oku(sablon)
        yeni = []
        for etiket, ham in zip(m.etiketler, m.metinler_ham):
            orijinal = msbt_arac.ham_metin(ham, m.endian, m.kodlama)
            tr = tr_map.get(etiket, "")
            yeni.append(msbt_metni(tr) if tr.strip() else orijinal)
        veri = msbt_arac.kur(m, yeni)
        ham_cikti = URETIM / ad
        ham_cikti.write_bytes(veri)
        m2, _ = msbt_arac.dosya_oku(ham_cikti)
        if m2.etiketler != m.etiketler:
            raise RuntimeError(f"{ad}: etiket listesi değişti")
        for i, (e, ham2) in enumerate(zip(m2.etiketler, m2.metinler_ham)):
            bulunan = msbt_arac.ham_metin(ham2, m2.endian, m2.kodlama)
            if bulunan != yeni[i]:
                raise RuntimeError(f"{ad}/{e}: beklenen {yeni[i]!r}, bulunan {bulunan!r}")
        dogrulanan += 1
        hedef = yama_dosya_klasoru / DISC_UI / ad
        hedef.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ham_cikti, hedef)
        uretilen += 1
        print(f"OK {ad}: {len(yeni)} mesaj")

    font_sayisi = fontlari_yamala()
    xml = riivolution_xml.uret(ID6, YAMA, "Mystery Case Files: The Malgrave Incident Türkçe Yama",
                              "araclar/yama_uret.py tarafından üretildi")
    print(f"{uretilen} mesaj dosyası, {font_sayisi} font üretildi; {dogrulanan} MSBT doğrulandı. XML: {xml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
