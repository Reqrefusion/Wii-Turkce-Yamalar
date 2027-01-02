#!/usr/bin/env python3
"""Independent native stringtable/font/FST verification; does not import the builder."""
import csv, hashlib, re, struct, sys, xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SRC=Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RVVP78\kaynak")
OUT=ROOT / "yama/riivolution"
LOCS=("de","en","en-us","es","es-us","fr","fr-us","it","nl")
EN_SHA="bdfa59f4344256565757202c4c9ef9bae5e6d22b4b1bced73b1162f2a916dd48"
FONT_SHA="9c2e93a6b105ed231d01f3b828f2fd17a26fe73750c47fe9d0198ed14dcc9ea5"
ORIG_FONT_SHA="10d73f1591c572b3059c475a910b44945600f8f9e29348a71c016939ef93f3ac"
FST_SHA="399fc93b1c5c4f231fa3473296eb990478f668b6bcc561e6e89e9d93405c14b8"
TURKISH=dict(zip(map(ord,"ÇçÖöÜüĞğİıŞş"),[ord(c)-32 for c in "#$&*<>@[\\]^_"]))
MARKS=re.compile(r"%(?:\.\d+)?[a-zA-Z]|[+•\n]")
def digest(b): return hashlib.sha256(b).hexdigest()
def u32(b,p): return int.from_bytes(b[p:p+4],"big")
def table(b):
    n=u32(b,0x30); end=u32(b,0x14)
    assert n==514==u32(b,0x28)
    assert end==u32(b,0x24) and len(b)==48+end+514*8+32
    def txt(o):
        p=48+o; assert 0x1044<=p<48+end
        q=b.index(0,p,48+end); return b[p:q].decode("utf-8"),q+1
    entries=[]
    for i in range(513):
        o,sid=struct.unpack_from(">II",b,56+8*i); s,q=txt(o); entries.append((str(sid),o,s,q))
    o=u32(b,0x1040); s,q=txt(o); entries.append(("EXTRA",o,s,q))
    assert len({e[0] for e in entries})==514
    seen={}
    for i,o,s,q in entries: seen[o]=q
    for (o,q),(next_o,_) in zip(sorted(seen.items()),sorted(seen.items())[1:]):assert q==48+next_o
    assert min(seen)==0x1014 and max(seen.values())==48+end
    return entries,end,b[48+end:]
def fst_paths(b):
    n=u32(b,8); names=12*n; stack=[("",n)]; out={}
    for i in range(1,n):
        while i>=stack[-1][1]: stack.pop()
        t,o,z=struct.unpack_from(">III",b,i*12); p=names+(t&0xffffff); name=b[p:b.index(0,p)].decode("utf-8")
        path=stack[-1][0]+"/"+name
        if t>>24: stack.append((path,z))
        else: out[path]=z
    return out
