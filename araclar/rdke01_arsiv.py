#!/usr/bin/env python3
"""Donkey Kong: Barrel Blast (RDKE01) metin arşivlerini (data/text/*Arc.dat) Türkçeleştirir.

Arşivler, data/text altındaki .bin dosyalarının kopyasını taşır (LZ10 + "FJG" kapsayıcısı).
Her üye, diskteki özgün .bin ile eşleştirilir ve yamadaki Türkçe .bin ile değiştirilir.

    python -X utf8 araclar/rdke01_arsiv.py          # üret, XML'e ekle
    python -X utf8 araclar/rdke01_arsiv.py --dogrula

yama_uret.py XML'i baştan yazarsa bu araç yeniden çalıştırılmalıdır.
"""
from __future__ import annotations

import struct
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OYUN = next(REPO.glob("*[[]RDKE01]"))
RIIVO = OYUN / "yama/riivolution"
XML = RIIVO / "RDKE01.xml"
WIT = REPO / "araclar/wit/wit.exe"


def lz10_ac(d: bytes) -> bytes:
    n, o, i = int.from_bytes(d[1:4], "little"), bytearray(), 4
    while len(o) < n:
        bayrak = d[i]
        i += 1
        for b in range(8):
            if len(o) >= n:
                break
            if bayrak & 0x80 >> b:
                v = d[i] << 8 | d[i + 1]
                i += 2
                for _ in range((v >> 12) + 3):
                    o.append(o[-(v & 0xFFF) - 1])
            else:
                o.append(d[i])
                i += 1
    return bytes(o)


def lz10_sikistir(d: bytes) -> bytes:
    cikti, i = bytearray(b"\x10" + len(d).to_bytes(3, "little")), 0
    while i < len(d):
        yer, bayrak, blok = len(cikti), 0, bytearray()
        for b in range(8):
            if i >= len(d):
                break
            boy, geri = 0, 0
            # en az 2 bayt geri: VRAM'e açan çözücülerde de güvenli
            for j in range(i - 2, max(-1, i - 4097), -1):
                k = 0
                while k < 18 and i + k < len(d) and d[j + k] == d[i + k]:
                    k += 1
                if k > boy:
                    boy, geri = k, i - j - 1
                    if k == 18:
                        break
            if boy >= 3:
                bayrak |= 0x80 >> b
                blok += ((boy - 3) << 12 | geri).to_bytes(2, "big")
                i += boy
            else:
                blok.append(d[i])
                i += 1
        cikti.insert(yer, bayrak)
        cikti += blok
    return bytes(cikti) + b"\0" * (-len(cikti) % 4)


def uyeler(a: bytes) -> list[bytes]:
    assert a[:4] == b"FJG\0", "beklenmeyen kapsayıcı"
    n = a[7]
    ofs = struct.unpack_from(f">{n}I", a, 8)
    boy = struct.unpack_from(f">{n}I", a, 12 + 4 * n)
    return [a[o:o + z] for o, z in zip(ofs, boy)]


def kur(a: bytes, yeni: list[bytes]) -> bytes:
    n = a[7]
    ilk = struct.unpack_from(">I", a, 8)[0]
    bas, govde, ofs = bytearray(a[:ilk]), bytearray(), []
    for u in yeni:
        ofs.append(ilk + len(govde))
        govde += u + b"\0" * (-len(u) % 32)
    struct.pack_into(f">{n}I", bas, 8, *ofs)
    struct.pack_into(f">{n}I", bas, 12 + 4 * n, *map(len, yeni))
    return bytes(bas + govde)


def main() -> int:
    denetle = "--dogrula" in sys.argv
    imaj = next(Path("E:/wbfs").glob("*/RDKE01.wbfs"))
    with tempfile.TemporaryDirectory() as g:
        subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                        "--files", "+/files/data/text/*", "--dest", g + "/x"], check=True, capture_output=True)
        kaynak = {p.name: p for p in Path(g).rglob("*") if p.is_file()}
        ozgun = {p.read_bytes(): ad for ad, p in kaynak.items() if ad.endswith(".bin")}
        xml = XML.read_bytes()
        nl = b"\r\n" if b"\r\n" in xml else b"\n"
        satirlar, sayi = [], 0
        for ad, p in sorted(kaynak.items()):
            if not ad.endswith("Arc.dat"):
                continue
            a = lz10_ac(p.read_bytes())
            eski = uyeler(a)
            kuyruk = a[len(kur(a, eski)):]
            assert kur(a, eski) + kuyruk == a and not kuyruk.strip(b"\0"), f"{ad}: kapsayıcı birebir kurulamadı"
            yeni = []
            for u in eski:
                tr = RIIVO / "RDKE01/files/data/text" / ozgun[u]
                yeni.append(tr.read_bytes() if tr.is_file() else u)
            beklenen = kur(a, yeni)
            disc = f"/data/text/{ad}"
            hedef = RIIVO / "RDKE01/files" / disc.lstrip("/")
            if denetle:
                assert uyeler(lz10_ac(hedef.read_bytes())) == yeni, f"{ad}: güncel değil"
                assert f'disc="{disc}"'.encode() in xml, f"{ad}: XML'de yok"
            else:
                veri = lz10_sikistir(beklenen)
                assert lz10_ac(veri) == beklenen
                hedef.parent.mkdir(parents=True, exist_ok=True)
                hedef.write_bytes(veri)
                if f'disc="{disc}"'.encode() not in xml:
                    satirlar.append(f'    <file disc="{disc}" external="RDKE01/files{disc}" />'.encode() + nl)
            sayi += 1
            print(ad, sum(x != y for x, y in zip(eski, yeni)), "/", len(eski), "üye Türkçe")
        if satirlar:
            assert xml.count(b"</patch>") == 1
            i = xml.rindex(b"\n", 0, xml.index(b"</patch>")) + 1
            XML.write_bytes(xml[:i] + b"".join(satirlar) + xml[i:])
    print(sayi, "arşiv", "doğrulandı" if denetle else "yazıldı")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
