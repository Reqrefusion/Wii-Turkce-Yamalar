#!/usr/bin/env python3
"""Independent native label+safety pixel and sparse range validation."""
import csv,struct,collections
from pathlib import Path
from xml.etree import ElementTree as ET
from opening_dogrula import S,G,read_dir,data,digest
def verify(xml):
    src=S/'texture_eu.arc';idx=read_dir(src);assert len(idx)==555
    root=ET.parse(xml);nodes={z.get('external'):z for z in root.iter('file') if z.get('external','').startswith('R2VP01/files/ui_')}
    rows=list(csv.DictReader((G/'ceviri/ui_safety.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==11
    names={'FONT03EEN','FONT06EEN','STRAPAEEN','STRAPBEEN'}
    assert {r['member'] for r in rows}==names
    assert set(nodes)=={'R2VP01/files/ui_'+n.lower()+'.bin' for n in names}
    count=0;diff=0
    for n in sorted(names):
        raw=data(src,idx[n]);assert raw[:4]==b'bres' and raw[128:132]==b'TEX0'
        dat=128+struct.unpack_from('>I',raw,144)[0]
        w,h,fmt,levels=struct.unpack_from('>HHII',raw,156)
        assert dat==192 and fmt in (3,4) and levels==1
        old=raw[dat:dat+w*h*2];ext='R2VP01/files/ui_'+n.lower()+'.bin';z=nodes[ext]
        assert z.get('disc')=='/texture_eu.arc' and int(z.get('offset'),0)==idx[n][0]+dat and int(z.get('length'),0)==len(old) and z.get('resize')=='false'
        new=(xml.parent/ext).read_bytes();assert len(new)==len(old) and new!=old
        masks=set()
        def native(x,y):return ((y//4)*(w//4)+x//4)*32+2*((y%4)*4+x%4)
        for r in (r for r in rows if r['member']==n):
            assert digest(raw)==r['source_sha256']
            arc=S/r['archive'];spr=data(arc,read_dir(arc)[r['sprite']]);assert digest(spr)==r['sprx_sha256']
            i=int(r['frame']);assert spr[:4]==b'SPRX' and i<spr[5]
            p=struct.unpack_from('>I',spr,24)[0]+40*i;assert spr[p:p+2]==b'\0('
            _,_,u,v,_,_,u2,v2=struct.unpack_from('>8f',spr,p+8)
            srcbox=tuple(round(k) for k in (u*w,v*h,u2*w,v2*h))
            x,y,X,Y=tuple(map(int,r['box'].split()))
            if fmt==3:assert srcbox==(x,y,X,Y) and r['kind']=='ia8'
            else:assert srcbox[0]<=x<X<=srcbox[2] and srcbox[1]<=y<Y<=srcbox[3] and r['kind']=='rgb565'
            assert r['EN'].count('\n')==r['TR'].count('\n')
            offsets={native(xx,yy) for yy in range(y,Y) for xx in range(x,X)}
            assert not offsets.intersection(masks);masks.update(offsets)
            changed=[i for i in offsets if old[i:i+2]!=new[i:i+2]]
            assert len(changed)>10
            if fmt==3:assert sum(new[i]>0 for i in offsets)>10
            else:
                for i in offsets:
                    v=int.from_bytes(old[i:i+2],'big');rr=(v>>11)*255//31;gg=((v>>5)&63)*255//63;bb=(v&31)*255//31
                    assert rr<=gg+9 and gg<=bb+9
                assert sum(new[i:i+2]!=b'\xff\xff' for i in offsets)>20
            from safety_work import image
            proof={**r,'texture_size':[w,h],'format':fmt,'native_box':[x,y,X,Y]}
            mask,_=image(r['kind'],proof);assert mask.size==(X-x,Y-y)
            for yy in range(y,Y):
                for xx in range(x,X):
                    v=mask.getpixel((xx-x,yy-y))
                    if fmt==3:
                        i,a=v;assert i<=a;want=bytes((a,i))
                    else:
                        c=bytes.fromhex(r['color']);cr,cg,cb=[(255*(255-v)+k*v+127)//255 for k in c]
                        want=(((cr*31+127)//255<<11)|((cg*63+127)//255<<5)|((cb*31+127)//255)).to_bytes(2,'big')
                    off=native(xx,yy);assert new[off:off+2]==want
            count+=1;diff+=len(changed)
        assert all(old[i:i+2]==new[i:i+2] for i in range(0,len(old),2) if i not in masks)
    assert count==11
    print('UI HATA 0 |',count,'native text regions |',diff,'changed IA8/RGB565 pixels | 4 sparse ranges')
    return set(nodes)
if __name__=='__main__':verify(G/'yama/riivolution/R2VP01.xml')
