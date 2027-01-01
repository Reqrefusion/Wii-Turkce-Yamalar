#!/usr/bin/env python3
"""S7DP52 kullanım sözleşmesi: Data/localization/eula_wii_en.txt satır satır Türkçeleştirilir.

Çeviri: ceviri/eula_tr.tsv (satır numarası, Türkçe). BOM, CRLF ve boş satırlar korunur.

    python -X utf8 "Angry Birds Star Wars [S7DP52]/araclar/eula_uret.py" [--dogrula]
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

G = Path(__file__).resolve().parents[1]
REPO = G.parent
WIT = REPO / "araclar/wit/wit.exe"
AD = "Data/localization/eula_wii_en.txt"
XML = G / "yama/riivolution/S7DP52.xml"
CIKTI = G / "yama/riivolution/S7DP52/files" / AD
NOT = "Bu çeviri bilgilendirme amaçlıdır; İngilizce özgün metin geçerlidir."


def kaynak() -> bytes:
    imaj = next(Path("E:/wbfs").glob("*/S7DP52.wbfs"))
    with tempfile.TemporaryDirectory() as g:
        subprocess.run([str(WIT), "extract", str(imaj), "--psel", "data", "--pmode", "none",
                        "--files", "+*eula_wii_en.txt", "--dest", g + "/x"], check=True, capture_output=True)
        return next(Path(g).rglob("eula_wii_en.txt")).read_bytes()


def uret() -> bytes:
    satir = kaynak().decode("utf-8-sig").split("\r\n")
    tr = {}
    for l in (G / "ceviri/eula_tr.tsv").read_text(encoding="utf-8").splitlines():
        i, t = l.split("\t", 1)
        tr[int(i)] = t
    dolu = {i for i, x in enumerate(satir) if x.strip()}
    assert set(tr) == dolu, ("eksik/fazla satır", sorted(set(tr) ^ dolu)[:10])
    cikti = [tr.get(i, x) for i, x in enumerate(satir)]
    cikti[0] += "\r\n" + NOT
    return "\r\n".join(cikti).encode("utf-8-sig")


def main() -> int:
    veri = uret()
    xml = XML.read_bytes()
    giris = f'<file disc="/{AD}" external="S7DP52/files/{AD}" />'
    if "--dogrula" in sys.argv:
        assert CIKTI.read_bytes() == veri, "güncel değil"
        assert f'disc="/{AD}"'.encode() in xml, "XML'de yok"
        print("EULA doğrulandı")
        return 0
    CIKTI.parent.mkdir(parents=True, exist_ok=True)
    CIKTI.write_bytes(veri)
    if f'disc="/{AD}"'.encode() not in xml:
        nl = b"\r\n" if b"\r\n" in xml else b"\n"
        assert xml.count(b"</patch>") == 1
        i = xml.rindex(b"\n", 0, xml.index(b"</patch>")) + 1
        XML.write_bytes(xml[:i] + b"    " + giris.encode() + nl + xml[i:])
    print("EULA yazıldı:", len(veri), "bayt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
