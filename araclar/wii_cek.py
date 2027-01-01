#!/usr/bin/env python3
"""WBFS imajından YALNIZCA gerekli dosyaları seçerek çıkarır (disk dostu).

Tüm oyunu (GB'larca) çıkarmak yerine `wit extract --files` filtreleriyle yalnızca
istenen yolları geçici bir ASCII dizine çıkarır. Varsayılan hedef:
    %TEMP%\\opencode\\wii\\<ID6>\\kaynak

Örnekler:
    # Yalnız mesaj dosyaları (birkaç yüz KB)
    python araclar/wii_cek.py --id SC8P01 --kural "+/files/common/mess/*"

    # Mesaj + font
    python araclar/wii_cek.py --id SC8P01 --kural "+/files/common/mess/*" --kural "+/files/common/font/*"

    # Ne kadar yer kapladığını gör / geçici kaynağı sil
    python araclar/wii_cek.py --id SC8P01 --boyut
    python araclar/wii_cek.py --id SC8P01 --temizle
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
WIT = REPO / "araclar" / "wit" / "wit.exe"
ENVANTER = REPO / "raporlar" / "wbfs-envanter.json"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii"


def oyun_bul(id6: str) -> dict:
    for o in json.loads(ENVANTER.read_text(encoding="utf-8")):
        if o["id6"] == id6:
            return o
    raise SystemExit(f"HATA: {id6} envanterde yok")


def boyut(yol: Path) -> tuple[int, int]:
    adet = toplam = 0
    for r, _d, f in os.walk(yol):
        for x in f:
            if x == ".wii-cek-id":
                continue
            adet += 1
            toplam += os.path.getsize(os.path.join(r, x))
    return adet, toplam


def main() -> int:
    ap = argparse.ArgumentParser(description="WBFS'den seçici dosya çıkarma (yalnız gerekli dosyalar)")
    ap.add_argument("--id", required=True, help="ID6 (ör. SC8P01)")
    ap.add_argument("--kural", action="append", default=[], help="wit --files kuralı; birden çok verilebilir")
    ap.add_argument("--hedef", help="Çıkarma hedefi (varsayılan geçici dizin)")
    ap.add_argument("--boyut", action="store_true", help="Yalnızca mevcut geçici kaynağın boyutunu göster")
    ap.add_argument("--temizle", action="store_true", help="Bu oyunun geçici kaynağını sil")
    ap.add_argument("--yeniden", action="store_true", help="Hedefteki dosyaların üzerine yaz")
    args = ap.parse_args()

    oyun = oyun_bul(args.id)
    hedef = Path(args.hedef) if args.hedef else GECICI / args.id / "kaynak"

    marker = hedef / ".wii-cek-id"
    default = GECICI / args.id / "kaynak"
    if args.temizle:
        if args.hedef is not None or hedef.resolve() != default.absolute():
            ap.error("Temizleme yalnız gerçek varsayılan geçici klasörde kullanılabilir.")
        if not hedef.exists():
            return 0
        if not marker.is_file() or marker.is_symlink() or marker.read_text("utf8") != args.id:
            ap.error("Bu klasörün wii_cek tarafından oluşturulduğu doğrulanamadı.")
        shutil.rmtree(hedef)
        print(f"Silindi: {hedef}")
        return 0

    if args.boyut:
        if not hedef.exists():
            print(f"Geçici kaynak yok: {hedef}")
            return 0
        adet, toplam = boyut(hedef)
        print(f"{hedef}: {adet} dosya, {toplam / 1024:.1f} KB")
        return 0

    if not args.kural:
        print("HATA: en az bir --kural gerekli (ör. --kural \"+/files/common/mess/*\")", file=sys.stderr)
        return 1
    kaynak = next((p for p in oyun["wbfs_dosyalari"] if p.lower().endswith(".wbfs")), oyun["wbfs_dosyalari"][0])
    source_dir = Path(kaynak).resolve().parent
    archive = source_dir.parent if source_dir.parent.name.lower() == "wbfs" else source_dir
    if source_dir.is_relative_to(hedef.resolve()) or hedef.resolve().is_relative_to(archive):
        ap.error("Oyun arşivi kaynak çıkarma hedefi olamaz.")
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=hedef.parent, prefix=".wit-") as td:
        stage = Path(td) / "data"
        komut = [str(WIT), "extract", kaynak, "--dest", str(stage)]
        for k in args.kural:
            komut += ["--files", k]
        sonuc = subprocess.run(komut, capture_output=True)
        files = [f for f in stage.rglob("*") if f.is_file()]
        if sonuc.returncode != 0 or not files:
            print(sonuc.stderr.decode("utf-8", "replace")[-800:] or "WIT çıktı üretmedi.", file=sys.stderr)
            return 1
        if not hedef.exists():
            if args.hedef is None:
                (stage / marker.name).write_text(args.id, encoding="utf8")
            stage.rename(hedef)
        else:
            pairs = [(f, hedef / f.relative_to(stage)) for f in files]
            for src, dst in pairs:
                if (dst == marker or dst.resolve() != dst.absolute()
                        or (dst.exists() and (not args.yeniden or not dst.is_file()))):
                    ap.error(f"Hedef korunuyor: {dst}")
            for src, dst in pairs:
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.replace(src, dst)
    adet, toplam = boyut(hedef)
    print(f"{oyun['baslik']} ({args.id}): {adet} dosya, {toplam / 1024:.1f} KB -> {hedef}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
