#!/usr/bin/env python3
"""Wii Play: Motion [SC8P01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS imajından YALNIZCA gereken dosyaları (mesajlar + fontlar)
   geçici dizine çıkarır (tüm oyun değil; birkaç MB).
2. `ceviri/msbt/*.csv` tablolarındaki TR sütununu şablon MSBT dosyalarına yazar.
3. Üretilen her MSBT'yi şablonla karşılaştırır (etiket listesi, metin, biçim etiketleri).
4. Altı BRFNT yazı tipine (text_box01..03 + edge) Türkçe glifleri (ğ, Ğ, ı, İ, ş, Ş)
   ekler; ğ/ı/İ/ş/Ş/Ğ artık gerçek gliflerle görünür.
5. Çıktıyı altı dil klasörüne de kopyalar; konsol dili ne olursa olsun Türkçe görünür.
6. `yama/riivolution/SC8P01.xml` dosyasını üretir.

Kullanım:
    python "Wii Play - Motion [SC8P01]/araclar/yama_uret.py"
    python "Wii Play - Motion [SC8P01]/araclar/yama_uret.py" --yeniden-cikar
    python "Wii Play - Motion [SC8P01]/araclar/yama_uret.py" --ascii-yedek   # fontsuz deneme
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

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_kapsama  # noqa: E402
import brfnt_tr  # noqa: E402
from font_dogrula import verify_archive
import lz77  # noqa: E402
import msbt_arac  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "SC8P01"
WBFS = Path(r"E:\wbfs\Wii Play - Motion [SC8P01]\SC8P01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
# wit (cygwin) ASCII olmayan yollarda çıkaramıyor; kaynaklar geçici dizine çıkarılır.
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
if not KAYNAK.is_dir():
    mevcut = Path.home() / "AppData/Local/Temp/opencode/wii/SC8P01/kaynak"
    if mevcut.is_dir():
        KAYNAK = mevcut
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DISC_MESAJ = "files/common/mess/bin"
DISC_FONT = "files/common/font"
DILLER = ["EU_English", "EU_French", "EU_German", "EU_Italian", "EU_Spanish", "EU_Dutch"]
ANA_DIL = "EU_English"
FONTLAR = [
    "text_box01.arc.lz",
    "text_box01edge.arc.lz",
    "text_box02.arc.lz",
    "text_box02edge.arc.lz",
    "text_box03.arc.lz",
    "text_box03edge.arc.lz",
]
# Font yaması kapatılırsa (--ascii-yedek) eksik gliflerin okunabilir karşılıkları.
FONT_YOK = str.maketrans({"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"})


def kaynak_var() -> bool:
    return (KAYNAK / "DATA" / DISC_MESAJ / ANA_DIL).is_dir() and (KAYNAK / "DATA" / DISC_FONT / FONTLAR[0]).is_file()


def kaynak_cikar(yenile: bool = False) -> None:
    if kaynak_var() and not yenile:
        return
    print("Gereken dosyalar WBFS imajından çıkarılıyor (yalnız mesajlar + fontlar)...")
    KAYNAK.mkdir(parents=True, exist_ok=True)
    sonuc = subprocess.run(
        [
            str(WIT), "extract", str(WBFS),
            "--files", "+/files/common/mess/*",
            "--files", "+/files/common/font/*",
            "--dest", str(KAYNAK), "--overwrite",
        ],
        capture_output=True,
    )
    if not kaynak_var():
        raise RuntimeError("wit extract başarısız: " + sonuc.stderr.decode("utf-8", "replace")[-500:])


def tr_metin(metin: str, ascii_yedek: bool) -> str:
    return metin.translate(FONT_YOK) if ascii_yedek else metin


def kullanilan_karakterler() -> set[str]:
    kul: set[str] = set()
    for csv_yol in CEVIRI.glob("*.csv"):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            for satir in csv.DictReader(f):
                for k, v in satir.items():
                    if k != "anahtar" and v:
                        kul.update(v)
    return kul


def fontlari_yamala(asli_yedek: bool) -> int:
    """Altı BRFNT'ye Türkçe glifleri ekler; yama klasörüne yazar."""
    kul = kullanilan_karakterler()
    hedef_klasor = YAMA / "riivolution" / ID6 / DISC_FONT
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    say = 0
    for ad in FONTLAR:
        kaynak = KAYNAK / "DATA" / DISC_FONT / ad
        if not kaynak.exists():
            raise FileNotFoundError(f"Font kaynağı yok: {kaynak}")
        ham = kaynak.read_bytes()
        sik = ham[0]
        coz = lz77.ac(ham)
        yeni, rapor = brfnt_tr.font_isle(coz, kul)
        from font_varliklari import apply_archive
        yeni = apply_archive(coz, yeni, ad, kul)
        # Doğrulama: yeni fontta altı harf de haritalanıyor ve eski harfler korunuyor mu?
        font = brfnt_tr.Font(yeni)
        for tr in "çÇğĞıİöÖşŞüÜ":
            if ord(tr) not in font.cmap:
                raise RuntimeError(f"{ad}: {tr} haritalanmadı")
        for korunan in "çöüÇÖÜaGgSsIi":
            if ord(korunan) not in font.cmap:
                raise RuntimeError(f"{ad}: {korunan} kayboldu")
        cikti = lz77.sikistir_lz10(yeni) if sik == lz77.LZ10 else lz77.sikistir_lz11(yeni)
        verify_archive(coz, lz77.ac(cikti), "wbf1.brfnt", kul, ad)
        (hedef_klasor / ad).write_bytes(cikti)
        print(
            f"FONT {ad}: glifler=" + ", ".join(f"{k}->{v}" for k, v in rapor["glifler"].items())
            + " | değişen CMAP: " + ", ".join(f"{d['eski_kod']}->{d['yeni_kod']}" for d in rapor["cmap_degisen"])
        )
        say += 1
    return say


