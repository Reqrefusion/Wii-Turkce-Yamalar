#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Her oyunun bütün dosyalarını uzantıya bakmadan, içeriğinden tarar.

Aranan: font, doku, video ve İngilizce cümle içeren dosyalar (sıkıştırma ve U8/RARC
arşivleri açılarak) ve tanınmayan biçimler. Yamanın XML'inde olmayanlar ayrıca işaretlenir.

    python -X utf8 araclar/statik_tara.py [ID6 ...]      # ID verilmezse bütün oyunlar

Rapor: raporlar/statik/<ID6>.tsv (biten oyun atlanır; yeniden taramak için raporu silin).
İmaj E:\\wbfs'den salt okunur açılır; çıkarılan dosyalar %TEMP%\\opencode\\wii\\statik altına
yazılır ve oyun bitince silinir.
"""
from __future__ import annotations

import collections
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "araclar"))
import strap_ortak as S  # noqa: E402

WBFS = Path(os.environ.get("WII_WBFS", "E:/wbfs"))
GECICI = Path(tempfile.gettempdir()) / "opencode" / "wii" / "statik"
RAPOR = REPO / "raporlar" / "statik"
WIT = REPO / "araclar" / "wit" / "wit.exe"

# İngilizce cümlelerde sık geçen, başka dillerde ve ikili veride seyrek olan sözcükler
SOZCUK = r"(?:the|you|your|You|Your|The|Press|press|with|this|This|will|want|again)"
ASCII_RE = re.compile(rb"(?<![A-Za-z])" + SOZCUK.encode() + rb" [A-Za-z]{2,}")
UTF16_RE = re.compile(
    rb"\x00(?:t\x00h\x00e|y\x00o\x00u|Y\x00o\x00u|T\x00h\x00e|w\x00i\x00t\x00h|P\x00r\x00e\x00s\x00s)(?:\x00r)?\x00 \x00[A-Za-z]")
FONT = {b"RFNT": "font:brfnt", b"RFNA": "font:brfna", b"FONT": "font:bfn", b"OTTO": "font:otf",
        b"\x00\x01\x00\x00": None, b"FFNT": "font:ffnt", b"CFNT": "font:cfnt"}
VIDEO = {b"THP\0": "video:thp", b"BIKi": "video:bik", b"BIKh": "video:bik", b"MOC5": "video:mobiclip",
         b"MOC1": "video:mobiclip", b"KB2j": "video:bink2", b"CRID": "video:usm", b"\x00\x00\x01\xba": "video:mpeg",
         b"RVID": "video:rvid", b"DVDV": "video:dvdv"}
SES = (b"RSTM", b"RSAR", b"RWSD", b"RBNK", b"RSEQ", b"CSTM", b"FSB3", b"FSB4", b"OggS", b"AFS\0")
DOKU = {b"\x00\x20\xaf\x30": "doku:tpl"}
BILINEN = (b"RFNT", b"bres", b"U\xaa8-", b"RARC", b"Yaz0", b"Yay0", b"LZ77", b"MESG", b"INFO", b"FLOW",
           b"RLYT", b"RLAN", b"REFF", b"REFT", b"SCHv", b"RIFF", b"PK\3\4", b"\x89PNG", b"GFAC", b"darc")
AZAMI_AC = 40 * 1024 * 1024  # bundan büyük sıkıştırılmış dosyalar açılmaz
PARCA = 16 * 1024 * 1024


def u8_uyeler(d: bytes):
    kok = struct.unpack_from(">I", d, 4)[0]
    n = struct.unpack_from(">I", d, kok + 8)[0]
    if not 0 < n < 200000:
        return
    ad_tablosu = kok + 12 * n
    for i in range(1, n):
        tip_ad, ofs, boy = struct.unpack_from(">III", d, kok + 12 * i)
        if tip_ad >> 24:
            continue
        a = ad_tablosu + (tip_ad & 0xFFFFFF)
        yield d[a:d.find(b"\0", a)].decode("latin1"), d[ofs:ofs + boy]


def rarc_uyeler(d: bytes):
    veri = struct.unpack_from(">I", d, 12)[0] + 0x20
    n, ofs = struct.unpack_from(">II", d, 0x28)
    adlar = struct.unpack_from(">I", d, 0x34)[0] + 0x20
    if not 0 < n < 200000:
        return
    for i in range(n):
        p = 0x20 + ofs + 20 * i
        tip_ad, vofs, boy = struct.unpack_from(">III", d, p + 4)
        if tip_ad >> 24 & 2:
            continue
        a = adlar + (tip_ad & 0xFFFFFF)
        yield d[a:d.find(b"\0", a)].decode("latin1"), d[veri + vofs:veri + vofs + boy]


def incele(d: bytes, sonuc: collections.Counter, ornek: list, derin: int = 0) -> None:
    sihir = d[:4]
    sikismis = sihir in (b"Yaz0", b"LZ77", b"GFAC") or (len(d) > 8 and d[0] in (0x10, 0x11) and d[1:4] != b"\0\0\0")
    if sikismis and len(d) <= AZAMI_AC and derin < 4:
        try:
            acik = S.coz(d)[0]
            if acik != d:
                sonuc["sikistirilmis"] += 1
                return incele(acik, sonuc, ornek, derin + 1)
        except Exception:
            if sihir in (b"Yaz0", b"LZ77", b"GFAC"):
                sonuc["acilamadi"] += 1
    if sihir in (b"U\xaa8-", b"RARC") and derin < 4:
        try:
            uyeler = list(u8_uyeler(d) if sihir != b"RARC" else rarc_uyeler(d))
        except (struct.error, IndexError):
            uyeler = []
            sonuc["acilamadi"] += 1
        for _, veri in uyeler:
            incele(veri, sonuc, ornek, derin + 1)
        if uyeler:
            return
    if FONT.get(sihir):
        sonuc[FONT[sihir]] += 1
        return
    if sihir in VIDEO:
        sonuc[VIDEO[sihir]] += 1
        return
    if sihir in SES:
        return
    if sihir in DOKU:
        sonuc[DOKU[sihir]] += 1
    i = d.find(b"RFNT", 4)
    if i >= 0 and d[i + 4:i + 6] == b"\xfe\xff":
        sonuc["font:gomulu-brfnt"] += 1
    tex = d.count(b"TEX0") if sihir == b"bres" else 0
    if tex:
        sonuc["doku:tex0"] += tex
    for desen, ad in ((ASCII_RE, "ingilizce:ascii"), (UTF16_RE, "ingilizce:utf16")):
        for m in desen.finditer(d):
            sonuc[ad] += 1
            if len(ornek) < 3:
                s = d[max(0, m.start() - 10):m.start() + 60]
                s = s.replace(b"\0", b"") if ad.endswith("16") else s
                ornek.append(re.sub(r"[^ -~]+", " ", s.decode("latin1")).strip())


def dosya_tara(p: Path):
    sonuc, ornek = collections.Counter(), []
    boy = p.stat().st_size
    with p.open("rb") as f:
        bas = f.read(64)
        if boy <= AZAMI_AC:
            incele(bas + f.read(), sonuc, ornek)
        else:  # büyük dosya: açmadan parça parça ara
            if bas[:4] in VIDEO:
                sonuc[VIDEO[bas[:4]]] += 1
            elif bas[:4] not in SES:
                f.seek(0)
                kuyruk = b""
                while parca := f.read(PARCA):
                    d = kuyruk + parca
                    for desen, ad in ((ASCII_RE, "ingilizce:ascii"), (UTF16_RE, "ingilizce:utf16")):
                        for m in desen.finditer(d, len(kuyruk)):
                            sonuc[ad] += 1
                            if len(ornek) < 3:
                                ornek.append(re.sub(r"[^ -~]+", " ", d[m.start():m.start() + 60].decode("latin1")))
                    if b"RFNT\xfe\xff" in d:
                        sonuc["font:gomulu-brfnt"] += 1
                    kuyruk = d[-64:]
    sihir = bas[:4]
    taninan = (sihir in BILINEN or sihir in VIDEO or sihir in SES or sihir in DOKU or FONT.get(sihir)
               or bas[:1] in (b"\x10", b"\x11") or sonuc)
    yazi = re.sub(r"[^A-Za-z0-9_]", ".", sihir.decode("latin1"))
    return sonuc, ornek, "" if taninan else f"taninmadi:{yazi}/{sihir.hex()}"


def yama_dosyalari(xml: Path) -> set:
    yollar = set()
    for e in ET.parse(xml).iter():
        if e.tag in ("file", "folder") and e.get("disc"):
            yollar.add(e.get("disc").lstrip("/").lower())
    return yollar


def oyun_tara(gid: str, xml: Path, imaj: Path) -> None:
    rapor = RAPOR / f"{gid}.tsv"
    if rapor.is_file():
        return
    hedef = GECICI / gid
    shutil.rmtree(hedef, ignore_errors=True)
    if shutil.disk_usage(GECICI).free < 20 * 2**30:
        raise SystemExit("C: üzerinde 20 GB'tan az yer var; tarama durduruldu")
    try:
        r = subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                            "--overwrite", "--dest", str(hedef)], capture_output=True)
        dosyalar = [p for p in hedef.rglob("*") if p.is_file()]
        if not dosyalar:
            print(gid, "ÇIKARILAMADI", r.returncode, flush=True)
            return
        yama = yama_dosyalari(xml)
        adlar = {y.rsplit("/", 1)[-1] for y in yama}
        satirlar = []
        for p in sorted(dosyalar):
            rel = p.relative_to(hedef).as_posix()
            disk = rel.split("files/", 1)[1] if "files/" in rel else rel
            try:
                sonuc, ornek, yabanci = dosya_tara(p)
            except Exception as e:  # tek bozuk dosya oyunu durdurmasın
                sonuc, ornek, yabanci = collections.Counter(), [], f"hata:{type(e).__name__}"
            ingilizce = sonuc["ingilizce:ascii"] + sonuc["ingilizce:utf16"]
            ilginc = yabanci or ingilizce >= 3 or any(k.startswith(("font:", "video:")) for k in sonuc) or sonuc["acilamadi"]
            if not ilginc:
                continue
            l = disk.lower()
            durum = "yamada" if l in yama or l.rsplit("/", 1)[-1] in adlar or any(l.startswith(y + "/") for y in yama) else "YAMADA_YOK"
            bulgu = ",".join([f"{k}={v}" for k, v in sorted(sonuc.items())] + ([yabanci] if yabanci else []))
            satirlar.append(f"{durum}\t{disk}\t{p.stat().st_size}\t{bulgu}\t{' | '.join(ornek)}")
        RAPOR.mkdir(parents=True, exist_ok=True)
        rapor.write_text("durum\tdosya\tboyut\tbulgu\tornek\n" + "\n".join(satirlar) + "\n", encoding="utf-8")
        print(gid, f"{len(dosyalar)} dosya, {len(satirlar)} ilginç", flush=True)
    finally:
        shutil.rmtree(hedef, ignore_errors=True)


def main() -> None:
    GECICI.mkdir(parents=True, exist_ok=True)
    istenen = set(sys.argv[1:])
    oyunlar = {p.stem: p for p in sorted(REPO.glob("*/yama/riivolution/*.xml"))}
    imajlar = {p.stem: p for p in WBFS.glob("*/*.wbfs")}
    for gid, xml in oyunlar.items():
        if istenen and gid not in istenen:
            continue
        if gid not in imajlar:
            if len(gid) == 6:
                print(gid, "imaj yok", flush=True)
            continue
        oyun_tara(gid, xml, imajlar[gid])
    print("TARAMA BİTTİ", flush=True)


if __name__ == "__main__":
    main()
