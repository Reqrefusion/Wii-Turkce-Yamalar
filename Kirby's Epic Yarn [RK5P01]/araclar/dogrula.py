#!/usr/bin/env python3
# -*- coding: utf-8 -*-
'''Bağımsız GFMC/GFAC/RFNT ve Riivolution doğrulaması.'''
import csv, re, struct, xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
G=Path(__file__).resolve().parent.parent
K=Path.home()/'AppData/Local/Temp/opencode/wii/RK5P01/kaynak/DATA/files'
Y=G/'yama/riivolution'
P=Y/'RK5P01/files'
def u32(b,i): return struct.unpack_from('>I',b,i)[0]
def gfmc(b):
    magic,ver,size,s1,s2,s3,t=struct.unpack_from('>7I',b)
    assert (magic,ver,size,s1,s2)==(0x47464d43,65536,len(b),28,2076)
    n=(s3-s2)//12
    assert s3-s2==n*12 and t-s3==n*4
    offsets=struct.unpack_from(f'>{n}I',b,s3)
    distinct=sorted(set(offsets)); assert distinct[0]==0
    records=[]
    for a,z in zip(distinct,distinct[1:]+[len(b)-t]):
        i=t+a; end=t+z
        assert b[i:i+4]==b'\0\x0aPG' and b[end-4:end]==b'\0\x0bPG'
        i+=4; blocks=[]
        while i<end-4:
            assert b[i:i+4]==b'\0\x0aTX'
            length=u32(b,i+4)*2; i+=8
            assert i+length<=end-4
            blocks.append(b[i:i+length].decode('utf-16-be'));i+=length
        assert i==end-4
        records.append(blocks)
    return b[s1:s3],tuple(distinct.index(o) for o in offsets),records
def sig(s):return re.findall(r'<[^<>]+>|[①②③④⑤⑥⑦⑧⑨⑩ⒶⒷ→←↑↓]|\+|\*',s),s.count('\n')
def bpe(b):
    i=0;out=bytearray()
    while i<len(b):
        table=[(j,) for j in range(256)]
        j=0
        while j<256:
            c=b[i];i+=1
            if c>127:j+=c-127;c=0
            for _ in range(min(c+1,256-j)):
                a=b[i];i+=1
                if a!=j:table[j]=(a,b[i]);i+=1
                j+=1
        n=struct.unpack_from('>H',b,i)[0];i+=2
        assert i+n<=len(b)
        @lru_cache(None)
        def expand(x):
            pair=table[x]
            return bytes(pair) if len(pair)==1 else expand(pair[0])+expand(pair[1])
        for x in b[i:i+n]:out+=expand(x)
        i+=n
    return bytes(out)
def gfa(b):
    assert b[:4]==b'GFAC'
    _,ver,info,isize,data,dsize=struct.unpack_from('<6I',b,4)
    assert struct.unpack_from('<I',b,info)[0]==1
    h,nameoff,size,off=struct.unpack_from('<4I',b,info+4)
    nameoff &= 0xffffff
    name=b[nameoff:b.index(0,nameoff)]
    assert b[data:data+4]==b'GFCP'
    gv,ct,ds,cs=struct.unpack_from('<4I',b,data+4)
    assert ct==1 and off==data and size==ds
    assert data+20+cs<=len(b)
    payload=bpe(b[data+20:data+20+cs])
    assert len(payload)==ds
    return (ver,h,name,gv),payload
