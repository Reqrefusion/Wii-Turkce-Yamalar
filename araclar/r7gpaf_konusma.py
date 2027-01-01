#!/usr/bin/env python3
"""Dragon Ball: Revenge of King Piccolo (R7GPAF): hikâye konuşmaları (B_ENG/EVNT/MessageFunc.cnut).

Derlenmiş Squirrel betiğinde her satır bir dize sabitidir (etiket 0x08000010 + bayt boyu + UTF-16BE).
Satır sayısı ve denetim kodları korunur; dizelerin boyu değişebilir.

Çeviri: "DragonBall [R7GPAF]/ceviri/konusma.json" -> {"adlar": {EN: TR}, "mesajlar": [[EN, TR], ...]}
TR içinde " / " satır sınırıdır (yoksa sözcükler satırlara dengeli dağıtılır), "{}" satır içi düğme kodudur.

    python -X utf8 araclar/r7gpaf_konusma.py [--dogrula | --cikar]
"""
from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OYUN = next(REPO.glob("*[[]R7GPAF]"))
RIIVO = OYUN / "yama/riivolution"
XML = RIIVO / "R7GPAF.xml"
WIT = REPO / "araclar/wit/wit.exe"
REL = "B_ENG/EVNT/MessageFunc.cnut"
CEVIRI = OYUN / "ceviri/konusma.json"

ETIKET = b"\x08\x00\x00\x10"
KOD = r"[\x00-\x09\x0b-\x1f]\d*"
AD = re.compile(r"^((?:%s)*?\x07\d+\x1102)(.*?)\n$" % KOD, re.S)


def dizeler(b: bytes):
    i = 0
    while (i := b.find(ETIKET, i)) >= 0:
        n = struct.unpack_from(">I", b, i + 4)[0]
        if n < 4000:
            yield i, b[i + 8:i + 8 + n]
            i += 8 + n
        else:
            i += 4


def metin(r: bytes) -> str | None:
    if len(r) % 2:
        return None
    s = r.decode("utf-16-be", "surrogatepass")
    return s if re.search("[A-Za-z]{2}", s) and sum(ord(c) < 128 for c in s) > len(s) * .8 else None


def mesajlar(b: bytes):
    """(adlar, mesajlar): adlar [(ofs, baş, ad)], mesajlar [[(ofs, baş, gövde, kuyruk), ...]]."""
    adlar, liste, simdiki = [], [], []
    for ofs, ham in dizeler(b):
        s = metin(ham)
        if not s:
            continue
        if m := AD.match(s):
            if simdiki:
                liste.append(simdiki)
                simdiki = []
            adlar.append((ofs, m[1], m[2]))
            continue
        bas = re.match(r"(?:%s)*" % KOD, s)[0]
        kuyruk = re.search(r"(?:%s|\n)*$" % KOD, s[len(bas):])[0]
        govde = s[len(bas):len(s) - len(kuyruk)]
        if govde.strip():
            simdiki.append((ofs, bas, govde, kuyruk))
        if re.search(r"(\x1f\x00|\x04\d*\r|\x0c|\r|\x00)\n?$", s) and simdiki:
            liste.append(simdiki)
            simdiki = []
    if simdiki:
        liste.append(simdiki)
    return adlar, liste


def anahtar(m: list) -> str:
    return " / ".join(g for _, _, g, _ in m)


def bol(t: str, n: int) -> list[str]:
    """Sözcükleri en uzun satır en kısa olacak biçimde n satıra dağıtır."""
    soz = t.split(" ")
    if n == 1:
        return [t]
    if len(soz) <= n:
        return soz + [""] * (n - len(soz))
    alt, ust = max(map(len, soz)), len(t)

    def dene(w):
        sat = [soz[0]]
        for s in soz[1:]:
            if len(sat[-1]) + 1 + len(s) <= w:
                sat[-1] += " " + s
            else:
                sat.append(s)
        return sat

    while alt < ust:
        orta = (alt + ust) // 2
        if len(dene(orta)) <= n:
            ust = orta
        else:
            alt = orta + 1
    sat = dene(alt)
    return sat + [""] * (n - len(sat))


def kur(b: bytes, ceviri: dict, uyari: list) -> bytes:
    adlar, liste = mesajlar(b)
    yeni: dict[int, str] = {}
    for ofs, bas, ad in adlar:
        yeni[ofs] = bas + ceviri["adlar"][ad] + "\n"
    tr = dict(ceviri["mesajlar"])
    for m in liste:
        t = tr[anahtar(m)]
        parca = t.split(" / ") if " / " in t else bol(t, len(m))
        if len(parca) != len(m):
            parca = bol(" ".join(parca), len(m))
        kodlar = [k for _, _, g, _ in m for k in re.findall(KOD, g)]
        if sum(p.count("{}") for p in parca) != len(kodlar):
            raise ValueError(f"düğme kodu sayısı tutmuyor: {anahtar(m)!r} -> {t!r}")
        sira = iter(kodlar)
        for (ofs, bas, _, kuyruk), p in zip(m, parca):
            p = re.sub(r"\{\}", lambda _: next(sira), p)
            if len(re.sub(KOD, "X", p)) > 40:
                uyari.append(p)
            yeni[ofs] = bas + p + kuyruk
    cikti, son = bytearray(), 0
    for ofs, ham in dizeler(b):
        if ofs in yeni:
            veri = yeni[ofs].encode("utf-16-be", "surrogatepass")
            cikti += b[son:ofs] + ETIKET + struct.pack(">I", len(veri)) + veri
            son = ofs + 8 + len(ham)
    return bytes(cikti + b[son:])


def main() -> int:
    imaj = next(Path("E:/wbfs").glob("*/R7GPAF.wbfs"))
    with tempfile.TemporaryDirectory() as g:
        subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                        "--files", "+/files/" + REL, "--dest", g + "/x"], check=True, capture_output=True)
        kaynak = next(Path(g).rglob("MessageFunc.cnut")).read_bytes()
    if "--cikar" in sys.argv:
        adlar, liste = mesajlar(kaynak)
        print(json.dumps({"adlar": list(dict.fromkeys(a for _, _, a in adlar)),
                          "mesajlar": list(dict.fromkeys(map(anahtar, liste)))}, ensure_ascii=False))
        return 0
    uyari: list[str] = []
    veri = kur(kaynak, json.loads(CEVIRI.read_text(encoding="utf-8")), uyari)
    hedef = RIIVO / "R7GPAF/files" / REL
    xml = XML.read_bytes()
    if "--dogrula" in sys.argv:
        assert hedef.read_bytes() == veri, "çıktı güncel değil"
        assert f'disc="/{REL}"'.encode() in xml, "XML'de yok"
        print("doğrulandı")
        return 0
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(veri)
    if f'disc="/{REL}"'.encode() not in xml:
        nl = b"\r\n" if b"\r\n" in xml else b"\n"
        assert xml.count(b"</patch>") == 1
        i = xml.rindex(b"\n", 0, xml.index(b"</patch>")) + 1
        XML.write_bytes(xml[:i] + f'    <file disc="/{REL}" external="R7GPAF/files/{REL}" />'.encode() + nl + xml[i:])
    print(len(veri), "bayt yazıldı;", len(uyari), "satır 40 karakterden uzun")
    for u in uyari[:25]:
        print("   ", repr(u))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
