#!/usr/bin/env python3
"""Don King Boxing (R2KP54): yorumcu (MasterPundit.xml), video altyazıları (.srt) ve gpdata.pak.

Çeviri: "DON KING BOXING [R2KP54]/ceviri/ek.csv" (EN,TR) + boxing.csv.
gpdata.pak, MasterCommentary.xml'in bir kopyasını taşır; yamadaki Türkçe XML pakete de yazılır.

    python -X utf8 araclar/r2kp54_ek.py             # üret, XML'e ekle
    python -X utf8 araclar/r2kp54_ek.py --dogrula

araclar/yama_uret.py XML'i baştan yazarsa bu araç yeniden çalıştırılmalıdır.
"""
from __future__ import annotations

import csv
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr as B  # noqa: E402

OYUN = next(REPO.glob("*[[]R2KP54]"))
RIIVO = OYUN / "yama/riivolution"
HEDEF = RIIVO / "R2KP54/files"
XML = RIIVO / "R2KP54.xml"
WIT = REPO / "araclar/wit/wit.exe"
# Yazı tipinde ğ/ı/ş yok; yama_uret.py bu kod noktalarına Türkçe glifleri çizer.
ESLEME = str.maketrans(dict(zip("ğĞıİşŞ", "¦¨¡¢£¥")))
ALTYAZI = ("videos/TrainingBig/srt/*.srt", "videos/LiveVideo/*/*.srt", "videos/LiveVideo/subtitles/En/*.srt")
PUNDIT = "GP_Data/sections/global/data/MasterPundit.xml"
YORUM = "GP_Data/sections/global/data/MasterCommentary.xml"
PAK = "Package/gpdata.pak"


def sozluk() -> dict[str, str]:
    d = {}
    for ad in ("boxing.csv", "ek.csv"):
        with (OYUN / "ceviri" / ad).open(encoding="utf-8-sig", newline="") as f:
            d.update({r["EN"]: r["TR"] for r in csv.DictReader(f) if r["TR"]})
    return d


def kodlama(b: bytes) -> str:
    return "utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "cp1252"


def metin_cevir(b: bytes, rel: str, tr: dict, glifler: set) -> bytes:
    enc = kodlama(b)
    s = b.decode(enc)
    if enc == "utf-16":
        enc = "utf-16-le" if b[:2] == b"\xff\xfe" else "utf-16-be"
        bom = b[:2]
    else:
        bom = b""

    def cevir(m: str) -> str:
        t = tr[m].translate(ESLEME).replace("\u2019", "'")
        eksik = {c for c in t if ord(c) not in glifler and c not in "\r\n"}
        assert not eksik, f"{rel}: yazı tipinde olmayan karakter {eksik}: {t}"
        return t

    if rel.endswith(".xml"):
        s = re.sub(r"(<TEXT>)(.*?)(</TEXT>)", lambda m: m[1] + cevir(m[2]) + m[3], s, flags=re.S)
    else:
        satirlar = s.split("\n")
        for i, satir in enumerate(satirlar):
            ic = satir.strip()
            if ic and not ic.isdigit() and "-->" not in ic:
                satirlar[i] = satir.replace(ic, cevir(ic))
        s = "\n".join(satirlar)
    return bom + s.encode(enc)


def pak_yaz(pak: bytes, xml: bytes) -> bytes:
    sayi = struct.unpack_from(">I", pak, 4)[0]
    for i in range(sayi):
        a = 0x20 + 256 * i
        if pak[a:a + 248].split(b"\0")[0].decode("latin1").lower() != YORUM.lower():
            continue
        boy, ofs = struct.unpack_from(">II", pak, a + 248)
        yeni_boy = (len(xml) + 31) & ~31
        dolgu = xml + pak[ofs + boy - 1:ofs + boy] * (yeni_boy - len(xml))
        cikti = bytearray(pak)
        if yeni_boy <= boy:
            cikti[ofs:ofs + boy] = dolgu + b"\0" * (boy - yeni_boy)
        else:
            cikti += b"\0" * (-len(cikti) % 32)
            ofs = len(cikti)
            cikti += dolgu
        struct.pack_into(">II", cikti, a + 248, yeni_boy, ofs)
        return bytes(cikti)
    raise SystemExit("gpdata.pak içinde MasterCommentary.xml yok")


def main() -> int:
    denetle = "--dogrula" in sys.argv
    imaj = next(Path("E:/wbfs").glob("*/R2KP54.wbfs"))
    tr = sozluk()
    yazi = B.Font((HEDEF / "WiiBitmapFontType1.brfnt").read_bytes())
    glifler = set(yazi.cmap)
    with tempfile.TemporaryDirectory() as g:
        arg = [str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none", "--dest", g + "/x"]
        for d in ("+*.srt", "+/files/" + PAK, "+*MasterPundit.xml"):
            arg += ["--files", d]
        subprocess.run(arg, check=True, capture_output=True)
        kok = next(p for p in Path(g).rglob("files") if p.is_dir())
        kaynaklar = [PUNDIT] + sorted({p.relative_to(kok).as_posix() for d in ALTYAZI for p in kok.glob(d)})
        cikti = {rel: metin_cevir((kok / rel).read_bytes(), rel, tr, glifler) for rel in kaynaklar}
        cikti[PAK] = pak_yaz((kok / PAK).read_bytes(), (HEDEF / YORUM).read_bytes())
    xml = XML.read_bytes()
    nl = b"\r\n" if b"\r\n" in xml else b"\n"
    satirlar = []
    for rel, veri in cikti.items():
        yol = HEDEF / rel
        if denetle:
            assert yol.read_bytes() == veri, f"{rel}: güncel değil"
            assert f'disc="/{rel}"'.encode() in xml, f"{rel}: XML'de yok"
            continue
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(veri)
        if f'disc="/{rel}"'.encode() not in xml:
            satirlar.append(f'    <file disc="/{rel}" external="R2KP54/files/{rel}" />'.encode() + nl)
    if satirlar:
        assert xml.count(b"</patch>") == 1
        i = xml.rindex(b"\n", 0, xml.index(b"</patch>")) + 1
        XML.write_bytes(xml[:i] + b"".join(satirlar) + xml[i:])
    print(len(cikti), "dosya", "doğrulandı" if denetle else "yazıldı")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