def main() -> int:
    ap = argparse.ArgumentParser(description="Wii Play: Motion Türkçe yama üreticisi")
    ap.add_argument("--ascii-yedek", action="store_true", help="Fontları yamalama; eksik harfleri ASCII karşılığına çevir")
    ap.add_argument("--kaynak-dizin", help="Önceden çıkarılmış DATA klasörü")
    ap.add_argument("--yeniden-cikar", action="store_true", help="Geçici kaynağı yeniden çıkar")
    ap.add_argument("--font-only", action="store_true", help="Sadece özgün font paketlerinden Türkçe font üret")
    args = ap.parse_args()

    global KAYNAK
    if args.kaynak_dizin:
        secilen = Path(args.kaynak_dizin).resolve()
        KAYNAK = secilen.parent if secilen.name.upper() == "DATA" else secilen
        if not (KAYNAK / "DATA" / DISC_MESAJ / ANA_DIL).is_dir():
            raise ValueError("--kaynak-dizin: DATA veya DATA içeren çıkarma klasörü gerekli")
    elif args.ascii_yedek:
        # Yalnız mesajlar gerekli: font çıkarmadan devam
        if not (KAYNAK / "DATA" / DISC_MESAJ / ANA_DIL).is_dir():
            kaynak_cikar(yenile=args.yeniden_cikar)
    else:
        kaynak_cikar(yenile=args.yeniden_cikar)

    if args.font_only:
        if args.ascii_yedek: raise ValueError("Font-only ve ASCII yedek birlikte kullanılamaz")
        print(f"{fontlari_yamala(False)} font, HATA0")
        return 0
    URETIM.mkdir(parents=True, exist_ok=True)
    yama_dosya_klasoru = YAMA / "riivolution" / ID6
    if args.ascii_yedek and any((yama_dosya_klasoru / DISC_FONT / ad).exists() for ad in FONTLAR):
        raise RuntimeError("ASCII denemesi için mevcut font yamalarını silmeyin; ayrı çıktı kullanın.")

    # Validate all six native source languages before writing output.
    signature = re.compile(r"⟦MSBT:[^⟧]+⟧|\[[^\]]+\]")
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        keys = [r["anahtar"] for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"{csv_yol}: duplicate keys")
        for lang, col in zip(DILLER, ("EN", "FR", "DE", "IT", "ES", "NL")):
            original, _ = msbt_arac.dosya_oku(KAYNAK / "DATA" / DISC_MESAJ / lang / (csv_yol.stem + ".msbt.lz"))
            values = {key: msbt_arac.ham_metin(raw, original.endian, original.kodlama) for key, raw in zip(original.etiketler, original.metinler_ham)}
            if set(values) != set(keys) or any(values[r["anahtar"]] != r[col] for r in rows):
                raise ValueError(f"{csv_yol}: source mismatch {col}")
        for r in rows:
            if r["TR"].strip() and signature.findall(r["TR"]) != signature.findall(r["EN"]):
                raise ValueError(f"{csv_yol}: token mismatch {r['anahtar']}")

    uretilen = dogrulanan = 0
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            satirlar = list(csv.DictReader(f))
        if not any((s.get("TR") or "").strip() for s in satirlar):
            continue
        ad = csv_yol.stem
        msbt_adi = f"{ad}.msbt.lz"
        sablon = KAYNAK / "DATA" / DISC_MESAJ / ANA_DIL / msbt_adi
        if not sablon.exists():
            print(f"ATLA {csv_yol.name}: şablon yok ({sablon})")
            continue

        m, sik = msbt_arac.dosya_oku(sablon)
        tr_map = {s["anahtar"]: (s.get("TR") or "") for s in satirlar}
        yeni = []
        for etiket, ham in zip(m.etiketler, m.metinler_ham):
            orijinal = msbt_arac.ham_metin(ham, m.endian, m.kodlama)
            tr = tr_map.get(etiket, "")
            yeni.append(tr_metin(tr, args.ascii_yedek) if tr.strip() else orijinal)
        veri = msbt_arac.kur(m, yeni)
        ham_cikti = URETIM / msbt_adi
        ham_cikti.write_bytes(lz77.sikistir_lz10(veri) if sik == lz77.LZ10 else lz77.sikistir_lz11(veri))

        # Doğrula: yeniden oku, etiketler aynı mı ve her metin beklendiği gibi mi?
        m2, _ = msbt_arac.dosya_oku(ham_cikti)
        if m2.etiketler != m.etiketler:
            raise RuntimeError(f"{msbt_adi}: etiket listesi değişti")
        for i, (e, ham2) in enumerate(zip(m2.etiketler, m2.metinler_ham)):
            bulunan = msbt_arac.ham_metin(ham2, m2.endian, m2.kodlama)
            if bulunan != yeni[i]:
                raise RuntimeError(f"{msbt_adi}/{e}: beklenen {yeni[i]!r}, bulunan {bulunan!r}")
        dogrulanan += 1

        for dil in DILLER:
            hedef = yama_dosya_klasoru / DISC_MESAJ / dil / msbt_adi
            hedef.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ham_cikti, hedef)
        uretilen += 1
        print(f"OK {msbt_adi}: {len(yeni)} mesaj, {sum(1 for s in satirlar if (s.get('TR') or '').strip())} çeviri")

    if not uretilen:
        print("HATA: çevrilmiş CSV bulunamadı", file=sys.stderr)
        return 1
    font_sayisi = 0
    if not args.ascii_yedek:
        font_sayisi = fontlari_yamala(args.ascii_yedek)
    xml = riivolution_xml.uret(ID6, YAMA, "Wii Play: Motion Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("SC8P01")
    print(f"{uretilen} mesaj dosyası, {font_sayisi} font üretildi; {dogrulanan} MSBT doğrulandı. XML: {xml}")
    print(f"SD karta kopyalanacak klasör: {YAMA / 'riivolution'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
