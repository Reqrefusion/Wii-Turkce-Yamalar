#!/usr/bin/env python3
"""Read-only native evidence audit of 387 deliberately preserved puzzle/raw rows."""
import argparse,collections,hashlib,struct
from pathlib import Path
from mesaj_arac import SOURCE,msg,font
SRC_HASH={"cddata.dig":"eb7f046589f68151a623c773f5155595545da493dc1c645ae060f3d307bc4d74","cddata1.dig":"46b59162d168b33a22d74d7821d431b7ce308694de5e0e18b117a02b7cdc9961","cddata2.dig":"e9f750353fd469f01c73b9d8924eecd36aa41288e0be8e741854fad78e5eebde"}
FR_HASH="2ed1350038da8f39276cbe5487ca591c05153b012c09f056a3a2e4a651dc3c58"
GROUP43={9:42,10:41,11:25,12:42,13:41,14:25,15:81,19:10,20:10,21:10,22:10,23:10,24:10,25:26}

def sha(b):return hashlib.sha256(b).hexdigest()
def group(p,g):
    with p.open("rb") as f:
        f.seek(16*g);off,size,n,z=struct.unpack(">4I",f.read(16));f.seek(off*2048);b=f.read(size*2048)
    assert len(b)==size*2048
    out={}
    for j in range(n):
        typ,l,o,z=struct.unpack_from(">4I",b,j*16);assert o+l<=len(b);out[j]=(typ,b[o:o+l])
    return out

def scan(p):
    d=p.read_bytes(); hits=0;prefixes=collections.Counter();nmagic=0;off=0;magic=bytes.fromhex("00010000")
    while True:
        pos=d.find(magic,off)
        if pos<0:break
        nmagic+=1;off=pos+4
        if pos+16>len(d):continue
        n,w,h,cw,ch=struct.unpack_from(">5H",d,pos+4)
        if not(161<=n<=4000 and 2<=cw<=64 and cw<=w<=4096 and 2<=ch<=64 and ch<=h<=4096 and pos+16+8*n<=len(d)):continue
        if any(struct.unpack_from(">H",d,pos+16+8*i)[0]!=i for i in range(8)):continue
        mp=font(d[pos:pos+16+8*n])
        if mp:
            hits+=1;prefixes[tuple(mp[i] for i in range(161))]+=1
    return prefixes,hits,nmagic

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--fr-source",type=Path,default=SOURCE.parents[2]/"locale_audit/files/cddata4.dig");a=ap.parse_args()
    for name,h in SRC_HASH.items():assert sha((SOURCE/name).read_bytes())==h
    rawpath=SOURCE/"cddata1.dig"; en0=group(rawpath,0);en43=group(rawpath,43)
    tables={(0,25):en0[25]};tables.update({(43,j):en43[j] for j in GROUP43})
    fr=False
    if a.fr_source.is_file():
        assert sha(a.fr_source.read_bytes())==FR_HASH
        fr0=group(a.fr_source,0);fr43=group(a.fr_source,43);fr=True
        for (g,j),(typ,buf) in tables.items():
            other=(fr0 if g==0 else fr43)[j];assert other[1]==buf and other[0]-typ==0x3000
    print("group,entry,native_type,rows,min,max,distinct,sha256")
    nrows=0
    for (g,j),(typ,buf) in sorted(tables.items()):
        r=msg(buf);assert r and len(r)==(4 if g==0 else GROUP43[j]);nrows+=len(r)
        vals=[v for row in r for v in row if v<0x8000];print(g,j,hex(typ),len(r),min(vals),max(vals),len(set(vals)),sha(buf),sep=",")
        if g==0:assert [len(row) for row in r]==[176,146,194,175] and max(vals)==160 and len(set(vals))==151
        if g==43 and j in (15,25):assert r==[(x,0x8000) for x in range(1,82 if j==15 else 27)]
        if g==43 and j in (19,20,21):
            ans=["".join(chr(v+64) for v in row[:-1]) for row in r]
            assert ans=={19:"CAT DOG END GET WIN CAR AIR PEN MAN COW",20:"DOOR LOSE DISC LAND NOTE LOVE GAME WEST HARD EAST",21:"START CLOUD WORLD PEACE POWER RESET HUMAN NEVER WOMAN SORRY"}[j].split()
    assert nrows==387
    allprefix=collections.Counter();allhits=0;magic=0
    for name in SRC_HASH:
        pref,h,m=scan(SOURCE/name);allprefix.update(pref);allhits+=h;magic+=m;print(name,h,"verified font hits",len(pref),"prefix groups")
    assert allhits==107 and len(allprefix)==3 and sorted(allprefix.values())==[1,8,98]
    if fr:
        pref,h,m=scan(a.fr_source);assert h==56 and len(pref)==1 and set(pref)<=set(allprefix)
    print("SOURCE AUDIT HATA 0:",nrows,"preserved records;",allhits,"EN embedded font hits /",len(allprefix),"mapping prefixes;",magic,"signature occurrences; FR byte-equality",fr)
    print("BLOCKER: no complete verified raw/puzzle character map; linked answer alphabet and clues are not translated.")
if __name__=="__main__":main()
