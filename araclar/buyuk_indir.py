#!/usr/bin/env python3
"""Git geçmişinde tutulmayan büyük yama dosyalarını oyun bazlı GitHub Releases'ten indirir.

Her büyük dosyanın bulunduğu oyunun tam yama paketi kendi GitHub Release sürümünde
(<ID6> etiketi, <ID6>.zip varlığı) yayımlanır. Bu komut ilgili ZIP'i geçici olarak
indirir, büyük dosyayı çıkarır ve boyut + SHA-256 ile doğrulayıp yerine koyar.
Doğru olan dosyalar yeniden indirilmez.

    python araclar/buyuk_indir.py                 # eksikleri indir, hepsini doğrula
    python araclar/buyuk_indir.py --id S2EP41     # yalnız bir oyun
    python araclar/buyuk_indir.py --dogrula       # indirme yapmadan doğrula
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "buyuk-dosyalar" / "manifest.json"
CHUNK = 8 * 1024 * 1024


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for parca in iter(lambda: fh.read(CHUNK), b""):
            h.update(parca)
    return h.hexdigest()


def dogru(path: Path, kayit: dict) -> bool:
    return (path.is_file() and path.stat().st_size == kayit["boyut"]
            and sha256(path) == kayit["sha256"])


def zip_indir(url: str, zip_yolu: Path) -> None:
    istek = urllib.request.Request(url, headers={"User-Agent": "Wii-Turkce-Yamalar-buyuk-indir/2"})
    with urllib.request.urlopen(istek, timeout=120) as yanit, zip_yolu.open("wb") as fh:
        while True:
            parca = yanit.read(CHUNK)
            if not parca:
                break
            fh.write(parca)


def cikar(zip_yolu: Path, uye: str, path: Path, kayit: dict) -> None:
    gecici = path.with_name(path.name + ".indiriliyor")
    try:
        with zipfile.ZipFile(zip_yolu) as z:
            try:
                bilgi = z.getinfo(uye)
            except KeyError:
                raise ValueError(f"ZIP içinde {uye} yok") from None
            if bilgi.file_size != kayit["boyut"]:
                raise ValueError("ZIP üyesi boyutu manifest ile uyuşmuyor")
            h = hashlib.sha256()
            yazilan = 0
            with z.open(bilgi) as kaynak, gecici.open("wb") as hedef:
                while True:
                    parca = kaynak.read(CHUNK)
                    if not parca:
                        break
                    h.update(parca)
                    hedef.write(parca)
                    yazilan += len(parca)
        if yazilan != kayit["boyut"] or h.hexdigest() != kayit["sha256"]:
            raise ValueError("çıkarılan dosya manifestteki boyut/SHA-256 ile uyuşmuyor")
        os.replace(gecici, path)
    finally:
        if gecici.exists():
            gecici.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", action="append", default=[], help="yalnız bu oyun(lar) (ör. S2EP41)")
    ap.add_argument("--dogrula", action="store_true", help="indirme yapmadan mevcut dosyaları doğrula")
    args = ap.parse_args()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    dosyalar = manifest["dosyalar"]
    if args.id:
        istenen = {i.upper() for i in args.id}
        dosyalar = [d for d in dosyalar if d["id6"] in istenen]
        if not dosyalar:
            ap.error("manifestte bu kimlik yok: " + ", ".join(sorted(istenen)))
    hata = 0
    for kayit in dosyalar:
        path = ROOT / kayit["yol"]
        ad = kayit["varlik"]
        if path.is_file() and dogru(path, kayit):
            print(f"TAMAM  {kayit['id6']} / {path.name} ({kayit['boyut']} bayt)")
            continue
        if args.dogrula:
            print(f"HATA   {kayit['id6']} / {path.name}: dosya yok veya doğrulanamadı", file=sys.stderr)
            hata += 1
            continue
        print(f"INDIR  {ad} -> {kayit['id6']}/{kayit['zip_uyesi'].rsplit('/', 1)[-1]} ({kayit['boyut'] / 1048576:.1f} MiB)", flush=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with tempfile.TemporaryDirectory(prefix="buyuk_indir_") as td:
                zip_yolu = Path(td) / ad
                zip_indir(kayit["url"], zip_yolu)
                cikar(zip_yolu, kayit["zip_uyesi"], path, kayit)
        except Exception as exc:
            print(f"HATA   {ad}: {exc}", file=sys.stderr)
            hata += 1
            continue
        print(f"TAMAM  {kayit['id6']} / {path.name}", flush=True)
    if hata:
        print(f"{hata} dosya eksik veya doğrulanamadı.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
