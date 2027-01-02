#!/usr/bin/env python3
"""Riivolution XML üretici.

Bir oyun klasöründeki `yama/riivolution/<ID6>/` altındaki tüm dosyaları tarar
ve `yama/riivolution/<ID6>.xml` dosyasını yazar. Bu klasör SD karta olduğu gibi
kopyalanır:

    SD:/riivolution/<ID6>.xml
    SD:/riivolution/<ID6>/files/...

Kullanım:
    python araclar/riivolution_xml.py --id SC8P01 \
        --hedef "Wii Play - Motion [SC8P01]/yama" \
        --ad "Wii Play: Motion Türkçe Yama"
"""

from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
import re
import tempfile
import os
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr


def disk_envanteri(id6: str, repo: Path | None = None) -> dict[str, str]:
    """Convert WIT's extracted DATA/files listing to game FST-root paths."""
    repo = repo or Path(__file__).resolve().parent.parent
    inv = repo / "raporlar" / "dosya-listeleri" / f"{id6}.txt"
    if not inv.is_file():
        raise FileNotFoundError(f"Disk dosya envanteri bulunamadı: {inv}")
    paths = {}
    for line in inv.read_text(encoding="utf-8-sig", errors="strict").splitlines():
        line=line.strip()
        if line.endswith("/"):continue
        if line.startswith(("DATA/files/","./files/","files/")):
            prefix=next(x for x in ("DATA/files/","./files/","files/") if line.startswith(x))
            name="/"+line[len(prefix):]
            key=name.casefold()
            if key in paths and paths[key]!=name:
                raise ValueError(f"Belirsiz disk yolu: {name}")
            paths[key]=name
        elif line in ("DATA/sys/main.dol","./sys/main.dol","sys/main.dol"):
            paths["main.dol"]="main.dol"
    if not paths: raise ValueError(f"Boş disk dosya envanteri: {id6}")
    return paths


def disc_yolu(rel: str, env: dict[str, str]) -> str:
    """Resolve an extracted path against the actual disc file table."""
    rel=rel.replace(chr(92),"/").lstrip("/")
    if rel in ("sys/main.dol","DATA/sys/main.dol","files/DATA/sys/main.dol") and "main.dol" in env:
        return "main.dol"
    # Storage tree wrappers do not exist inside the FST.
    candidates=[rel]
    for prefix in ("files/DATA/files/","DATA/files/","files/"):
        if rel.startswith(prefix):
            candidates.insert(0,rel[len(prefix):])
    for candidate in candidates:
        key=("/"+candidate).casefold()
        if key in env:return env[key]
    # Some older patch directories omitted an intermediate source directory.
    suffix="/"+candidates[0]
    found=[path for path in env.values() if path.casefold().endswith(suffix.casefold())]
    if len(found)==1:return found[0]
    raise ValueError(f"Disk FST içinde eşleşmeyen/çoklu yama dosyası: {rel}")



def uret(id6: str, yama_klasoru: Path, ad: str, aciklama: str = "") -> Path:
    riivo = yama_klasoru / "riivolution"
    dosya_klasoru = riivo / id6
    if not dosya_klasoru.is_dir():
        raise FileNotFoundError(f"Yama dosyaları yok: {dosya_klasoru}")
    dosyalar = sorted(p for p in dosya_klasoru.rglob("*") if p.is_file())
    if not dosyalar:
        raise FileNotFoundError(f"{dosya_klasoru} boş")

    hedef = riivo / f"{id6}.xml"
    bellek = []
    if hedef.exists():
        root = ET.parse(hedef).getroot()
        # <memory> yamaları (gömülü kaynaklar) yeniden üretimde aynen korunur.
        bellek = [l for l in hedef.read_text(encoding="utf-8").splitlines() if l.lstrip().startswith("<memory ")]
        # Only refresh a simple full-file document in the generator's own format.
        patches = root.findall("patch")
        if (root.attrib != {"version":"1", "root":"/riivolution"}
                or [n.tag for n in root] != ["id", "options", "patch"]
                or root.find("id").attrib != {"game":id6[:4]} or len(root.find("id"))
                or len(patches) != 1 or patches[0].attrib != {"id":"tr_patch"}
                or any(n.tag != "file" or set(n.attrib) != {"disc","external"} or len(n)
                       for n in patches[0] if n.tag != "memory")):
            raise ValueError(f"Özel XML korunuyor, oyunun kendi üreticisini kullanın: {hedef}")
    env = disk_envanteri(id6)
    satirlar = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<wiidisc version="1" root="/riivolution">',
        f'  <id game="{escape(id6[:4])}" />',
        "  <options>",
        f'    <section name={quoteattr(ad)}>',
        '      <option name="Türkçe yama" id="tr_yama" default="1">',
        '        <choice name="Açık"><patch id="tr_patch" /></choice>',
        "      </option>",
        "    </section>",
        "  </options>",
        '  <patch id="tr_patch">',
    ]
    if aciklama:
        satirlar.append(f"    <!-- {escape(aciklama)} -->")
    for p in dosyalar:
        rel = p.relative_to(dosya_klasoru).as_posix()
        disc = disc_yolu(rel, env)
        satirlar.append(f'    <file disc="{escape(disc)}" external="{escape(id6 + "/" + rel)}" />')
    satirlar += bellek + ["  </patch>", "</wiidisc>"]
    data=(chr(10).join(satirlar)+chr(10)).encode("utf-8")
    generated = ET.fromstring(data)
    if hedef.exists():
        old = root.find("options")
        new = generated.find("options")
        def signature(node):
            return (node.tag, node.attrib, [signature(child) for child in node])
        if signature(old) != signature(new):
            raise ValueError(f"Özel seçenekler korunuyor: {hedef}")
        expected = {f.get("external"): f.get("disc") for f in generated.findall("patch/file")}
        if any(expected.get(f.get("external")) != f.get("disc") for f in root.findall("patch/file")):
            raise ValueError(f"Özel eşlemeler korunuyor: {hedef}")
    if not hedef.is_file() or hedef.read_bytes()!=data:
        with tempfile.NamedTemporaryFile(dir=riivo,prefix=".riivo-",suffix=".tmp",delete=False) as f:
            f.write(data);tmp=Path(f.name)
        try:os.replace(tmp,hedef)
        finally:
            if tmp.exists():tmp.unlink()
    return hedef


def main() -> int:
    ap = argparse.ArgumentParser(description="Riivolution XML üretir")
    ap.add_argument("--id", required=True, help="ID6 (ör. SC8P01)")
    ap.add_argument("--hedef", required=True, help="Oyunun yama/ klasörü")
    ap.add_argument("--ad", required=True, help="Riivolution'da görünecek ad")
    ap.add_argument("--aciklama", default="")
    args = ap.parse_args()
    hedef = uret(args.id, Path(args.hedef), args.ad, args.aciklama)
    print(f"Yazıldı: {hedef}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
