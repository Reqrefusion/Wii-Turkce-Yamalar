#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Çevrilmiş HOME menüsü dokularını, HOME menüsü hâlâ İngilizce olan oyunlara aktarır.

HOME menüsü Wii SDK'sından gelir; etiket dokuları oyunlar arasında büyük oranda birebir aynıdır.
Yaması olan oyunlardaki (özgün doku -> Türkçe doku) çiftleri toplanır ve doku SHA-256'sı
eşleşen her yere yazılır. Doku boyutu ve biçimi değişmez; başka hiçbir bayta dokunulmaz.

    python -X utf8 araclar/home_aktar.py                 # bütün oyunlar
    python -X utf8 araclar/home_aktar.py --id RMCP01     # tek oyun
    python -X utf8 araclar/home_aktar.py --dogrula       # yazılanları SHA-256 ile denetle

Oyun imajları E:/wbfs altından yalnız okunur. Kayıt: araclar/home_aktar.json.
Not: kendi üreticisi XML'i baştan yazan bir oyunda üretici çalıştırılırsa bu araç yeniden
çalıştırılmalıdır.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strap_ortak as S  # noqa: E402

KOK = Path(__file__).resolve().parents[1]
WIT = KOK / "araclar/wit/wit.exe"
KAYIT = KOK / "araclar/home_aktar.json"
IMAJLAR = Path("E:/wbfs")
HOME = re.compile(r"(?i)(homebtn_eng\.|homebtn_nwm_eng\.|homebutton2_en\.|home_eng\.|"
                  r"eueng.*/homebutton\.arc$|(^|/)hbm/en/hbm\.arc$)")


def imaj(id6: str) -> Path | None:
    return next(IMAJLAR.glob(f"*/{id6}.wbfs"), None)