def font(d):
    pos=d.index(b'RFNT');f=d[pos:pos+u32(d,pos+8)]
    assert f[:8]==b'RFNT\xfe\xff\x01\x04'
    n=struct.unpack_from('>H',f,14)[0];i=16
    mp={}; sections={}
    for _ in range(n):
        tag=f[i:i+4];size=u32(f,i+4);assert size>=8 and i+size<=len(f)
        if tag==b'CMAP':
            lo,hi,m=struct.unpack_from('>HHH',f,i+8)
            if m==0:
                start=struct.unpack_from('>H',f,i+20)[0]
                mp.update({c:start+c-lo for c in range(lo,hi+1)})
            elif m==2:
                count=struct.unpack_from('>H',f,i+20)[0]
                mp.update(dict(struct.unpack_from('>HH',f,i+22+4*j) for j in range(count)))
            else:raise AssertionError(m)
        else: sections[tag]=f[i:i+size]
        i+=size
    assert i==len(f)
    t=sections[b'TGLP']
    cw,ch,_,_=struct.unpack_from('>4B',t,8)
    ss=u32(t,12);sheets,fmt,rows,cols,tw,th,ptr=struct.unpack_from('>6HI',t,16)
    assert fmt==0
    data=f[ptr:ptr+sheets*ss]
    assert len(data)==sheets*ss
    metrics=sections[b'CWDH'][16:]
    def glyph(gid):
        sheet,cell=divmod(gid,rows*cols)
        x0=1+(cell%rows)*(cw+1); y0=1+(cell//rows)*(ch+1)
        g=[]
        for y in range(y0,y0+ch):
            for x in range(x0,x0+cw):
                off=sheet*ss+((y//8)*(tw//8)+x//8)*32+(y%8)*4+x%8//2
                g.append((data[off]>>(4 if x%2==0 else 0))&15)
        return bytes(g),metrics[gid*3:gid*3+3]
    return pos,len(f),mp,glyph
def oku_csv(p):
    with p.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    result = {r["en"]: r["tr"] for r in rows}
    assert len(result) == len(rows), f"Yinelenen kaynak: {p}"
    return result


def main():
    base=oku_csv(G/'ceviri/sozluk.csv')
    edits=oku_csv(G/'ceviri/bloklar.csv')
    seen=set(); chars=set(); paths=set(); records=blocks=changed=updates=0
    for p in sorted((K/'message/EnglishEU').glob('*.bin')):
        if 'StaffCredits' in p.name:continue
        rel=p.relative_to(K);paths.add(rel.as_posix())
        a,refs,src=gfmc(p.read_bytes()); b,newrefs,dst=gfmc((P/rel).read_bytes())
        assert a==b and refs==newrefs and len(src)==len(dst)
        records+=len(refs)
        for x,y in zip(src,dst):
            assert len(x)==len(y)
            for s,t in zip(x,y):
                old='\n'.join(base.get(l.strip()) or l for l in s.split('\n'))
                expected=old
                if s in edits and p.name!='ItemMessage_Sound.bin':
                    seen.add(s); expected=edits[s]
                assert t==expected and sig(s)==sig(t),(p.name,s,t)
                chars.update(t)
                blocks+=1;changed+=s!=t;updates+=old!=t
    assert seen==set(edits)
    print(f'GFMC: {records} kayıt, {blocks} blok, {changed} farklı çeviri, {updates} redakte blok / {len(seen)} benzersiz')
    for name in ('GameFont1.gfa','GameFont2.gfa'):
        rel='env/CommonEU/'+name;paths.add(rel)
        a,orig=gfa((K/rel).read_bytes());b,new=gfa((P/rel).read_bytes());assert a==b
        from font_varliklari import verify as verify_asset,plans,sha
        assert sha((K/rel).read_bytes())==plans()[name]["source_gfa_sha256"] and verify_asset(orig,new,name)==6
        o,n,mp,og=font(orig);p,m,np,ng=font(new)
        assert o==p and n==m and orig[:o]==new[:p] and orig[o+n:]==new[p+m:]
        added=set(np)-set(mp); removed=set(mp)-set(np)
        assert added=={ord(c) for c in 'ğĞıİşŞ'} and not (removed & {ord(c) for c in chars})
        donors={np[cp] for cp in added}
        aliases={cp for cp in mp.keys()&np.keys() if mp[cp] in donors}
        assert not (aliases & {ord(c) for c in chars})
        for cp in mp.keys()&np.keys():
            assert mp[cp]==np[cp]
            if cp not in aliases:assert og(mp[cp])==ng(np[cp])
        for cp in map(ord,'çÇğĞıİöÖşŞüÜ'):assert cp in np and any(ng(np[cp])[0])
        assert {ord(c) for c in chars if c!="\n"} <= set(np)
        print(name,len(np),'eşleme; 12/12 Türkçe; donör hariç mevcut glif/metrikler aynı')
    r=ET.parse(Y/'RK5P01.xml').getroot()
    assert r.find('id').get('game')=='RK5P'
    fs=r.findall('.//file'); assert len(fs)==len(paths)
    assert {f.get('disc').lstrip('/') for f in fs}==paths
    for f in fs:assert f.get('external')=='RK5P01/files/'+f.get('disc').lstrip('/')
    actual={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
    assert actual==paths
    print(len(paths),'hedef;',sum((P/p).stat().st_size for p in paths),'bayt; HATA 0')
if __name__=='__main__':main()
