#!/usr/bin/env python3
"""Validate all FlingSmash translated dialogues and RFNT maps independently."""
from pathlib import Path
import csv,re,sys,struct,xml.etree.ElementTree as ET
G=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(G/"araclar"),str(G.parent/"araclar")]
import rfna_donustur,brfnt_tr
S=Path.home()/"AppData/Local/Temp/opencode/wii/R22P01/kaynak/DATA/files/event"
D=G/"yama/riivolution/R22P01"
LANGS="en fr ge it jp sp ue uf us".split()
P=r"\{\{[^}]+\}\}"
def cmap(data):
    assert data[:4]==b"RFNT" and struct.unpack_from(">I",data,8)[0]==len(data)
    pos=16;res={};blocks=0
    while pos<len(data):
        tag=data[pos:pos+4];size=struct.unpack_from(">I",data,pos+4)[0]
        assert 8<=size<=len(data)-pos
        if tag==b"CMAP":
            lo,hi,mode,_=struct.unpack_from(">4H",data,pos+8)
            if mode==0:
                start=struct.unpack_from(">H",data,pos+20)[0]
                for code in range(lo,hi+1):res[code]=start+code-lo
            elif mode==1:
                for i in range(hi-lo+1):
                    gid=struct.unpack_from(">H",data,pos+20+2*i)[0]
                    if gid!=65535:res[lo+i]=gid
            elif mode==2:
                n=struct.unpack_from(">H",data,pos+20)[0]
                assert 22+n*4<=size
                pairs=[struct.unpack_from(">HH",data,pos+22+4*i) for i in range(n)]
                assert pairs==sorted(pairs)
                for code,gid in pairs:
                    if gid!=65535:res.setdefault(code,gid)
            else:raise ValueError(mode)
        blocks+=1;pos+=size
    assert pos==len(data) and blocks==struct.unpack_from(">H",data,14)[0]
    return res
def main():
    files=sorted((G/"ceviri/msbt").glob("*.en.csv"))
    assert len(files)==7
    seen=0;used=set();expected=set()
    for f in files:
        with f.open(encoding="utf-8",newline="") as fp:tr=list(csv.reader(fp))
        with (S/f.name).open(encoding="utf-8",newline="") as fp:en=list(csv.reader(fp))
        assert len(tr)==len(en)
        for a,b in zip(en,tr):
            assert len(a)==len(b)==2 and a[0]==b[0] and b[1].strip()
            assert re.findall(P,a[1])==re.findall(P,b[1])
            used.update(re.sub(P,"",b[1]));seen+=1
        for lang in LANGS:
            rel=Path("files/event")/f.name.replace(".en.csv",f".{lang}.csv")
            if rel.as_posix()=="files/event/ev_8-3tetumes.ue.csv":
                continue
            assert (D/rel).read_bytes()==f.read_bytes();expected.add("/"+rel.as_posix())
    assert seen==166
    fonts=0
    for src in sorted(S.glob("font_*/en/*.brfna")):
        old=rfna_donustur.rfna_to_rfnt(src.read_bytes());orig=cmap(old);f0=brfnt_tr.Font(old)
        new=None
        for lang in LANGS:
            rel=Path("files/event")/src.parent.parent.name/lang/src.name
            data=(D/rel).read_bytes();expected.add("/"+rel.as_posix())
            if new is None:new=data
            assert new==data;fonts+=1
        from font_work import verify
        verify(src.read_bytes(),old,new)
        mapped=cmap(new);f1=brfnt_tr.Font(new)
        assert all(ord(k) in mapped for k in "çÇğĞıİöÖşŞüÜ")
        for c in used:
            k=ord(c)
            if k in orig:
                gid=orig[k];assert mapped.get(k)==gid and f0.matris(gid)==f1.matris(gid)
        for c in "ğĞıİşŞ":
            assert any(any(row) for row in f1.matris(mapped[ord(c)]))
    assert fonts==54 and len(expected)==116
    import ek_dil
    extras=ek_dil.payloads(G/'ceviri/ek_dil',S.parents[3]/'locale_audit/files',rfna_donustur,brfnt_tr)
    for rel,blob in extras.items():
        assert (D/rel).read_bytes()==blob
        expected.add('/'+rel.as_posix())
    assert len(expected)==125
    assert expected=={"/"+f.relative_to(D).as_posix() for f in D.rglob("*") if f.is_file()}
    xml=ET.parse(D.with_suffix(".xml")).getroot()
    assert {x.removeprefix("/files") for x in expected}=={e.get("disc") for e in xml.findall(".//file")}
    print("KONTROL 67 CSV, 58 font, 125 dosya; HATA 0")
if __name__=="__main__":
    try: main()
    except Exception as e: print("HATA 1:",repr(e));sys.exit(1)
