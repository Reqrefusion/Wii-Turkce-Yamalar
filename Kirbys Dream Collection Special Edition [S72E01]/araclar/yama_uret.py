#!/usr/bin/env python3
"""Kirby's Dream Collection Special Edition [S72E01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS imajından YALNIZCA gereken dosyaları (18 MSBT + 8 BRFNT font)
   geçici dizine çıkarır (tüm oyun değil; birkaç MB).
2. `ceviri/msbt/*.csv` tablolarındaki TR sütununu şablon MSBT'lere yazar,
   etiket listesi ve metinleri doğrular.
3. Çıktıyı US_English klasörüne kopyalar.
4. 8 BRFNT yazı tipine `brfnt_tr` ile Türkçe glifleri (ğ, Ğ, ı, İ, ş, Ş) ekler.
   (ExternalChar.brfnt özel amaçlı olduğu için atlanır.)
5. `yama/riivolution/S72E01.xml` dosyasını üretir.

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
import tempfile
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import msbt_arac  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "S72E01"
WBFS = Path(r"E:\wbfs\Kirbys Dream Collection Special Edition [S72E01]\S72E01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
if not KAYNAK.is_dir():
    fallback = Path.home() / "AppData/Local/Temp/opencode/wii/S72E01/kaynak"
    if fallback.is_dir():
        KAYNAK = fallback
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DISC_MSG = "files/msg"
DISC_FONT = "files/font/jp"
DILLER = ["US_English"]
ANA_DIL = "US_English"
FONTLAR = [
    "Arare.brfnt",
    "CommonEB.brfnt",
    "CommonEBFixed.brfnt",
    "CommonEBOL.brfnt",
    "CommonEBOLFixed.brfnt",
    "Skip.brfnt",
    "SkipOutline.brfnt",
    "StaffCredits.brfnt",
]
# Font yaması kapatılırsa (--ascii-yedek) eksik gliflerin okunabilir karşılıkları.
FONT_YOK = str.maketrans({"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"})


def kaynak_var() -> bool:
    return (KAYNAK / DISC_MSG / ANA_DIL / "Common.msbt").is_file() and (KAYNAK / DISC_FONT / FONTLAR[0]).is_file()


def kaynak_cikar(yenile: bool = False) -> None:
    if kaynak_var() and not yenile:
        return
    print("Gereken dosyalar WBFS imajından çıkarılıyor (yalnız mesajlar + fontlar)...")
    KAYNAK.mkdir(parents=True, exist_ok=True)
    sonuc = subprocess.run(
        [
            str(WIT), "extract", str(WBFS),
            "--files", "+/files/msg/*",
            "--files", "+/files/font/jp/*",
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
    return kul | set(map(chr, range(32,127))) | set(brfnt_tr.TAM_HEDEFLER)


def fontlari_yamala() -> int:
    kul = kullanilan_karakterler()
    hedef_klasor = YAMA / "riivolution" / ID6 / DISC_FONT
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    say = 0
    for ad in FONTLAR:
        kaynak = KAYNAK / DISC_FONT / ad
        if not kaynak.exists():
            raise FileNotFoundError(f"Font kaynağı yok: {kaynak}")
        yeni, rapor = brfnt_tr.font_isle(kaynak.read_bytes(), kul)
        from font_varliklari import apply
        yeni = apply(kaynak.read_bytes(), yeni, kaynak.stem)
        font = brfnt_tr.Font(yeni)
        for tr in brfnt_tr.TAM_HEDEFLER:
            if ord(tr) not in font.cmap:
                raise RuntimeError(f"{ad}: {tr} haritalanmadı")
        for korunan in "çöüÇÖÜaGgSsIi":
            if ord(korunan) not in font.cmap:
                raise RuntimeError(f"{ad}: {korunan} kayboldu")
        (hedef_klasor / ad).write_bytes(yeni)
        print(
            f"FONT {ad}: glifler=" + ", ".join(f"{k}->{v}" for k, v in rapor["glifler"].items())
            + " | CMAP: " + ", ".join(f"{d['eski_kod']}->{d['yeni_kod']}" for d in rapor["cmap_degisen"])
        )
        say += 1
    return say


def _uret() -> int:
    ap = argparse.ArgumentParser(description="Kirby's Dream Collection (S72E01) Türkçe yama üreticisi")
    ap.add_argument("--ascii-yedek", action="store_true", help="Fontları yamalama; eksik harfleri ASCII karşılığına çevir")
    ap.add_argument("--yeniden-cikar", action="store_true", help="Geçici kaynağı yeniden çıkar")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    kaynak_cikar(yenile=args.yeniden_cikar)

    URETIM.mkdir(parents=True, exist_ok=True)
    yama_dosya_klasoru = YAMA / "riivolution" / ID6

    # Reject stale CSVs, missing/duplicate keys and changed control tokens before building.
    signature = re.compile(r"⟦MSBT:[^⟧]+⟧")
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        native, _ = msbt_arac.dosya_oku(KAYNAK / DISC_MSG / ANA_DIL / (csv_yol.stem + ".msbt"))
        source = {key: msbt_arac.ham_metin(raw, native.endian, native.kodlama) for key,raw in zip(native.etiketler,native.metinler_ham)}
        keys = [r["anahtar"] for r in rows]
        if len(keys) != len(set(keys)) or set(keys) != set(source) or any(r["EN"] != source[r["anahtar"]] for r in rows):
            raise ValueError(f"{csv_yol}: source mismatch")
        if any(r["TR"].strip() and signature.findall(r["TR"]) != signature.findall(r["EN"]) for r in rows):
            raise ValueError(f"{csv_yol}: token mismatch")

    uretilen = dogrulanan = 0
    for csv_yol in sorted(CEVIRI.glob("*.csv")):
        with csv_yol.open(encoding="utf-8-sig", newline="") as f:
            satirlar = list(csv.DictReader(f))
        if not any((s.get("TR") or "").strip() for s in satirlar):
            continue
        ad = csv_yol.stem
        msbt_adi = f"{ad}.msbt"
        sablon = KAYNAK / DISC_MSG / ANA_DIL / msbt_adi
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
    from vc_st10 import uret as vc_uret
    vc_uret(YAMA)
    from native_home import build as home_build
    home_build(YAMA)
    from native_strap import build as strap_build
    strap_build(YAMA)
    from vc_manual import build as vc_manual_build
    vc_manual_build(YAMA)
    xml = riivolution_xml.uret(ID6, YAMA, "Kirby's Dream Collection Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    from vc_system import build as vc_system_build
    vc_system_build(YAMA, xml)
    from n64_vc import build as n64_vc_build
    n64_vc_build(YAMA, xml)
    print(f"{uretilen} mesaj dosyası, {font_sayisi} font üretildi; {dogrulanan} MSBT doğrulandı. XML: {xml}")
    return 0



def main():
    global YAMA,URETIM
    final=YAMA;original_uretim=URETIM;checking="--check" in sys.argv
    with tempfile.TemporaryDirectory(prefix=ID6+"-build-") as tmp:
        YAMA=Path(tmp)
        if checking:URETIM=YAMA/"work"
        try:
            sonuc=_uret()
            if sonuc not in (None,0):
                return sonuc
            staged=YAMA/"riivolution"
            if checking:
                existing=final/"riivolution"
                files={p.relative_to(staged) for p in (staged/ID6).rglob("*") if p.is_file()}
                assert files=={p.relative_to(existing) for p in (existing/ID6).rglob("*") if p.is_file()}
                for p in files:assert (existing/p).read_bytes()==(staged/p).read_bytes(),p
                old=(existing/(ID6+".xml")).read_bytes();new=(staged/(ID6+".xml")).read_bytes()
                if b'\r\n' in old:new=new.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
                assert old==new
                print("URETIM HATA 0",len(files),"payloads and XML byte exact")
                return 0
            for src in sorted((staged/ID6).rglob("*")):
                if src.is_file():
                    dst=final/"riivolution"/src.relative_to(staged)
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
                        f.write(src.read_bytes()); pending=Path(f.name)
                    try: os.replace(pending,dst)
                    finally:
                        if pending.exists(): pending.unlink()
            src=staged/(ID6+".xml")
            dst=final/"riivolution"/src.name
            with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
                f.write(src.read_bytes()); pending=Path(f.name)
            try: os.replace(pending,dst)
            finally:
                if pending.exists(): pending.unlink()
        finally:
            YAMA=final;URETIM=original_uretim
    print("Yama:", final/"riivolution")
    return 0

# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "S72E01")

if __name__ == "__main__":
    raise SystemExit(main())