def disk_yollari(id6: str) -> list[str]:
    r = subprocess.run([str(WIT), "files", str(imaj(id6)), "--psel", "data", "--pmode", "none"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    yollar = (l.strip().split("files/", 1)[-1] for l in r.stdout.splitlines())
    return [y for y in yollar if HOME.search(y) and not y.endswith("/")]


def cikar(id6: str, yollar: list[str], hedef: Path) -> dict[str, Path]:
    kural = []
    for y in yollar:
        kural += ["--files", f"+*{y.rsplit('/', 1)[-1]}"]
    subprocess.run([str(WIT), "extract", str(imaj(id6)), "--psel", "data", "--pmode", "none",
                    *kural, "--overwrite", "--dest", str(hedef)], capture_output=True, check=True)
    bulunan = [p for p in hedef.rglob("*") if p.is_file()]
    return {y: next(p for p in bulunan if p.as_posix().lower().endswith("/files/" + y.lower()))
            for y in yollar}


def dokular(duz: bytes):
    for yol, _, o, z in S.yapraklar(duz):
        try:
            w, h, fmt = S._gorsel_bilgisi(duz, o)
        except Exception:
            continue
        yield (w, h, fmt), o, z


def xml_yolu(id6: str) -> Path:
    return S.oyun_klasoru(id6) / "yama/riivolution" / f"{id6}.xml"


def eslemeler(id6: str) -> dict[str, str]:
    # Bazı oyunlarda ikinci bir XML (`*_sistem.xml`) aynı diskteki dosyaları yamalar; o dosyalara dokunulmaz.
    return {n.get("disc", "").lstrip("/").lower(): n.get("external")
            for x in sorted(xml_yolu(id6).parent.glob("*.xml"))
            for n in ET.parse(x).getroot().iter("file") if n.get("external") and n.get("offset") is None}


def yamali_oyunlar() -> list[str]:
    return sorted(x.stem for x in KOK.glob("*/yama/riivolution/*.xml") if imaj(x.stem))


def sozluk(kayit: dict, tmp: Path) -> dict:
    """(boyut bilgisi, özgün doku özeti) -> Türkçe doku; bu araçla yazılan dosyalar kaynak sayılmaz."""
    cift: dict = {}
    for id6 in yamali_oyunlar():
        esleme = eslemeler(id6)
        adaylar = [y for y in esleme if HOME.search(y) and y not in {d.lower() for d in kayit.get(id6, {})}]
        if not adaylar:
            continue
        yollar = [y for y in disk_yollari(id6) if y.lower() in adaylar]
        if not yollar:
            continue
        for y, ozgun in cikar(id6, yollar, tmp / id6).items():
            cikti = xml_yolu(id6).parent / esleme[y.lower()].lstrip("/")
            if not cikti.is_file():
                continue
            try:
                a, b = S.coz(ozgun.read_bytes())[0], S.coz(cikti.read_bytes())[0]
                yeni = {(i, o): (b[o:o + z]) for i, o, z in dokular(b)}
                for bilgi, o, z in dokular(a):
                    t = yeni.get((bilgi, o))
                    if t is not None and t != a[o:o + z]:
                        cift.setdefault((bilgi, S.sha(a[o:o + z])), t)
            except Exception as e:
                print(f"  kaynak atlandı {id6} {y}: {type(e).__name__}: {e}")
    return cift


def xml_ekle(id6: str, discler: list[str]) -> None:
    xml = xml_yolu(id6)
    metin = xml.read_bytes()
    nl = b"\r\n" if b"\r\n" in metin else b"\n"
    var = eslemeler(id6)
    satirlar = [f'    <file disc="/{d}" external="{id6}/files/{d}" />'.encode() + nl
                for d in discler if d.lower() not in var]
    if not satirlar:
        return
    if metin.count(b"</patch>") != 1:
        raise ValueError("XML'de tek </patch> bekleniyor")
    i = metin.rindex(b"\n", 0, metin.index(b"</patch>")) + 1
    xml.write_bytes(metin[:i] + b"".join(satirlar) + metin[i:])


def uygula(id6: str, cift: dict, kayit: dict, tmp: Path) -> str:
    var = eslemeler(id6)
    eski = kayit.get(id6, {})
    yollar = [y for y in disk_yollari(id6) if y.lower() not in var or y in eski]
    if not yollar:
        return "iş yok"
    sonuc, yazilan = [], []
    for y, ozgun in cikar(id6, yollar, tmp / id6).items():
        veri = ozgun.read_bytes()
        duz, paketle = S.coz(veri)
        yeni = bytearray(duz)
        n = toplam = 0
        for bilgi, o, z in dokular(duz):
            toplam += 1
            t = cift.get((bilgi, S.sha(duz[o:o + z])))
            if t is not None:
                yeni[o:o + z] = t
                n += 1
        sonuc.append(f"{y}: {n}/{toplam}")
        if not n:
            continue
        cikti = paketle(bytes(yeni))
        if S.coz(cikti)[0] != bytes(yeni):
            raise ValueError(f"{y}: yeniden paketleme tutmadı")
        hedef = xml_yolu(id6).parent / id6 / "files" / y
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(cikti)
        kayit.setdefault(id6, {})[y] = {"kaynak": S.sha(veri), "cikti": S.sha(cikti), "doku": n}
        yazilan.append(y)
    xml_ekle(id6, yazilan)
    return "; ".join(sonuc)


def dogrula(kayit: dict) -> int:
    hata = 0
    for id6, dosyalar in kayit.items():
        var = eslemeler(id6)
        for disc, h in dosyalar.items():
            dis = var.get(disc.lower())
            p = xml_yolu(id6).parent / dis.lstrip("/") if dis else None
            if not p or not p.is_file() or S.sha(p.read_bytes()) != h["cikti"]:
                print("HATA", id6, disc)
                hata += 1
    print(f"{sum(map(len, kayit.values()))} dosya denetlendi, {hata} hata")
    return 1 if hata else 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", action="append")
    ap.add_argument("--dogrula", action="store_true")
    args = ap.parse_args()
    kayit = json.loads(KAYIT.read_text(encoding="utf-8")) if KAYIT.exists() else {}
    if args.dogrula:
        raise SystemExit(dogrula(kayit))
    with tempfile.TemporaryDirectory(prefix="home_aktar_") as t:
        cift = sozluk(kayit, Path(t) / "kaynak")
        print(f"{len(cift)} Türkçe doku çifti", flush=True)
        for id6 in args.id or yamali_oyunlar():
            try:
                print(id6, uygula(id6, cift, kayit, Path(t) / "hedef"), flush=True)
            except Exception as e:
                print(id6, "HATA", type(e).__name__, str(e)[:200], flush=True)
            KAYIT.write_text(json.dumps(kayit, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
