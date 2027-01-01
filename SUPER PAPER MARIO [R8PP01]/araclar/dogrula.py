#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bağımsız Super Paper Mario metin/BFN/Riivolution doğrulayıcısı."""
import csv, re, hashlib, struct, xml.etree.ElementTree as ET
from pathlib import Path
G=Path(__file__).resolve().parent.parent
B=Path.home()/"AppData/Local/Temp/opencode/wii/R8PP01"
S=B/"kaynak/DATA/files"
U=B/"kaynak_diller/files/msg/UK"
Y=G/"yama/riivolution"
P=Y/"R8PP01"
T={"ğ":0x80,"Ğ":0x81,"ı":0x83,"İ":0x85,"ş":0x86,"Ş":0x87}
INV={v:k for k,v in T.items()}
BASE={"ğ":"g","Ğ":"G","ı":"i","İ":"I","ş":"s","Ş":"S"}
R=re.compile(r"<[^<>]*>|%(?:\d+)?[sd]|[ØÞ®²³©]")
def enc(s):
    return b"".join(bytes([T[c]]) if c in T else c.encode("latin1") for c in s)
def dec(b):
    return "".join(INV.get(c,chr(c)) for c in b)
def records(b):
    assert b.endswith(b"\0")
    chunks=b.split(b"\0")
    assert chunks[-1]==b"" and len(chunks)%2
    return list(zip(chunks[::2][:-1],chunks[1::2]))
