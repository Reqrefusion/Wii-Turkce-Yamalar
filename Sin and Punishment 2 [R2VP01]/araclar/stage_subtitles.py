#!/usr/bin/env python3
"""Native source-locked stage subtitle atlas patches; non-song TX resources only."""
import csv,struct,re,collections
from pathlib import Path
import opening_subtitles as O
G=Path(__file__).resolve().parents[1]
CSV=G/'ceviri/stage_subtitles.csv'
def tex(b):
    assert b[:4]==b'bres' and b[128:132]==b'TEX0'
    dat=128+struct.unpack_from('>I',b,144)[0]
    w,h,fmt=struct.unpack_from('>HHI',b,156)
    assert fmt==2 and w%8==h%4==0 and dat==192 and dat+w*h<=len(b)
    return dat,w,h
def source_frames(spr,source,idx):
    assert spr[:4]==b'SPRX'
    names=[spr[32+i*16:48+i*16].rstrip(b'\0').decode().upper().removesuffix('.TGA') for i in range(spr[4])]
    assert all(re.fullmatch(r'TX[1-7]_.*(?:_EN|EEN)',n) for n in names)
    p=struct.unpack_from('>I',spr,24)[0];assert p+40*spr[5]==len(spr)
    out=[]
    for i in range(spr[5]):
        q=p+i*40;assert spr[q:q+2]==b'\0('
        n=names[spr[q+2]];_,b=O.member(source,idx,n);_,w,h=tex(b)
        x,y,u,v,x2,y2,u2,v2=struct.unpack_from('>8f',spr,q+8)
        box=tuple(round(z) for z in (u*w,v*h,u2*w,v2*h))
        a,b0,c,d=box
        assert 0<=a<c<=w and 0<=b0<d<=h and a%8==c%8==0 and b0%4==d%4==0
        assert x2-x==c-a and y-y2==d-b0
        out.append((n,box))
    return out
def filename(n):return 'stage_'+n.lower()+'.bin'
def build(source):
    from subtitle_editable import check_scope
    check_scope('stage')
    with CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    groups=collections.defaultdict(list)
    for row in rows:groups[(row['archive'],row['sprite'])].append(row)
    patched={};src={};occupied={};aliases={};count=0
    with (source/'files/texture_eu.arc').open('rb') as f:
        idx=O.index(f);assert len(idx)==555
        for (archive,sprite),items in groups.items():
            assert re.fullmatch(r's0[1-7]dat[A-Za-z0-9]+\.arc',archive) and re.fullmatch(r'TX[1-7]_.*(?:_EN|EEN)',sprite)
            with (source/'files'/archive).open('rb') as h:_,spr=O.member(h,O.index(h),sprite)
            fs=source_frames(spr,f,idx);assert len(items)==len(fs)
            for i,(r,(name,box)) in enumerate(zip(items,fs)):
                assert int(r['frame'])==i and r['member']==name and r['box']==' '.join(map(str,box)) and r['sprx_sha256']==O.sha(spr)
                if name not in src:
                    off,raw=O.member(f,idx,name);src[name]=(off,raw);patched[name]=bytearray(raw);occupied[name]=set()
                else:off,raw=src[name]
                assert O.sha(raw)==r['source_sha256']
                dat,w,h=tex(raw);x,y,x2,y2=box
                blocks={(row//4)*(w//8)+col//8 for row in range(y,y2,4) for col in range(x,x2,8)}
                alias=(name,box);identity=(r["source_sha256"],r["EN"],r["TR"])
                if alias in aliases:
                    assert aliases[alias]==identity and blocks<=occupied[name], "inconsistent exact duplicate UV frame"
                    count+=int(r["EN"]!=r["TR"]);continue
                assert not occupied[name].intersection(blocks), "partial UV overlap"
                aliases[alias]=identity;occupied[name].update(blocks)
                if r['EN']==r['TR']:continue
                assert r['EN'].count('\n')==r['TR'].count('\n')
                import subtitle_editable as E
                pix=E.load('stage',r,box,w,h,raw[dat:dat+w*h]) if E.use_saved() else O.render(r['TR'],x2-x,y2-y)
                data=O.tile(pix,x2-x,y2-y)
                p=0
                for row in range(y,y2,4):
                    for col in range(x,x2,8):
                        dst=dat+((row//4)*(w//8)+col//8)*32
                        patched[name][dst:dst+32]=data[p:p+32];p+=32
                assert p==len(data);count+=1
    out=[]
    for n,(off,old) in src.items():
        dat,w,h=tex(old);new=patched[n]
        assert new[:dat]==old[:dat] and new[dat+w*h:]==old[dat+w*h:]
        if new!=old:out.append((n,off+dat,bytes(new[dat:dat+w*h])))
    return out,count
