#!/usr/bin/env python3
"""Brawl native LZ10 little-endian + ARC archive: exact known standalone MSBIN copy updates."""
from __future__ import annotations
import hashlib,json,struct,collections,csv,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
MAP=ROOT/"ceviri/arc_inventory.json"

def sha(b):return hashlib.sha256(b).hexdigest()
def dec(b):
    if b[:4]==b"ARC\0":return b
    assert b[0]==16;n=int.from_bytes(b[1:4],"little");out=bytearray();p=4
    while len(out)<n:
        f=b[p];p+=1
        for i in range(8):
            if len(out)>=n:break
            if f&(128>>i):
                a,z=b[p:p+2];p+=2;l=(a>>4)+3;d=((a&15)<<8|z)+1;assert d<=len(out) and len(out)+l<=n
                out.extend((out[-d:]*((l+d-1)//d))[:l])
            else:out.append(b[p]);p+=1
    assert len(out)==n;return bytes(out)

def enc10(b):
    # Greedy native 3..18-byte back references. Exact read-back verified before save.
    n=len(b);assert n<0x1000000
    out=bytearray([16])+bytearray(n.to_bytes(3,"little"));i=0;last={}
    while i<n:
        fp=len(out);out.append(0);flag=0
        for bit in range(8):
            if i>=n:break
            end=min(n,i+18);l=0;dist=0
            if i+3<=n:
                k=b[i:i+3];prev=last.get(k,-999999)
                if 0<i-prev<=4096:
                    l=3;dist=i-prev
                    while i+l<end and b[prev+l]==b[i+l]:l+=1
            if l>=3:
                d=dist-1;flag|=128>>bit;out.extend((((l-3)<<4)|(d>>8),d&255));step=l
            else:out.append(b[i]);step=1
            for j in range(i,min(i+step,n-2)):last[b[j:j+3]]=j
            i+=step
        out[fp]=flag
    return bytes(out)

def parse_arc(b):
    assert b[:4]==b"ARC\0" and len(b)>=64
    count=struct.unpack_from(">H",b,6)[0];pos=64;members=[]
    for i in range(count):
        header=b[pos:pos+32];assert len(header)==32;size=struct.unpack_from(">I",header,4)[0];end=pos+32+size;nextpos=(end+31)&~31;assert nextpos<=len(b)
        members.append((header,b[pos+32:end],b[end:nextpos]));pos=nextpos
    assert pos==len(b),(pos,len(b));return b[:64],members

def leaves(b,path=()):
    if b[:4]!=b"ARC\0":yield path,b;return
    head,members=parse_arc(b)
    for i,(_,v,_) in enumerate(members):yield from leaves(v,path+(i,))

def ms_count(b):
    if len(b)<8:return None
    o=struct.unpack_from(">I",b)[0]
    if o<8 or o%4 or o>len(b) or o//4>10000:return None
    off=struct.unpack_from(">"+str(o//4)+"I",b)
    if off[-1]!=len(b) or off[0]!=o or any(y<x for x,y in zip(off,off[1:])):return None
    return len(off)-1

def repack(b,changes,path=()):
    if path in changes:return changes[path]
    if b[:4]!=b"ARC\0" or not any(k[:len(path)]==path for k in changes):return b
    header,members=parse_arc(b);out=bytearray(header)
    for i,(mh,v,pad) in enumerate(members):
        new=repack(v,changes,path+(i,));h=bytearray(mh);struct.pack_into(">I",h,4,len(new));out+=h+new
        need=(-len(out))&31
        if len(new)==len(v):assert len(pad)==need;out+=pad
        else:assert not any(pad);out+=bytes(need)
    return bytes(out)

def prove(old,new,changes,path=()):
    if path in changes:assert new==changes[path];return
    if not any(k[:len(path)]==path for k in changes):assert old==new;return
    ah,am=parse_arc(old);bh,bm=parse_arc(new);assert ah==bh and len(am)==len(bm)
    for i,((oh,ov,op),(nh,nv,np)) in enumerate(zip(am,bm)):
        assert oh[:4]==nh[:4] and oh[8:]==nh[8:]
        if len(ov)==len(nv):assert op==np
        else:assert not any(op) and not any(np)
        prove(ov,nv,changes,path+(i,))

def inventory(base):
    known={sha(p.read_bytes()):p.name for p in (base/"menu/msg").glob("*_en.msbin")};assert len(known)==21
    files=[*sorted((base/"menu2").glob("*_en.pac")),*sorted((base/"info2").glob("*_en.pac")),base/"stage/adventure/adventure_common_en.arc"]
    assert len(files)==62
    banks=[]
    for p in files:
        old=p.read_bytes();raw=dec(old);entries=[]
        for path,v in leaves(raw):
            c=ms_count(v)
            if c is not None:
                h=sha(v);entries.append({"path":list(path),"sha256":h,"rows":c,"size":len(v),"standalone":known.get(h)})
        banks.append({"file":p.relative_to(base).as_posix(),"sha256":sha(old),"raw_sha256":sha(raw),"raw_size":len(raw),"banks":entries})
    result={"archives":banks};return result

def extra_rows():
    p=ROOT/"ceviri/arc_extra.csv"
    groups={}
    if p.exists():
        with p.open(encoding="utf-8-sig",newline="") as f:
            for r in csv.DictReader(f):
                h=r["Bank"];i=int(r["Sira"])
                assert re.fullmatch("[0-9a-f]{64}",h) and i not in groups.setdefault(h,{})
                groups[h][i]=r
    return groups

def extra_patch(raw,rows):
    from yama_uret import msbin_oku,msbin_yaz,enc,disp,validate_translation
    records=msbin_oku(raw);assert set(rows)==set(range(len(records)))
    new=[]
    for i,source in enumerate(records):
        r=rows[i];en=r["EN"];tr=r["TR"]
        assert disp(source)==en and enc(en)==source
        validate_translation(en,tr)
        assert re.findall(r'(?:⟦12020C⟧Z|⟦A2⟧L|⟦FFFFFF12020C⟧VTO|⟦[0-9A-F]+⟧(?:NN|cc|KK|MM|EE|GG|UU|44|::|\*\*|\]\]|\.{5}|ϴ|\)333|\))?)',en)==re.findall(r'(?:⟦12020C⟧Z|⟦A2⟧L|⟦FFFFFF12020C⟧VTO|⟦[0-9A-F]+⟧(?:NN|cc|KK|MM|EE|GG|UU|44|::|\*\*|\]\]|\.{5}|ϴ|\)333|\))?)',tr)
        new.append(enc(tr))
    return msbin_yaz(new)

def outputs(base,dosyalar):
    inv=json.loads(MAP.read_text(encoding="utf-8"));out={};matches=0;rows=0;extra=extra_rows();seen=set();excopy=exrows=0
    for a in inv["archives"]:
        targets=[r for r in a["banks"] if r["standalone"] in dosyalar or r["sha256"] in extra]
        if not targets:continue
        p=base/a["file"];old=p.read_bytes();assert sha(old)==a["sha256"]
        raw=dec(old);assert sha(raw)==a["raw_sha256"];m=dict(leaves(raw));changes={}
        for r in targets:
            key=tuple(r["path"]);f=r["standalone"];h=r["sha256"];assert sha(m[key])==h
            if h in extra:
                assert f is None
                b=extra_patch(m[key],extra[h]);seen.add(h)
                if b!=m[key]:changes[key]=b;excopy+=1;exrows+=r["rows"]
            else:
                assert m[key]==(base/"menu/msg"/f).read_bytes() and f!="snd_title_en.msbin"
                changes[key]=dosyalar[f];matches+=1;rows+=r["rows"]
        if not changes:continue
        packed=repack(raw,changes);prove(raw,packed,changes)
        new=enc10(packed) if old[:4]!=b"ARC\0" else packed;assert dec(new)==packed
        out[a["file"]]=new;print("ARC",a["file"],len(targets),len(old),"->",len(new),flush=True)
    assert seen==set(extra)
    print("Runtime copies",matches,"physical rows",rows,"extra copies",excopy,"extra physical rows",exrows,"ARC files",len(out),flush=True)
    return out
if __name__=="__main__":
    # Explicit source inventory regeneration, game-local JSON only.
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("source",type=Path);a=ap.parse_args();inv=inventory(a.source);MAP.write_text(json.dumps(inv,ensure_ascii=False,indent=2)+"\n",encoding="utf-8");print(len(inv["archives"]),"archives")
