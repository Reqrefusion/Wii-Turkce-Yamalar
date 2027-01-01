#!/usr/bin/env python3
"""Just Dance ailesinin ortak İngilizce bilek kayışı ekranları.

SJDX41'de Türkçeye çevrilen dört TPL'nin özgün halleri aşağıdaki oyunlarda birebir
aynıdır (SHA-256). Bu araç çevrili TPL'leri o oyunların yamasına kopyalar ve XML'e
ekler. Oyun üreticileri çıktılarını yazdıktan sonra `ekle(ID6)` çağırır.

    python -X utf8 araclar/jd_strap.py            # hepsini uygula
    python -X utf8 araclar/jd_strap.py --dogrula  # salt okunur denetim
    python -X utf8 araclar/jd_strap.py --kaynak DIZIN  # çıkarılmış özgün TPL'leri denetle
"""
from __future__ import annotations

import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from riivolution_xml import disk_envanteri

REPO = Path(__file__).resolve().parent.parent
BAGISCI = "SJDX41"
OYUNLAR = ("SJOP41", "SE3P41", "S5EP41", "S2UP41", "SJTP41", "SMOY41")
DESEN = re.compile(r"/logos/strap/no[ae]/strap_en_(MP_)?(169|43)_\d\.tpl")
# (çok oyunculu, en-boy) -> (özgün SHA-256 başı, özgün boyut)
KAYNAK = {
    ("", "169"): ("c03c9623f397", 821824),
    ("", "43"): ("1f289ff431da", 614464),
    ("MP_", "169"): ("4d80360cad63", 821824),
    ("MP_", "43"): ("0c6ecf11e35b", 614464),
}


def oyun_klasoru(id6: str) -> Path:
    return next(p for p in REPO.iterdir() if p.is_dir() and p.name.endswith(f"[{id6}]"))


def bagisci_dosyasi(cokluk: str, boy: str) -> bytes:
    p = (oyun_klasoru(BAGISCI) / "yama/riivolution" / BAGISCI
         / f"files/logos/strap/noe/strap_en_{cokluk}{boy}_0.tpl")
    veri = p.read_bytes()
    ozet, boyut = KAYNAK[cokluk, boy]
    if len(veri) != boyut or hashlib.sha256(veri).hexdigest().startswith(ozet):
        raise ValueError(f"Bağışçı TPL çevrilmemiş veya beklenmedik boyutta: {p.name}")
    return veri


def hedefler(id6: str) -> list[tuple[str, str, str]]:
    """(disk yolu, çokluk, en-boy) listesi."""
    sonuc = []
    for disc in sorted(disk_envanteri(id6, REPO).values()):
        m = DESEN.fullmatch(disc)
        if m:
            sonuc.append((disc, m[1] or "", m[2]))
    if not sonuc:
        raise ValueError(f"{id6}: strap hedefi yok")
    return sonuc


def strap_mi(yol: str) -> bool:
    """Disk yolu, dış yol ya da dosya yolu bu aracın yönettiği bir TPL mi?"""
    return DESEN.search("/" + str(yol).replace("\\", "/")) is not None


def ekle(id6: str) -> int:
    riivo = oyun_klasoru(id6) / "yama/riivolution"
    xml = riivo / f"{id6}.xml"
    metin = xml.read_bytes()
    nl = b"\r\n" if b"\r\n" in metin else b"\n"
    satirlar = []
    for disc, cokluk, boy in hedefler(id6):
        hedef = riivo / id6 / "files" / disc.lstrip("/")
        veri = bagisci_dosyasi(cokluk, boy)
        if not hedef.is_file() or hedef.read_bytes() != veri:
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(veri)
        if f'disc="{disc}"'.encode() not in metin:
            satirlar.append(f'    <file disc="{disc}" external="{id6}/files{disc}" />'.encode() + nl)
    if satirlar:
        if metin.count(b"</patch>") != 1:
            raise ValueError(f"{id6}: XML'de tek </patch> bekleniyor")
        i = metin.rindex(b"\n", 0, metin.index(b"</patch>")) + 1
        xml.write_bytes(metin[:i] + b"".join(satirlar) + metin[i:])
    return len(hedefler(id6))


def dogrula(id6: str) -> int:
    riivo = oyun_klasoru(id6) / "yama/riivolution"
    eslemeler = {n.get("disc"): n.get("external")
                 for n in ET.parse(riivo / f"{id6}.xml").getroot().iter("file")}
    beklenen = hedefler(id6)
    for disc, cokluk, boy in beklenen:
        dis = f"{id6}/files{disc}"
        if eslemeler.get(disc) != dis:
            raise ValueError(f"{id6}: XML eşlemesi yok: {disc}")
        if (riivo / dis).read_bytes() != bagisci_dosyasi(cokluk, boy):
            raise ValueError(f"{id6}: TPL bağışçıyla aynı değil: {disc}")
    fazla = [d for d in eslemeler if strap_mi(d) and d not in {b[0] for b in beklenen}]
    if fazla:
        raise ValueError(f"{id6}: beklenmeyen strap eşlemesi: {fazla}")
    return len(beklenen)


def kaynak_dogrula(dizin: Path) -> None:
    for id6 in OYUNLAR:
        for disc, cokluk, boy in hedefler(id6):
            veri = (dizin / id6 / "files" / disc.lstrip("/")).read_bytes()
            ozet, boyut = KAYNAK[cokluk, boy]
            if len(veri) != boyut or not hashlib.sha256(veri).hexdigest().startswith(ozet):
                raise ValueError(f"{id6}: özgün TPL farklı: {disc}")
        print(id6, "özgün TPL'ler eşleşiyor")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dogrula", action="store_true")
    ap.add_argument("--kaynak", type=Path)
    args = ap.parse_args()
    if args.kaynak:
        kaynak_dogrula(args.kaynak)
        return
    for id6 in OYUNLAR:
        adet = dogrula(id6) if args.dogrula else ekle(id6)
        print(id6, adet, "strap TPL", "doğrulandı" if args.dogrula else "eklendi")


if __name__ == "__main__":
    main()
