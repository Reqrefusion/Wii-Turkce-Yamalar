#!/usr/bin/env python3
"""Bir oyunun birden çok Riivolution XML'i aynı disk dosyasını tümden değiştiriyor mu?

Öyleyse hangisinin kazanacağı belli olmaz. Çıkış kodu çakışma varsa 1.
    python -X utf8 araclar/xml_cakisma.py
"""
import collections
import pathlib
import xml.etree.ElementTree as ET

KOK = pathlib.Path(__file__).resolve().parents[1]


def main() -> int:
    hata = 0
    for riivo in sorted(KOK.glob("*/yama/riivolution")):
        kimde = collections.defaultdict(set)
        for x in riivo.glob("*.xml"):
            for f in ET.parse(x).getroot().iter("file"):
                if f.get("offset") is None:
                    kimde[f.get("disc", "").lstrip("/").lower()].add(x.name)
        for disc, xmller in sorted(kimde.items()):
            if len(xmller) > 1:
                print(riivo.parents[1].name, disc, sorted(xmller))
                hata += 1
    print(f"{hata} çakışma")
    return 1 if hata else 0


if __name__ == "__main__":
    raise SystemExit(main())
