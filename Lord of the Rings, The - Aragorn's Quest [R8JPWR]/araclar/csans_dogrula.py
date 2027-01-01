"""Independent csans native FNC/FTBX validator; no producer imports."""
import struct,csv,hashlib
from pathlib import Path
from dogrula import SRC,ROOT

def parse_fnc(b):
    assert b[:4]==b'fnc0'; ranges,pages=struct.unpack_from('<HH',b,4)
    low,idx,high,res=struct.unpack_from('<4H',b,8)
    assert ranges==1 and low==32 and idx==res==0
    records={}
    for gid in range(low,high+1):
        advance,n,k,off=struct.unpack_from('<IBBH',b,16+8*(gid-low))
        p=24+off*8
        records[gid]=(advance,n,k,b[p:p+8*n+4*k])
    _,n,k,off=struct.unpack_from('<IBBH',b,16+8*(high-low))
    # Runtime 0x80459700..0x80459788 computes table start using final range and glyph.
    q=32+8*(off+n-1)+8*((k+1)//2)+8*ranges
    assert q==len(b)-(0x304 if pages==5 else 0x504)
    count=struct.unpack_from('<I',b,q)[0];selector=b[q+4:q+260]
    size=(count+sum(bool(x) for x in selector))*512
    assert q+260+size==len(b) and count==1
    def lookup(code):
        page=0 if code<256 else selector[code>>8]-1
        assert page>=0
        return struct.unpack_from('<H',b,q+260+512*page+2*(code&255))[0]
    return records,lookup,selector,pages

def atlas(b):
    assert b[:4]==b'FTBX' and len(b)==struct.unpack_from('<I',b,4)[0]+8
    n=struct.unpack_from('<I',b,8)[0]; offset=12; raw=[]
    for p in range(n):
        assert b[offset:offset+4]==b'TXET';size=struct.unpack_from('<I',b,offset+4)[0];c=b[offset:offset+8+size];offset+=8+size
        name=c[8:24].rstrip(b'\0');assert name==('csans%d'%p).encode()
        w,h=struct.unpack_from('<II',c,24);start=c.index(b' PIM')+8
        assert len(c)==start+w*h*4
        raw.append((c,c[start:],w,h))
    assert offset==len(b)
    return raw
def rgba(data,w,x,y):
    q=64*((y//4)*(w//4)+x//4)+2*((y%4)*4+x%4)
    return (data[q+1],data[q+32],data[q+33],data[q])
def crop(pages,record):
    assert record[1]==1
    p,x,y,bx,by,w,h=struct.unpack('<H6B',record[3][:8])
    d=pages[p];assert x+w<=d[2] and y+h<=d[3]
    return (bx,by,w,h),tuple(tuple(rgba(d[1],d[2],x+xx,y+yy) for xx in range(w)) for yy in range(h))
def validate_csans(xml,fpaths):
    original=SRC/'files/Data/font'; out=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
    paths={'/Data/font/csans0.fnc','/Data/font/csans.btf'}
    nodes={n.attrib['disc']:n for n in xml.findall('.//file') if n.attrib['disc'] in paths}
    assert set(nodes)==paths and all(k in fpaths for k in paths)
    assert all(nodes[k].attrib['external']=='R8JPWR/files'+k for k in paths)
    f0,f1=[(p/'csans0.fnc').read_bytes() for p in (original,out)]
    a0,a1=[(p/'csans.btf').read_bytes() for p in (original,out)]
    assert len(f0)==fpaths['/Data/font/csans0.fnc'] and len(a0)==fpaths['/Data/font/csans.btf']
    old,lo,s0,p0=parse_fnc(f0);new,ln,s1,p1=parse_fnc(f1)
    assert p0==5 and p1==6 and len(old)==215 and len(new)==221
    assert not any(s0) and s1[1]==2 and sum(s1)==2
    assert all(old[g]==new[g] for g in old) and all(lo(c)==ln(c) for c in range(32,256))
    aa,ab=atlas(a0),atlas(a1);assert len(aa)==5 and len(ab)==6 and aa==ab[:5]
    assert ab[-1][0][:8]==aa[0][0][:8] and ab[-1][0][24:100]==aa[0][0][24:100]
    rows=list(csv.DictReader((ROOT/'ceviri/csans_glifler.csv').open(encoding='utf-8',newline='')))
    assert [r['TR'] for r in rows]==list('ĞğİıŞş')
    codes={ord(r['TR']) for r in rows};assert all(ln(c)==32 for c in range(256,512) if c not in codes)
    used=set()
    for j,r in enumerate(rows):
        ch=r['TR'];gid=ln(ord(ch));assert gid==247+j and new[gid][2]==0
        xy,matrix=crop(ab,new[gid]); bx,by,w,h=xy
        page,x,y,*_=struct.unpack('<H6B',new[gid][3]);assert page==5 and (x,y)==(int(r['x']),int(r['y']))
        rect={(xx,yy) for yy in range(y,y+h) for xx in range(x,x+w)}
        assert not used&rect;used|=rect
        assert any(p[3] for row in matrix for p in row)
        base={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}[ch]
        oldxy,oldpx=crop(aa,old[lo(ord(base))]);assert new[gid][0]==old[lo(ord(base))][0] and bx==oldxy[0] and w==oldxy[2]
        # Source base bitmap exact. Separate accents/dot-removal change only the new glyph.
        if ch in 'Ğğİ':
            delta=h-oldxy[3];assert delta in (3,4) and by==oldxy[1]-delta and matrix[delta:]==oldpx
            assert any(p[3] for row in matrix[:delta] for p in row)
        elif ch=='ı':
            assert by==oldxy[1]+4 and matrix==oldpx[4:]
        else:
            assert by==oldxy[1] and matrix[:len(oldpx)]==oldpx and any(p[3] for row in matrix[len(oldpx):] for p in row)
        print(ch,'native gid',gid,'bearing',bx,by,'size',w,h)
    d=ab[-1]
    assert all(rgba(d[1],d[2],x,y)==(0,0,0,0) for y in range(d[3]) for x in range(d[2]) if (x,y) not in used)
    # Source text renderer lookup and endian-aware loader instructions verified against immutable DOL hash.
    dol=(SRC.parent/'pal_audit/sys/main.dol').read_bytes()
    assert hashlib.sha256(dol).hexdigest()=='02afc045f267273cbbe06ce76409f351d6403af0d555c5147ab5f70acede305b'
    assert dol[0x8045b424-0x80003fe0:0x8045b470-0x80003fe0].hex().startswith('280400204080000c')
    print('CSANS NATIVE FONT HATA 0 | real U+01xx page, 6 appended glyphs, 215 source metrics and 5 original atlas chunks exact; other fonts unresolved')
    return len(f1)+len(a1)