def sha(b):return hashlib.sha256(b).hexdigest()
def parse_font(data):
    assert data[:8]==b"FONTbfn1" and struct.unpack_from(">I",data,8)[0]==len(data)
    count=struct.unpack_from(">I",data,12)[0];off=32
    maps={};widths={};cells={};ranges=[];n=0
    while off<len(data):
        tag,z=struct.unpack_from(">4sI",data,off)
        assert z>=8 and off+z<=len(data)
        chunk=data[off:off+z];n+=1
        if tag==b"MAP1":
            method,first,last,k=struct.unpack_from(">4H",chunk,8)
            assert method in (2,3)
            if method==2:
                assert last-first+1==k
                pairs=[(first+i,v) for i,v in enumerate(struct.unpack_from(f">{k}H",chunk,16))]
            else:
                pairs=[struct.unpack_from(">HH",chunk,16+4*i) for i in range(k)]
                assert pairs==sorted(pairs) and all(first<=c<=last for c,_ in pairs)
            assert all(c not in maps for c,_ in pairs)
            maps.update(pairs)
        elif tag==b"WID1":
            start,end=struct.unpack_from(">HH",chunk,8)
            assert len(chunk)>=12+2*(end-start+1)
            for i in range(start,end+1):
                assert i not in widths
                widths[i]=chunk[12+2*(i-start):14+2*(i-start)]
        elif tag==b"GLY1":
            start,end,cw,ch,sz,typ,cols,rows,w,h=struct.unpack_from(">HHHHIHHHHH",chunk,8)
            assert cw==ch==24 and typ==0 and cols==21 and rows==8 and w==512 and h==256 and sz==65536
            assert len(chunk)==32+((end-start+1+167)//168)*sz
            for gid in range(start,end+1):
                local=gid-start; sheet,slot=divmod(local,168);cell=[]
                for y in range(24):
                    for x in range(24):
                        X=(slot%21)*24+x;Y=(slot//21)*24+y
                        a=32+sheet*sz+((Y//8)*64+X//8)*32+(Y%8)*4+X%8//2
                        v=chunk[a]&15 if X%2 else chunk[a]>>4
                        cell.append(v)
                assert gid not in cells
                cells[gid]=bytes(cell)
            ranges.append((start,end))
        off+=z
    assert off==len(data) and n==count
    assert set(maps.values())<=set(cells) and set(maps.values())<=set(widths)
    return maps,widths,cells,ranges
def main():
    rows=list(csv.DictReader((G/"ceviri/spm.csv").open(encoding="utf-8-sig",newline="")))
    assert len(rows)==8538
    over={int(r["index"]):r for r in csv.DictReader((G/"ceviri/uk_overrides.csv").open(encoding="utf-8-sig",newline=""))}
    expected=set()
    for lang,source in [("US",S/"msg/US"),("UK",U)]:
        i=0;changed=0;nonempty=0;datahash=hashlib.sha256()
        for native in sorted(source.glob("*.txt")):
            path=f"files/msg/{lang}/{native.name}";expected.add(path)
            old=records(native.read_bytes());out=(P/path).read_bytes();new=records(out)
            assert len(old)==len(new)
            assert [k for k,_ in old]==[k for k,_ in new]
            for (key,src),(_,dst) in zip(old,new):
                r=rows[i];en=src.decode("latin1")
                assert native.stem+"|"+key.decode("latin1")==r["anahtar"]
                if lang=="US":assert en==r["EN"]
                tr=r["TR"]
                if lang=="UK" and i in over:
                    o=over[i];assert o["anahtar"]==r["anahtar"] and o["EN_UK"]==en
                    tr=o["TR"]
                if not tr:tr=en
                assert R.findall(tr)==R.findall(en),(lang,i,r["anahtar"])
                assert dst==enc(tr),(lang,i,r["anahtar"])
                assert R.findall(dec(dst))==R.findall(en),(lang,i)
                changed+=src!=dst;nonempty+=bool(src);i+=1
            datahash.update(path.encode()+b"\0"+out)
        assert i==8538
        print(lang,"records",i,"nonempty",nonempty,"changed",changed,"aggregate SHA256",datahash.hexdigest())
    # Same key appears twice with different source and translated button controls.
    assert rows[929]["anahtar"]==rows[930]["anahtar"] and rows[929]["TR"]!=rows[930]["TR"]
    for lang in ("US","EU"):
        path=f"files/font/papermarioset_{lang}.bfn";expected.add(path)
        orig=(S/path.removeprefix("files/")).read_bytes();new=(P/path).read_bytes()
        a,w,c,rg=parse_font(orig);an,wn,cn,rgn=parse_font(new)
        import font_assets_dogrula
        font_assets_dogrula.verify(lang,orig,new)
        assert all(an[k]==v for k,v in a.items())
        devredilen={an[T[tr]] for tr in T}&set(c)  # Türkçe harfe verilen, metinde geçmeyen hücreler
        kurban={k for k,v in a.items() if v in devredilen}
        assert not any(k in dst for p in expected if p.endswith(".txt") for _,dst in records((P/p).read_bytes()) for k in kurban)
        assert all(wn[k]==v for k,v in w.items() if k not in devredilen)
        assert all(cn[k]==v for k,v in c.items() if k not in devredilen)
        assert len(an)==len(a)+6 and len(wn)==len(w)+6-len(devredilen) and len(cn)==len(c)+6-len(devredilen)
        assert max(cn)//168==max(c)//168  # yeni doku sayfası açılmaz
        for tr in "çÇöÖüÜğĞıİşŞ":
            code=T.get(tr,ord(tr));gid=an[code]
            assert any(cn[gid]) and len(cn[gid])==576 and gid in wn
            if tr in T:
                donor=a[ord(BASE[tr])]
                assert wn[gid]==w[donor] and cn[gid]!=c[donor]
        print(lang,"BFN",len(a),"->",len(an),"ranges",rg,"->",rgn,"SHA256",sha(new))
    xml=Y/"R8PP01.xml";tree=ET.parse(xml)
    files=tree.findall("./patch/file")
    assert len(files)==len(expected)==22
    assert {f.get("external") for f in files}=={"R8PP01/"+x for x in expected}
    assert all(f.get("disc")=="/"+f.get("external").removeprefix("R8PP01/files/") and (Y/f.get("external")).is_file() for f in files)
    print("XML",len(files),"real FST paths, SHA256",sha(xml.read_bytes()))
    print("HATA 0")
if __name__=="__main__":main()
