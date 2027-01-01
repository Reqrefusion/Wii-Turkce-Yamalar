#!/usr/bin/env python3
"""H.A.W.X. 2 (RTAE41): görev telsiz konuşmalarının altyazıları (*.ccd, İngilizce olanlar).

.ccd big-endian: altyazı metni, "value" dizgisini gösteren işaretçi ile "display_time"
dizgisini gösteren işaretçi arasındaki u32 işaretçidir. Türkçe dizgiler dosya sonuna
eklenir, yalnız bu işaretçiler değiştirilir; başka hiçbir bayt yer değiştirmez.
Çeviri: "H.A.W.X. 2 [RTAE41]/ceviri/telsiz.csv" (EN;TR).

    python -X utf8 araclar/rtae41_telsiz.py [--dogrula]
"""
from __future__ import annotations

import csv
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from rtae41_altyazi import CIKTI, OYUN, WIT, XML, bayt

CSV = OYUN / "ceviri/telsiz.csv"
DIL_EKI = re.compile(r"_(french|german|italian|spanish)\.ccd$", re.I)
ADLAR = re.compile(r"^(mission_chatter|mission2_chatter|static|_static|@static|cutscene)")


def kaynaklar(g: str) -> dict[str, bytes]:
    imaj = next(Path("E:/wbfs").glob("*/RTAE41.wbfs"))
    subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                    "--files", "+*.ccd", "--dest", g + "/x"], check=True, capture_output=True)
    return {p.as_posix().split("/files/", 1)[1]: p.read_bytes()
            for p in sorted(Path(g).rglob("*.ccd"))
            if ADLAR.search(p.name) and not DIL_EKI.search(p.name)}


def metinler(b: bytes):
    """(işaretçinin yeri, İngilizce metin)"""
    def dizgi(o):
        if not (0 < o < len(b)) or b[o - 1] != 0:
            return None
        s = b[o:b.find(b"\0", o)]
        return s if all(c >= 32 for c in s) else None

    w = [struct.unpack_from(">I", b, i)[0] for i in range(0, len(b) - 3, 4)]
    for i in range(1, len(w) - 1):
        if dizgi(w[i - 1]) == b"value" and dizgi(w[i + 1]) == b"display_time":
            s = dizgi(w[i])
            if s is not None:
                yield i * 4, s.decode("cp1252")


def uret(b: bytes, tr: dict[str, str]) -> bytes | None:
    cikti = bytearray(b)
    cikti += b"\0" * (4 - len(cikti) % 4)
    yer: dict[str, int] = {}
    for o, en in metinler(b):
        t = tr[en]
        if t == en:
            continue
        if t not in yer:
            yer[t] = len(cikti)
            cikti += bayt(t) + b"\0"
        struct.pack_into(">I", cikti, o, yer[t])
    return bytes(cikti) if yer else None


def main() -> int:
    dogrula = "--dogrula" in sys.argv
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        tr = {r["EN"]: r["TR"] for r in csv.DictReader(fh, delimiter=";")}
    with tempfile.TemporaryDirectory() as g:
        src = kaynaklar(g)
    xml = XML.read_bytes()
    satirlar, adet = [], 0
    for ad, b in src.items():
        veri = uret(b, tr)
        if veri is None:
            continue
        adet += 1
        # Yeni dosyada her işaretçi çeviriyi göstermeli; eski gövdede yalnız işaretçiler değişmeli.
        for o, en in metinler(b):
            p = struct.unpack_from(">I", veri, o)[0]
            assert veri[p:veri.index(b"\0", p)] == bayt(tr[en]), (ad, en)
        ayni = bytearray(veri[:len(b)])
        for o, _ in metinler(b):
            ayni[o:o + 4] = b[o:o + 4]
        assert bytes(ayni) == b, ad
        hedef = CIKTI / ad
        if dogrula:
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
    print(adet, "telsiz dosyası,", "doğrulandı" if dogrula else f"yazıldı (XML'e +{len(satirlar)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