def font_check(orig,b):
    assert digest(orig)==ORIG_FONT_SHA and digest(b)==FONT_SHA and len(orig)==len(b)==944393
    font1=b.index(b"font1\0"); start=b.rfind((font1-48).to_bytes(4,"big"),0,font1)-4
    def aframe(blob,fi):
        ptr=u32(blob,start+12*fi+8); sb=48+u32(blob,48+ptr); p3=48+u32(blob,sb); n=int.from_bytes(blob[sb+4:sb+6],"big")
        assert u32(blob,p3)==128
        rec=[struct.unpack_from(">11H",blob,sb+12+22*i) for i in range(n)]
        triples=[struct.unpack_from(">III",blob,p3+4+12*i) for i in range(128)]
        return rec,triples
    for fi,block in enumerate([2,1,0,3,6,5,4]):
        ar,at=aframe(orig,fi); br,bt=aframe(b,fi); assert len(ar)==len(br)
        assert all(ar[i]==br[i] for i in range(len(ar)) if i not in TURKISH.values())
        assert at[32:]==bt[32:]
        cmap={c:i for c,c2,i in bt[:32] if c!=0xffffffff}
        assert all(cmap[c]==idx for c,idx in TURKISH.items())
        maxy=max(r[10] for r in ar)
        allowed=set()
        off=48+block*0x20000
        for cp,idx in TURKISH.items():
            assert [t for t in bt[:32] if t[0]==cp]==[(cp,cp,idx)]
            r=br[idx]; x,y,w,x1,y1=r[4],r[5],r[6],r[9],r[10]
            # Inclusive X-right is a property of our 84 target records only.
            assert 0<=x<=x1<256 and w==x1-x+1 and maxy<y<=y1<256
            region={((yy//4)*64+xx//4)*16+(yy%4)*4+xx%4 for yy in range(y,y1+1) for xx in range(x,x+w)}
            assert len(region)==w*(y1-y+1) and not allowed.intersection(region)
            assert any(int.from_bytes(b[off+2*i:off+2*i+2],"big")>1500 for i in region)
            allowed.update(region)
        assert all(orig[off+2*i:off+2*i+2]==b[off+2*i:off+2*i+2] for i in range(65536) if i not in allowed)
    return 84
def main():
    source=(SRC/"files/locale/en/stringtable/stringTable.asset").read_bytes(); assert digest(source)==EN_SHA
    base,end,tail=table(source)
    rows=list(csv.DictReader((ROOT/"ceviri/strings.csv").open(encoding="utf-8-sig",newline="")))
    assert [(r["ID"],r["EN"]) for r in rows]==[(i,s) for i,o,s,q in base]
    for r in rows:
        assert MARKS.findall(r["EN"])==MARKS.findall(r["TR"]),r["ID"]
        assert re.match(r"^\s*",r["EN"]).group()==re.match(r"^\s*",r["TR"]).group()
        assert re.search(r"\s*$",r["EN"]).group()==re.search(r"\s*$",r["TR"]).group()
    fst=(SRC/"sys/fst.bin").read_bytes(); assert digest(fst)==FST_SHA; paths=fst_paths(fst)
    xml=ET.parse(OUT/"RVVP78.xml"); nodes=[n for n in xml.findall(".//file") if not n.attrib["disc"].startswith("/hbm/")]; assert len(nodes)==18  # HOME menusu home_aktar.py ile ayrica eklenir
    expected={"/locale/"+loc+"/"+name for loc in LOCS for name in ("stringtable/stringTable.asset","fontimages/fontimages.asset")}
    assert {n.attrib["disc"] for n in nodes}==expected and expected<=paths.keys()
    total=0; base_font=(SRC/"files/locale/en/fontimages/fontimages.asset").read_bytes(); font_proven=False
    base_groups={i:o for i,o,s,q in base}
    for loc in LOCS:
        native=(SRC/f"files/locale/{loc}/stringtable/stringTable.asset").read_bytes()
        orig,ne,nt=table(native); assert [x[0] for x in orig]==[x[0] for x in base] and nt==tail
        d=OUT/f"RVVP78/files/locale/{loc}"; b=(d/"stringtable/stringTable.asset").read_bytes(); f=(d/"fontimages/fontimages.asset").read_bytes(); total+=len(b)+len(f)
        entries,e,t=table(b); assert [(i,s) for i,o,s,q in entries]==[(r["ID"],r["TR"].translate(str.maketrans("ÇçÖöÜüĞğİıŞş","CcOoUuGgIiSs") if "Lua.org" in r["TR"] else {c:i+32 for c,i in TURKISH.items()})) for r in rows] and t==tail
        assert b[:20]==source[:20] and b[24:36]==source[24:36] and b[40:56]==source[40:56]
        old_new={}; new_old={}
        for i,o,s,q in entries:
            bo=base_groups[i]; assert bo not in old_new or old_new[bo]==o; assert o not in new_old or new_old[o]==bo
            old_new[bo]=o; new_old[o]=bo
        import os
        if os.environ.get("RVVP78_FONT_MODE")=="generated":assert digest(f)==FONT_SHA
        if not font_proven:
            font_check(base_font,f)
            if os.environ.get("RVVP78_FONT_MODE")!="generated":
                from font_work import validate
                validate(base_font,f)
            font_proven=True;reference_font=f
        else:assert f==reference_font
        assert all(n.attrib["external"]=="RVVP78/files"+n.attrib["disc"] for n in nodes)
    actual={str(p.relative_to(OUT)).replace("\\","/") for p in (OUT/"RVVP78").rglob("*") if p.is_file() and "hbm" not in p.parts}
    assert actual=={n.attrib["external"] for n in nodes}
    print(f"HATA 0 | 514 rows x 9 locales = 4626 | 510 pool offsets | 84 Turkish glyph mappings | 18 native FST files | {total} bytes")
if __name__=="__main__":main()
