#!/usr/bin/env python3
"""H.A.W.X. 2 (RTAE41): video altyazıları (data/movies/**/*.srt, dil eki olmayanlar = İngilizce).

Oyun içi konuşma balonları data/bubbles/bubbles.dbk arşivindeki *___english.srt
dosyalarıdır (128 baytlık kayıt: u32 boy + ad; veri 32 bayta hizalı, ardışık).

Zaman damgaları ve blok başına satır sayısı korunur. Türkçe harfler yama_uret.py'deki
Tango yazı tipi kodlarıyla (cp1252'nin boş baytları) yazılır.
Çeviri: "H.A.W.X. 2 [RTAE41]/ceviri/altyazi.csv" (EN;TR, blok metni).

    python -X utf8 araclar/rtae41_altyazi.py [--dogrula]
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
OYUN = next(REPO.glob("*[[]RTAE41]"))
RIIVO = OYUN / "yama/riivolution"
XML = RIIVO / "RTAE41.xml"
CIKTI = RIIVO / "RTAE41/files"
CSV = OYUN / "ceviri/altyazi.csv"
WIT = REPO / "araclar/wit/wit.exe"
TR_KOD = str.maketrans("ğĞıİşŞ", "\x81\x8d\x8f\x90\x9d\x9e")
DIL_EKI = re.compile(r"_(f|g|i|s)\.srt$")


def bayt(s: str) -> bytes:
    cikti = bytearray()
    for c in s.replace("\u2026", "...").replace("\u00c2", "A").translate(TR_KOD):
        cikti += bytes([ord(c)]) if ord(c) in (0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x9E) else c.encode("cp1252")
    return bytes(cikti)


def bol(t: str, n: int) -> list[str]:
    """Sözcükleri en uzun satır en kısa olacak biçimde en çok n satıra dağıtır."""
    soz = t.split()
    if n == 1 or len(soz) <= 1:
        return [t]

    def dene(w):
        sat = [soz[0]]
        for s in soz[1:]:
            if len(sat[-1]) + 1 + len(s) <= w:
                sat[-1] += " " + s
            else:
                sat.append(s)
        return sat

    alt, ust = max(map(len, soz)), len(t)
    while alt < ust:
        orta = (alt + ust) // 2
        if len(dene(orta)) <= n:
            ust = orta
        else:
            alt = orta + 1
    return dene(alt)


def coz(b: bytes) -> str:
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252")


def balonlar(b: bytes, tr: dict[str, str]) -> bytes:
    """bubbles.dbk içindeki İngilizce altyazıları değiştirip arşivi yeniden dizer."""
    bas, n = struct.unpack_from("<II", b, 8)
    tablo = bytearray(b[:bas])
    veri = bytearray()
    eski = 0
    for k in range(n):
        e = 20 + 128 * k
        boy = struct.unpack_from("<I", b, e)[0]
        ad = b[e + 4:e + 128].split(b"\0")[0]
        d = b[bas + eski:bas + eski + boy]
        eski += (boy + 31) // 32 * 32
        if ad.endswith(b"___english.srt"):
            d = uret(coz(d), tr)
        struct.pack_into("<I", tablo, e, len(d))
        veri += d + b"\0" * (-len(d) % 32)
    assert bas + eski == len(b), "dbk düzeni beklenenden farklı"
    return bytes(tablo + veri)


def kaynaklar(g: str) -> tuple[dict[str, str], tuple[str, bytes]]:
    imaj = next(Path("E:/wbfs").glob("*/RTAE41.wbfs"))
    subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                    "--files", "+*.srt", "--files", "+*bubbles.dbk", "--dest", g + "/x"], check=True, capture_output=True)
    sonuc = {}
    for p in Path(g).rglob("*.srt"):
        if DIL_EKI.search(p.name):
            continue
        sonuc[p.as_posix().split("/files/", 1)[1]] = coz(p.read_bytes())
    dbk = next(Path(g).rglob("bubbles.dbk"))
    return dict(sorted(sonuc.items())), (dbk.as_posix().split("/files/", 1)[1], dbk.read_bytes())


def bloklar(s: str):
    """(üst satırlar, metin satırları)"""
    for blok in re.split(r"\r?\n\s*\r?\n", s.strip()):
        l = blok.splitlines()
        i = next((n for n, x in enumerate(l) if "-->" in x), len(l) - 1)
        yield l[:i + 1], [x.strip() for x in l[i + 1:] if x.strip()]


def uret(s: str, tr: dict[str, str]) -> bytes:
    cikti = []
    for ust, metin in bloklar(s):
        cikti.append("\r\n".join(ust + (bol(tr[" ".join(metin)], len(metin)) if metin else [])))
    return bayt("\r\n\r\n".join(cikti) + "\r\n\r\n")


def main() -> int:
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        tr = {r["EN"]: r["TR"] for r in csv.DictReader(fh, delimiter=";")}
    with (OYUN / "ceviri/telsiz.csv").open(encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            tr.setdefault(r["EN"].strip(), r["TR"].strip())
    with tempfile.TemporaryDirectory() as g:
        src, (dbk_ad, dbk) = kaynaklar(g)
    xml = XML.read_bytes()
    satirlar = []
    ciktilar = {ad: uret(s, tr) for ad, s in src.items()}
    ciktilar[dbk_ad] = balonlar(dbk, tr)
    for ad, veri in ciktilar.items():
        hedef = CIKTI / ad
        if "--dogrula" in sys.argv:
            assert hedef.read_bytes() == veri, f"güncel değil: {ad}"
            assert f'disc="/{ad}"'.encode() in xml, f"XML'de yok: {ad}"
            continue
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)
        if f'disc="/{ad}"'.encode() not in xml:
            satirlar.append(f'    <file disc="/{ad}" external="RTAE41/files/{ad}" />')
    if satirlar:
        nl = b"\r\n" if b"\r\n" in xml else b"\n"
        assert xml.count(b"</patch>") == 1
        i = xml.rindex(b"\n", 0, xml.index(b"</patch>")) + 1
        XML.write_bytes(xml[:i] + nl.join(x.encode() for x in satirlar) + nl + xml[i:])
    print(len(src), "altyazı dosyası + bubbles.dbk,", "doğrulandı" if "--dogrula" in sys.argv else f"yazıldı (XML'e +{len(satirlar)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
