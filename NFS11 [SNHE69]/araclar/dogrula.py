#!/usr/bin/env python3
"""Independent native XGSL, XGSF/GX C4, FST and Riivolution validator."""
import csv,re,struct,argparse
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SNHE69'
SOURCE=TEMP/'kaynak/DATA/files/Data'
PATCH=ROOT/'yama/riivolution/SNHE69/files/Data'
FONTS=('KarnivoreBlack','ProLamina','YanoneKaffeesatz-Small')
PROTECTED=('ALBUM_','ARTIST_','SONG_','CREDITS_')
BASES=dict(zip('ĞğİıŞş','GgIiSs'))
def u32(b,o):return int.from_bytes(b[o:o+4],'little')
def be32(b,o):return int.from_bytes(b[o:o+4],'big')
def signature(t):return re.findall(r'%[diDsSfFuxX%]',t)

def xlc(b):
    assert b[:4]==b'XGSL' and u32(b,20)==len(b)
    n=u32(b,16); c=u32(b,12); assert (n,c)==(1273,8)
    p=32+8*(c-1); meta=bytearray(b[:p]);meta[20:28]=bytes(8)
    bounds=[u32(b,24)]+[u32(b,32+8*i) for i in range(c-1)]
    for i in range(c-1):meta[32+8*i:36+8*i]=bytes(4)
    cols=[]
    for z in bounds:
        assert z%2==0 and p+z<=len(b)
        s=b[p:p+z].decode('utf-16-le')
        assert s.endswith('\0')
        rows=s[:-1].split('\0')
        assert len(rows)==n
        cols.append(rows);p+=z
    assert p==len(b)
    return bytes(meta),cols

def fnt(b):
    assert b[:4]==b'XGSF'
    n=u32(b,8); pages=u32(b,12);assert len(b)==16+12*n
    rows=[struct.unpack_from('<6H',b,16+12*i) for i in range(n)]
    assert len({r[1] for r in rows})==n
    for pg,c,x,y,w,h in rows:
        assert pg<pages and x+w<=512 and y+h<=512
    return pages,rows

def twi(b):
    assert b[:4]==b'TWI\0'
    w,h,mips,fmt=struct.unpack_from('>4I',b,4)
    assert (w,h,fmt)==(512,512,4)
    palette=be32(b,24); assert palette==32
    start=32+palette; assert start+be32(b,28)<=len(b)
    p=bytearray(w*h)
    for y in range(h):
      for x in range(w):
        addr=start+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
        p[y*w+x]=(b[addr]>>(4*(1-x%2)))&15
    return p,start,start+w*h//2

def region(p,x,y,w,h):
    return b''.join(bytes(p[i*512+x:i*512+x+w]) for i in range(y,y+h))

def verifyfont(src,pat,name,used):
    a=(src/f'FE/Fonts/{name}.FNT').read_bytes();b=(pat/f'FE/Fonts/{name}.FNT').read_bytes()
    p,ra=fnt(a);q,rb=fnt(b)
    assert (len(ra),len(rb),p,q)==(911,917,p,p)
    assert a[:8]==b[:8] and a[12:]==b[12:len(a)]
    assert rb[:911]==ra and {chr(r[1]) for r in rb[-6:]}==set(BASES)
    chars={chr(r[1]) for r in rb}
    assert set('ÇçÖöÜüĞğİıŞş')|used<=chars
    page=p-1; file=f'FE/Fonts/{name}_{page:02d}.twi'
    old=(src/file).read_bytes();new=(pat/file).read_bytes()
    assert len(old)==len(new)
    pix,st,en=twi(old); updated,st2,en2=twi(new)
    assert (st,en)==(st2,en2) and old[:st]==new[:st] and old[en:]==new[en:]
    base,_,_=twi((src/f'FE/Fonts/{name}_00.twi').read_bytes())
    lookup={chr(r[1]):r for r in ra}
    allowed=set()
    for pg,c,x,y,w,h in rb[-6:]:
        assert pg==page and w and h
        bp,bc,bx,by,bw,bh=lookup[BASES[chr(c)]]
        assert bp==0 and (w,h)==(bw,bh)
        area={j*512+i for j in range(y,y+h) for i in range(x,x+w)}
        assert not (area&allowed)
        assert all(not (pg==r[0] and x<r[2]+r[4] and r[2]<x+w and y<r[3]+r[5] and r[3]<y+h) for r in ra)
        assert not any(pix[i] for i in area)
        orig=region(base,bx,by,bw,bh);added=region(updated,x,y,w,h)
        assert any(added) and added!=orig,(name,chr(c))
        allowed|=area
    changed={i for i,(x,y) in enumerate(zip(pix,updated)) if x!=y}
    assert changed<=allowed
    from font_work import verify_saved
    assert verify_saved(name,src,b,new)==6
    print(name,'911 original FNT exact, 6 Turkish glyphs,',len(changed),'changed pixels, all exterior/palette/mip tail exact')
    return {f'FE/Fonts/{name}.FNT',file}

