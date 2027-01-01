#!/usr/bin/env python3
"""Kirby's Adventure Wii / Kirby Wii [SUKP01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS imajından YALNIZCA gereken dosyaları (20 MSBT × 5 dil + 9 font)
   geçici dizine çıkarır (tüm oyun değil; birkaç MB).
2. `ceviri/msbt/*.csv` tablolarındaki TR sütununu şablon MSBT'lere yazar,
   etiket listesi ve metinleri doğrular.
3. Çıktıyı beş dil klasörüne de kopyalar (EU_English, EU_French, EU_German,
   EU_Italian, EU_Spanish); konsol dili fark etmez.
4. 9 BRFNT yazı tipine `brfnt_tr` ile Türkçe glifleri (ğ, Ğ, ı, İ, ş, Ş) ekler.
5. `yama/riivolution/SUKP01.xml` dosyasını üretir.

Kullanım:
    python "araclar/yama_uret.py"
    python "araclar/yama_uret.py" --yeniden-cikar
    python "araclar/yama_uret.py" --ascii-yedek   # fontları yamalama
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
import brfnt_tr  # noqa: E402
import msbt_arac  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "SUKP01"
WBFS = Path(r"E:\wbfs\Kirby Wii [SUKP01]\SUKP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak"
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DISC_MSG = "files/msg"
DISC_FONT = "files/font/jp"
DILLER = ["EU_English", "EU_French", "EU_German", "EU_Italian", "EU_Spanish"]
ANA_DIL = "EU_English"
FONTLAR = [
    "CommonEB.brfnt",
    "CommonEBOL.brfnt",
    "CommonEBOLP.brfnt",
    "CommonEBP.brfnt",
    "GunShooting.brfnt",
    "Movie.brfnt",
    "Setsuna1.brfnt",
    "Setsuna2.brfnt",
    "StaffCredits.brfnt",
]
# Font yaması kapatılırsa (--ascii-yedek) eksik gliflerin okunabilir karşılıkları.
FONT_YOK = str.maketrans({"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"})


def kaynak_var() -> bool:
    return (KAYNAK / "DATA" / DISC_MSG / ANA_DIL / "Common.msbt").is_file() and (KAYNAK / "DATA" / DISC_FONT / FONTLAR[0]).is_file()


def kaynak_cikar(yenile: bool = False) -> None:
    if kaynak_var() and not yenile:
        return
    print("Gereken dosyalar WBFS imajından çıkarılıyor (yalnız mesajlar + fontlar)...")
    KAYNAK.mkdir(parents=True, exist_ok=True)
    sonuc = subprocess.run(
        [
            str(WIT), "extract", str(WBFS),
            "--files", "+/files/msg/*",
            "--files", "+/files/font/*",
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


def fontlari_yamala() -> int:
    from font_dogrula import verify
    csv_snapshot = {p: p.read_bytes() for p in sorted(CEVIRI.glob("*.csv"))}
    kul = kullanilan_karakterler()
    hedef_klasor = YAMA / "riivolution" / ID6 / DISC_FONT
    source = {KAYNAK / "DATA" / DISC_FONT / ad: (KAYNAK / "DATA" / DISC_FONT / ad).read_bytes() for ad in FONTLAR}
    previous = {hedef_klasor / ad: (hedef_klasor / ad).read_bytes() if (hedef_klasor / ad).exists() else None for ad in FONTLAR}
    outputs = {}
    for path,data in source.items():
        yeni, rapor = brfnt_tr.font_isle(data, kul)
        from font_assets import apply as apply_font_assets
        yeni = apply_font_assets(path.name,data,yeni)
        verify(path.name,data,yeni,kul)
        outputs[hedef_klasor / path.name] = yeni
    if set(CEVIRI.glob("*.csv")) != set(csv_snapshot) or any(p.read_bytes()!=d for p,d in csv_snapshot.items()):
        raise RuntimeError("Çeviri tabloları işlem sırasında değişti")
    if any(p.read_bytes()!=d for p,d in source.items()) or any((p.read_bytes() if p.exists() else None)!=d for p,d in previous.items()):
        raise RuntimeError("Font kaynağı/çıktısı işlem sırasında değişti")
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    for path,data in outputs.items():
        path.write_bytes(data)
    return len(outputs)


def main() -> int:
    ap = argparse.ArgumentParser(description="Kirby Wii (SUKP01) Türkçe yama üreticisi")
    ap.add_argument("--ascii-yedek", action="store_true", help="Fontları yamalama; eksik harfleri ASCII karşılığına çevir")
    ap.add_argument("--yeniden-cikar", action="store_true", help="Geçici kaynağı yeniden çıkar")
    ap.add_argument("--font-only", action="store_true", help="Sadece 9 fontu üret; metin ve XML değişmez")
    args = ap.parse_args()
    if args.font_only:
        if args.ascii_yedek or args.yeniden_cikar:
            ap.error("--font-only yalnız mevcut kaynak fontları kullanır")
        print(f"{fontlari_yamala()} font üretildi")
        return 0

    kaynak_cikar(yenile=args.yeniden_cikar)

    URETIM.mkdir(parents=True, exist_ok=True)
    yama_dosya_klasoru = YAMA / "riivolution" / ID6

    # Validate every multilingual source table and the exact native token sequence before writing.
    langcols=dict(zip(("EN","FR","DE","IT","ES"),DILLER))
    sig=lambda t:re.findall(r"⟦MSBT:[0-9A-F]+⟧",t)
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
        assert len({r['anahtar'] for r in rows})==len(rows)
        for col,lang in langcols.items():
            m,sik=msbt_arac.dosya_oku(KAYNAK/"DATA"/DISC_MSG/lang/(csv_yol.stem+".msbt"))
            native={k:msbt_arac.ham_metin(h,m.endian,m.kodlama) for k,h in zip(m.etiketler,m.metinler_ham)}
            assert not sik and set(native)=={r['anahtar'] for r in rows}
            assert all(native[r['anahtar']]==r[col] for r in rows),(csv_yol,col)
            if col=='EN':assert list(native)==[r['anahtar'] for r in rows]
        assert all(not r['TR'].strip() or sig(r['TR'])==sig(r['EN']) for r in rows),csv_yol

    uretilen = dogrulanan = 0
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            satirlar = list(csv.DictReader(f))
        if not any((s.get("TR") or "").strip() for s in satirlar):
            continue
        ad = csv_yol.stem
        msbt_adi = f"{ad}.msbt"
        sablon = KAYNAK / "DATA" / DISC_MSG / ANA_DIL / msbt_adi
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
        ham_cikti.write_bytes(veri)

        # Doğrula
        m2, _ = msbt_arac.dosya_oku(ham_cikti)
        if m2.etiketler != m.etiketler:
            raise RuntimeError(f"{msbt_adi}: etiket listesi değişti")
        for i, (e, ham2) in enumerate(zip(m2.etiketler, m2.metinler_ham)):
            bulunan = msbt_arac.ham_metin(ham2, m2.endian, m2.kodlama)
            if bulunan != yeni[i]:
                raise RuntimeError(f"{msbt_adi}/{e}: beklenen {yeni[i]!r}, bulunan {bulunan!r}")
        dogrulanan += 1

        for dil in DILLER:
            hedef = yama_dosya_klasoru / DISC_MSG / dil / msbt_adi
            hedef.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ham_cikti, hedef)
        uretilen += 1
        print(f"OK {msbt_adi}: {len(yeni)} mesaj, {sum(1 for s in satirlar if (s.get('TR') or '').strip())} çeviri")

    if not uretilen:
        print("HATA: çevrilmiş CSV bulunamadı", file=sys.stderr)
        return 1
    font_sayisi = 0
    if not args.ascii_yedek:
        font_sayisi = fontlari_yamala()
    xml = riivolution_xml.uret(ID6, YAMA, "Kirby Wii Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("SUKP01")
    print(f"{uretilen} mesaj dosyası, {font_sayisi} font üretildi; {dogrulanan} MSBT doğrulandı. XML: {xml}")
    print(f"SD karta kopyalanacak klasör: {YAMA / 'riivolution'}")
    return 0


# Üretimden sonra fontları onar: CMAP araması ve dış çizgi (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SUKP01")

if __name__ == "__main__":
    raise SystemExit(main())
