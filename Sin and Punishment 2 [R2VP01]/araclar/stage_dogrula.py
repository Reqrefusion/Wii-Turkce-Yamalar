#!/usr/bin/env python3
"""Independent source/geometry/sparse output verification for translated stage TX frames."""
import csv,collections,struct,re
from pathlib import Path
from xml.etree import ElementTree as ET
from opening_dogrula import read_dir,data,digest,S,G
def verify(xml):
    archive=S/'texture_eu.arc';idx=read_dir(archive);assert len(idx)==555
    groups=collections.defaultdict(list)
    with (G/'ceviri/stage_subtitles.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):groups[(r['archive'],r['sprite'])].append(r)
    root=ET.parse(xml);nodes={z.get('external'):z for z in root.iter('file') if z.get('external','').startswith('R2VP01/files/stage_')}
    seen={};known={};aliases={};changed=0;pixels=0;frames=0;duplicate=0
    for (arc,sprite),rows in groups.items():
        assert re.fullmatch(r's0[1-7]dat[A-Za-z0-9]+\.arc',arc) and re.fullmatch(r'TX[1-7]_.*(?:_EN|EEN)',sprite)
        p=S/arc;spr=data(p,read_dir(p)[sprite]);assert spr[:4]==b'SPRX';count=spr[5]
        q0=struct.unpack_from('>I',spr,24)[0];assert len(rows)==count and q0+count*40==len(spr)
        names=[spr[32+n*16:48+n*16].rstrip(b'\0').decode().upper().removesuffix('.TGA') for n in range(spr[4])]
        for i,r in enumerate(rows):
            q=q0+i*40;assert spr[q:q+2]==b'\0('
            name=names[spr[q+2]];assert re.fullmatch(r'TX[1-7]_.*(?:_EN|EEN)',name)
            if name not in known:
                old=data(archive,idx[name]);assert old[:4]==b'bres' and old[128:132]==b'TEX0'
                assert struct.unpack_from('>I',old,144)[0]==64
                w,h,fmt=struct.unpack_from('>HHI',old,156);assert fmt==2 and w%8==h%4==0
                from subtitle_editable import check_atlas
                check_atlas('stage',name,old,idx[name][0]+192,w,h)
                ext='R2VP01/files/stage_'+name.lower()+'.bin'
                raw=old[192:192+w*h];a=nodes.get(ext)
                if a is None:new=raw
                else:
                    off=idx[name][0]+192;assert off%32==0
                    assert a.get('disc')=='/texture_eu.arc' and int(a.get('offset'),0)==off and int(a.get('length'),0)==len(raw) and a.get('resize')=='false'
                    new=(xml.parent/ext).read_bytes();assert len(new)==len(raw)
                known[name]=(old,w,h,raw,new);seen[name]=set()
            old,w,h,raw,new=known[name]
            x,y,u,v,x2,y2,u2,v2=struct.unpack_from('>8f',spr,q+8);box=tuple(round(t) for t in (u*w,v*h,u2*w,v2*h))
            x0,y0,xx,yy=box
            assert int(r['frame'])==i and r['member']==name and r['box']==' '.join(map(str,box))
            assert digest(old)==r['source_sha256'] and digest(spr)==r['sprx_sha256']
            assert x2-x==xx-x0 and y-y2==yy-y0 and x0%8==xx%8==0 and y0%4==yy%4==0
            bs=[(row//4)*(w//8)+col//8 for row in range(y0,yy,4) for col in range(x0,xx,8)]
            frames+=1
            key=(name,box);identity=(r["source_sha256"],r["EN"],r["TR"])
            if key in aliases:
                assert aliases[key]==identity and set(bs)<=seen[name], "inconsistent exact duplicate UV frame"
                duplicate+=1;changed+=int(r["EN"]!=r["TR"]);continue
            assert not seen[name].intersection(bs), "partial UV overlap"
            aliases[key]=identity;seen[name].update(bs)
            a0=b''.join(raw[b*32:(b+1)*32] for b in bs);b0=b''.join(new[b*32:(b+1)*32] for b in bs)
            if r['TR']==r['EN']:assert a0==b0
            else:
                assert r['EN'].count('\n')==r['TR'].count('\n') and a0!=b0 and sum(b>>4>0 for b in b0)>30
                from subtitle_editable import check as check_asset
                check_asset('stage',r,box,w,h,a0,b0)
                bw=xx-x0;bh=yy-y0
                def px(x,y):return b0[((y//4)*(bw//8)+x//8)*32+y%4*8+x%8]>>4
                assert all(px(x,y)==0 for x in range(bw) for y in (0,bh-1))
                assert all(px(x,y)==0 for x in (0,bw-1) for y in range(bh))
                changed+=1;pixels+=sum(a!=b for a,b in zip(a0,b0))
    for name,(_,w,h,raw,new) in known.items():
        assert all(raw[p:p+32]==new[p:p+32] for p in range(0,len(raw),32) if p//32 not in seen[name])
    expected={n for n in idx if re.fullmatch(r'TX[1-7]_.*(?:_EN|EEN)',n)}
    assert set(known)==expected and len(expected)==43
    assert set(nodes)=={'R2VP01/files/stage_'+n.lower()+'.bin' for n,(_,_,_,a,b) in known.items() if a!=b}
    assert len(nodes)==43 and len([n for n in idx if n.startswith('SONG')])==25
    from subtitle_editable import check_scope
    check_scope('stage')
    print('Stage HATA 0 |',changed,'translated /',frames,'SPRX frames |',duplicate,'exact reused frames |',pixels,'changed native IA4 bytes |',len(nodes),'sparse atlas parts')
    return set(nodes)
if __name__=='__main__':verify(G/'yama/riivolution/R2VP01.xml')
