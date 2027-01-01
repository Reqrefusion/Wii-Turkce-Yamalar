#!/usr/bin/env python3
"""Independent validator for Just Dance 2014 LOC8 patches."""
from pathlib import Path
import csv,os,struct,xml.etree.ElementTree as ET,sys,re
G=Path(__file__).resolve().parent.parent
R=G.parent
sys.path.insert(0,str(R/"araclar"))
import brfnt_tr
S=Path(os.environ.get("TEMP",str(Path.home()/"AppData/Local/Temp")))/"opencode/wii/SJOP41/kaynak/DATA/files"
if not S.is_dir(): S=Path.home()/"AppData/Local/Temp/opencode/wii/SJOP41/kaynak/DATA/files"
D=G/"yama/riivolution/SJOP41/files"
def ipk(b):
    magic,ver,plat,base,n=struct.unpack_from(">5I",b); assert magic==0x50ec12ba
    p=48; out=[]
    for _ in range(n):
        flag,size,zsize,ts,off=struct.unpack_from(">IIIQQ",b,p);p+=28
        extra=b[p:p+8] if flag==2 else b"";p+=len(extra)
        f=[]
        for j in range(2):
            ln=struct.unpack_from(">I",b,p)[0];p+=4
            f.append(b[p:p+ln]);p+=ln
        crc,u=struct.unpack_from(">II",b,p);p+=8
        data=b[base+off:base+off+(zsize or size)]
        assert len(data)==(zsize or size)
        out.append((tuple(f),(flag,size,zsize,ts,extra,crc,u),data))
    assert p==base
    return b[:48],out
def loc(b):
    n,unk,count=struct.unpack_from(">3I",b);p=12;out=[]
    for j in range(n):
        if j: lid,c=struct.unpack_from(">II",b,p);p+=8
        else: lid,c=0,count
        rows=[]
        for _ in range(c):
            id,ln=struct.unpack_from(">II",b,p);p+=8;data=b[p:p+ln];p+=ln
            assert len(data)==ln
            rows.append((id,data.decode("utf-8")))
        out.append((lid,rows))
    return (n,unk,count),out,b[p:]
def main():
    rows=list(csv.DictReader((G/"ceviri/localisation.csv").open(encoding="utf-8-sig",newline="")))
    assert len(rows)==3795
    a,src=ipk((S/"BundleLogic_WII.ipk").read_bytes())
    b,dst=ipk((D/"BundleLogic_WII.ipk").read_bytes())
    assert a==b and len(src)==len(dst)==1609
    changes=0
    control=re.compile(r"\[[^\]\r\n]*\]|\{c\d+\}|#[A-Z0-9]{3}|%[0-9.]*[sduifz]|[½¤π§√Þ‰]|\r\n|\r|\n")
    table={int(r["ID"],16):r["TR"] for r in rows}
    assert len(table)==3795
    for r in rows:
        assert r["EN"] and r["TR"].strip()
        assert control.findall(r["EN"])==control.findall(r["TR"])
    for (name,m,raw),(name2,m2,data) in zip(src,dst):
        assert name==name2
        if name[1]!=b"localisation.loc8":
            assert m==m2 and raw==data
            continue
        changes+=1; assert m[0]==m2[0] and m[3:]==m2[3:]
        h,l,t=loc(raw);h2,l2,t2=loc(data)
        assert h==h2==(11,0,3795) and t==t2 and len(t)==80
        assert l[0][1]==[(int(r["ID"],16),r["EN"]) for r in rows]
        for (lid,source),(lid2,patched) in zip(l,l2):
            assert lid==lid2 and patched==[(eid,table[eid]) for eid,_ in source]
    assert changes==1
    from font_varliklari import verify as verify_assets
    verify_assets((S/"WiiFontEU.brfnt").read_bytes(),(D/"WiiFontEU.brfnt").read_bytes(),{ord(c) for row in rows for c in row["TR"]})
    f=brfnt_tr.Font((D/"WiiFontEU.brfnt").read_bytes())
    assert all(ord(k) in f.cmap for k in "çÇğĞıİöÖşŞüÜ")
    root=ET.parse(G/"yama/riivolution/SJOP41.xml").getroot()
    import sys
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import jd_strap
    jd_strap.dogrula("SJOP41")
    assert {e.get("disc") for e in root.findall(".//file") if not jd_strap.strap_mi(e.get("disc"))}=={"/BundleLogic_WII.ipk","/WiiFontEU.brfnt"}
    print("KONTROL 1609 IPK girdisi, 41745 LOC8 kaydı, 2 XML yolu; HATA 0")
if __name__=="__main__":
    try: main()
    except Exception as e:
        print("HATA 1:",repr(e));sys.exit(1)