def fst(raw):
    n=be32(raw,8);names=n*12;stack=[('',n)];result=set()
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        p=12*i;off=names+int.from_bytes(raw[p+1:p+4],'big')
        name=raw[off:raw.index(0,off)].decode('latin1');path=stack[-1][0]+'/'+name
        if raw[p]:stack.append((path,be32(raw,p+8)))
        else:result.add(path)
    return result

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=SOURCE)
    ap.add_argument('--patch',type=Path,default=PATCH)
    ap.add_argument('--fst',type=Path,default=TEMP/'redaksiyon-source/DATA/sys/fst.bin')
    args=ap.parse_args()
    src=args.source;pat=args.patch
    rel='Localisation/nfs_n2wii_hal.XLC'
    om,original=xlc((src/rel).read_bytes());pm,patched=xlc((pat/rel).read_bytes())
    assert om==pm and original[0]==patched[0]
    with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert [r['KEY'] for r in rows]==original[0] and [r['EN'] for r in rows]==original[1]
    protected=0;changed=0;used=set()
    for i,r in enumerate(rows):
        key=r['KEY']
        if key.startswith(PROTECTED):
            protected+=1
            assert all(patched[c][i]==original[c][i] for c in range(1,8)),key
            continue
        tr=(r['TR'] if r['TR'].strip() else r['EN']).replace('\u200b','')
        assert '\0' not in tr and '\u200b' not in tr
        if r['TR'].strip():assert r['EN'].count('\n')==tr.count('\n')
        used.update(tr)
        for c in range(1,8):
            assert signature(tr)==signature(original[c][i]) and patched[c][i]==tr,(key,c)
            changed+=patched[c][i]!=original[c][i]
    used-=set('\n\r\t')
    paths={rel}
    for name in FONTS:paths|=verifyfont(src,pat,name,used)
    assert {p.relative_to(pat).as_posix() for p in pat.rglob('*') if p.is_file() and 'HomeButton2' not in p.parts}==paths  # HOME menüsü home_aktar.py ile ayrıca eklenir
    tree=ET.parse(ROOT/'yama/riivolution/SNHE69.xml').getroot();nodes=[n for n in tree.findall('.//file') if 'HomeButton2' not in n.attrib['disc']]
    assert tree.find('id').attrib['game']=='SNHE'
    assert {x.attrib['disc'] for x in nodes}=={'/Data/'+x for x in paths}
    assert all(x.attrib['external']=='SNHE69/files'+x.attrib['disc'] for x in nodes)
    assert {'/Data/'+x for x in paths}<=fst(args.fst.read_bytes())
    # gömülü ProLamina: <memory> parçaları özgün baytlarla eşleşmeli ve açılınca altı Türkçe harfi içermeli
    import zlib
    dol=(src.parents[1]/'sys/main.dol').read_bytes();bellek=tree.findall('.//memory');assert len(bellek)==2
    for m in bellek:
        eski=bytes.fromhex(m.attrib['original']);yeni=(ROOT/'yama/riivolution'/m.attrib['valuefile']).read_bytes()
        assert dol.count(eski)==1 and len(yeni)<=len(eski)
        acik=zlib.decompress(yeni)
        if acik[:4]==b'XGSF':
            n=int.from_bytes(acik[8:12],'little');assert len(acik)==16+12*n
            assert set(map(ord,'ĞğİıŞş'))<={int.from_bytes(acik[18+12*i:20+12*i],'little') for i in range(n)}
    print('HATA 0 |',len(rows),'CSV,',7*len(rows),'dil hücresi,',protected*7,'özgün metadata,',changed,'kaynağa göre değişik, 7 FST',sum((pat/x).stat().st_size for x in paths),'B')
if __name__=='__main__':main()
