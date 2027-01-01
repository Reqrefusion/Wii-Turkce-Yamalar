#!/usr/bin/env python3
"""Verify official Turkish XML copy and repaired keyboard BRFNT."""
from pathlib import Path
import sys,xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P.parent/"araclar"))
import brfnt_tr
S=Path.home()/"AppData/Local/Temp/opencode/wii/RZAPTV/kaynak/DATA/files/plm"
Y=P/"yama/riivolution/RZAPTV"
def main():
    tr=S/"language/tr/XMLData";files=list(tr.glob("*.xml"));assert len(files)==6
    actual=set()
    for f in files:
        for lang in ("en","de","es","fr","it"):
            if f.name=="messages.xml" and lang in ("es","fr","it"):continue
            rel=Path("files/plm/language")/lang/"XMLData"/f.name
            data=(Y/rel).read_bytes();assert data==f.read_bytes()
            ET.fromstring(data);actual.add(rel.as_posix())
    rel="files/plm/data_wii/keyboard/WiiBitmapFontType1.brfnt"
    source=brfnt_tr.Font((S/"data_wii/keyboard/WiiBitmapFontType1.brfnt").read_bytes())
    font=brfnt_tr.Font((Y/rel).read_bytes());assert all(ord(c) in font.cmap for c in "çÇğĞıİöÖşŞüÜ")
    used=set("".join(f.read_text(encoding="utf-8-sig") for f in files))
    from font_varliklari import verify as verify_assets
    verify_assets((S/"data_wii/keyboard/WiiBitmapFontType1.brfnt").read_bytes(),(Y/rel).read_bytes(),used)
    for c in used:
        if ord(c) in source.cmap:
            gid=source.cmap[ord(c)];assert font.cmap[ord(c)]==gid and source.matris(gid)==font.matris(gid)
    actual.add(rel)
    nodes=ET.parse(Y.with_suffix(".xml")).getroot().findall(".//file")
    assert {n.get("external") for n in nodes}=={"RZAPTV/"+a for a in actual}
    assert {n.get("disc") for n in nodes}=={"/"+a.removeprefix("files/") for a in actual}
    assert len(actual)==28
    print("KONTROL 27 resmi Türkçe XML, 1 font; HATA 0")
if __name__=="__main__":
    try:main()
    except Exception as e:print("HATA 1:",repr(e));sys.exit(1)
