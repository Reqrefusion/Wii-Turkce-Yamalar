#!/usr/bin/env python3
"""Lernerfolg Grundschule: Power Math [RZAPTV] Türkçe yama üreticisi.
Oyunun kendi resmi Türkçe XMLData dosyaları tüm dillere kopyalanır; klavye BRFNT fontuna
Türkçe glifler eklenir."""
from __future__ import annotations
import os, sys, tempfile
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent; REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt")); sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr, riivolution_xml
ID6 = "RZAPTV"
KAYNAK = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RZAPTV\kaynak\DATA\files\plm")
YAMA = OYUN / "yama"
DILLER = ["en", "de", "es", "fr", "it"]

def main():
    hedef = YAMA / "riivolution" / ID6
    tr = KAYNAK / "language" / "tr" / "XMLData"
    xmls = sorted(tr.glob("*.xml"))
    if len(xmls)!=6: raise ValueError("Expected 6 official Turkish XML files")
    env=riivolution_xml.disk_envanteri(ID6)
    kul=set()
    outputs={}
    for f in xmls:
        kul.update(f.read_text(encoding="utf-8-sig"))
        for lang in DILLER:
            rel=Path("files/plm/language")/lang/"XMLData"/f.name
            disc="/"+rel.as_posix().removeprefix("files/")
            if disc not in env.values():
                if f.name!="messages.xml" or lang not in ("es","fr","it"):raise ValueError(f"Missing disc target {disc}")
                continue
            outputs[rel]=f.read_bytes()
    fp=KAYNAK/"data_wii/keyboard/WiiBitmapFontType1.brfnt"
    src=brfnt_tr.Font(fp.read_bytes())
    font,rap=brfnt_tr.font_isle(fp.read_bytes(),kul)
    from font_varliklari import apply
    font=apply(fp.read_bytes(),font,kul)
    new=brfnt_tr.Font(font)
    if not all(ord(c) in new.cmap for c in "çÇğĞıİöÖşŞüÜ"):raise ValueError("Missing Turkish glyph")
    for c in kul:
        if ord(c) in src.cmap:
            gid=src.cmap[ord(c)]
            if new.cmap.get(ord(c))!=gid or new.matris(gid)!=src.matris(gid):raise ValueError(f"Used glyph changed: {c!r}")
    outputs[Path("files/plm/data_wii/keyboard/WiiBitmapFontType1.brfnt")]=font
    if len(outputs)!=28:raise ValueError("Expected 28 actual disc targets")
    existing={f.relative_to(hedef) for f in hedef.rglob("*") if f.is_file()}
    stale=existing-set(outputs)
    allowed={Path("files/plm/language")/l/"XMLData/messages.xml" for l in ("es","fr","it")}
    if not stale<=allowed:raise ValueError(f"Unexpected patch files {stale}")
    for f in stale:
        target=hedef/f
        if not target.resolve().is_relative_to(hedef.resolve()) or target.read_bytes()!=(tr/"messages.xml").read_bytes():
            raise ValueError(f"Unexpected stale file {target}")
    for f in stale:(hedef/f).unlink()
    for rel, data in outputs.items():
        target=hedef/rel
        if target.is_file() and target.read_bytes()==data:continue
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=".plm-",suffix=".tmp",delete=False) as fp:
            fp.write(data);temp=Path(fp.name)
        try:os.replace(temp,target)
        finally:
            if temp.exists():temp.unlink()
    riivolution_xml.uret(ID6,YAMA,"Lernerfolg Grundschule: Power Math Türkçe Yama","araclar/yama_uret.py tarafından üretildi")
    print("27 translated official XMLs + 1 keyboard font: 28 targets")


if __name__=="__main__":
    main()
