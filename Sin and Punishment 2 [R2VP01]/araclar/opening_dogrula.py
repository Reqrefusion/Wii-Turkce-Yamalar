#!/usr/bin/env python3
"""Independent opening NARC/BRRES/SPRX frame and sparse XML validator."""
import csv,struct,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
G=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/R2VP01/kaynak/DATA/files'
def digest(b):return hashlib.sha256(b).hexdigest()
def read_dir(p):
    with p.open('rb') as f:
        sig,n,names,base=struct.unpack('>4sIII',f.read(16));assert sig==b'NARC'
        f.seek(0);h=f.read(base)
    out={};ranges=[]
    for i in range(n):
        align,ni,off,size=struct.unpack_from('>4I',h,16+16*i)
        p0=16+16*n+ni;name=h[p0:h.index(b'\0',p0)].decode('ascii')
        assert size>0 and base+off+size<=p.stat().st_size
        assert name not in out
        out[name]=(base+off,size);ranges.append((off,off+size))
    ranges.sort();assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    return out
def data(p,r):
    with p.open('rb') as f:f.seek(r[0]);return f.read(r[1])
def verify(xml):
    a=S/'texture_eu.arc';d=read_dir(a);assert len(d)==555
    stage=S/'s00datcom.arc';st=read_dir(stage);s=data(stage,st['TX0_0_EN'])
    assert s[:6]==b'SPRX\x03\x11' and len(s)==780
    p=struct.unpack_from('>I',s,24)[0];assert p+17*40==len(s)
    rows=list(csv.DictReader((G/'ceviri/opening_subtitles.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==17
    names=[s[32+i*16:48+i*16].rstrip(b'\0').decode().upper().removesuffix('.TGA') for i in range(3)]
    outputs={};source={};dims={}
    root=ET.parse(xml)
    for name in names:
        assert name.startswith('TX0_0_') and name.endswith('_EN')
        old=data(a,d[name]);assert old[:4]==b'bres'
        t=old.index(b'TEX0');assert t==128
        assert struct.unpack_from('>I',old,t+16)[0]==64
        w,h,fmt=struct.unpack_from('>HHI',old,t+28);assert fmt==2 and w==512
        offset=d[name][0]+t+64;size=w*h
        from subtitle_editable import check_atlas
        check_atlas('opening',name,old,offset,w,h)
        ext='R2VP01/files/opening_'+name.lower()+'.bin'
        nodes=[z for z in root.iter('file') if z.get('external')==ext]
        assert len(nodes)==1
        z=nodes[0]
        assert z.get('disc')=='/texture_eu.arc' and int(z.get('offset'),0)==offset and int(z.get('length'),0)==size and z.get('resize')=='false'
        patched=(xml.parent/ext).read_bytes();assert len(patched)==size and offset%32==size%32==0
        outputs[name]=patched;source[name]=old[t+64:t+64+size];dims[name]=(w,h,old)
    assert len([z for z in root.iter('file') if z.get('disc')=='/texture_eu.arc' and z.get('external','').startswith('R2VP01/files/opening_')])==3
    used={name:set() for name in names};changed=0;physical=0
    for i,r in enumerate(rows):
        q=p+40*i;assert s[q:q+2]==b'\0('
        name=names[s[q+2]];w,h,old=dims[name]
        x,y,u,v,x2,y2,u2,v2=struct.unpack_from('>8f',s,q+8)
        box=tuple(round(k) for k in (u*w,v*h,u2*w,v2*h))
        assert int(r['frame'])==i and r['member']==name and r['source_sha256']==digest(old) and r['sprx_sha256']==digest(s)
        assert r['box']==' '.join(map(str,box)) and box[0]==0 and box[2]==w
        start=box[1]*w;end=box[3]*w
        assert start%32==end%32==0 and not used[name].intersection(range(start,end))
        used[name].update(range(start,end))
        a0=source[name][start:end];b0=outputs[name][start:end]
        if r['EN']==r['TR']:assert a0==b0
        else:
            assert a0!=b0 and sum(v>>4>0 for v in b0)>50
            from subtitle_editable import check as check_asset
            check_asset('opening',r,box,w,h,a0,b0)
            # Native alpha/intensity data; no text touching top/bottom row of the frame.
            def at(x,y):return b0[((y//4)*(w//8)+x//8)*32+y%4*8+x%8]
            ht=box[3]-box[1]
            assert all(at(x,y)>>4==0 for x in range(w) for y in (0,ht-1))
            changed+=1;physical+=sum(x!=y for x,y in zip(a0,b0))
    for name in names:
        assert all(a==b for i,(a,b) in enumerate(zip(source[name],outputs[name])) if i not in used[name])
    assert changed==16
    from subtitle_editable import check_scope
    check_scope('opening')
    print('opening HATA 0 |',changed,'translated / 17 SPRX frames |',physical,'changed native IA4 bytes | 3 sparse texture parts')
if __name__=='__main__':verify(G/'yama/riivolution/R2VP01.xml')
