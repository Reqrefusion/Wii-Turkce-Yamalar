"""Independent native FNC + RGBA8 atlas source check for four fonts."""
import csv,struct
from pathlib import Path
from dogrula import SRC,ROOT
from csans_dogrula import crop,rgba

def fnc(b):
    assert b[:4]==b'fnc0';ranges,pages,low,idx,hi,pad=struct.unpack_from('<6H',b,4)
    assert ranges==1 and (low,idx,pad)==(32,0,0)
    records={}
    for gid in range(low,hi+1):
        adv,l,k,off=struct.unpack_from('<IBBH',b,16+8*(gid-low))
        p=24+8*off;records[gid]=(adv,l,k,b[p:p+8*l+4*k])
    q=32+8*(off+l-1)+8*((k+1)//2)+8*ranges
    count=struct.unpack_from('<I',b,q)[0];selector=b[q+4:q+260]
    assert count==1 and q+260+(count+sum(bool(x) for x in selector))*512==len(b)
    def lookup(c):
        n=0 if c<256 else selector[c>>8]-1
        assert n>=0
        return struct.unpack_from('<H',b,q+260+n*512+2*(c&255))[0]
    return pages,records,selector,lookup
def atlas(b):
    wide=b[:4]==b'FTBG';assert wide or b[:4]==b'FTBX'
    assert struct.unpack_from('<I',b,4)[0]+8==len(b)
    n=struct.unpack_from('<I',b,8)[0];i=12;out=[];nl=32 if wide else 16
    for k in range(n):
        assert b[i:i+4]==(b'DXTG' if wide else b'TXET')
        l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+8+l];i+=8+l
        w,h=struct.unpack_from(('>' if wide else '<')+'II',c,8+nl)
        raw_size=4*w*h;q=len(c)-raw_size;assert q in (100,128,152) and w%4==h%4==0
        assert b'PIM' in c[:q]
        name=c[8:8+nl].split(b'\0')[0];assert name.endswith(str(k).encode())
        out.append((c,c[q:],w,h))
    assert i==len(b)
    return out
def validate_rgba8(xml,fpaths):
    src=SRC/'files/Data/font';dst=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
    rows=list(csv.DictReader((ROOT/'ceviri/rgba8_glifler.csv').open(encoding='utf-8',newline='')))
    assert len(rows)==30
    total=0;old_gids=0;old_pages=0
    for font in ('Carla_Thin','Leo','vsmall','valhallas','valhallabig'):
        fp=next(p for p in src.glob('*.fnc') if p.stem.lower()==font.lower()+'0')
        ap=next(p for p in src.glob('*.btf') if p.stem.lower()==font.lower())
        for p in (fp,ap):
            key='/Data/font/'+p.name
            assert key in fpaths and p.stat().st_size==fpaths[key]
            node=[n for n in xml.findall('.//file') if n.attrib['disc']==key];assert len(node)==1 and node[0].attrib['external']=='R8JPWR/files'+key
            total+=(dst/p.name).stat().st_size
        n,old,s0,l0=fnc(fp.read_bytes());n1,new,s1,l1=fnc((dst/fp.name).read_bytes())
        assert n1==n+1 and len(old)==215 and len(new)==221
        assert not any(s0) and s1[1]==2 and sum(s1)==2
        assert all(old[x]==new[x] for x in old) and all(l0(x)==l1(x) for x in range(32,256))
        a,b=atlas(ap.read_bytes()),atlas((dst/ap.name).read_bytes());assert len(a)==n and len(b)==n1 and a==b[:-1]
        nl=32 if ap.read_bytes()[:4]==b'FTBG' else 16
        q=len(a[0][0])-len(a[0][1])
        assert b[-1][0][:8]==a[0][0][:8] and b[-1][0][8+nl:q]==a[0][0][8+nl:q]
        rr=[r for r in rows if r['font']==font];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        chars={ord(r['TR']) for r in rr};assert all(l1(c)==32 for c in range(256,512) if c not in chars)
        used=set()
        for j,r in enumerate(rr):
            ch=r['TR'];gid=l1(ord(ch));assert gid==247+j and new[gid][2]==0
            xy,px=crop(b,new[gid]);bx,by,w,h=xy
            oldxy,opx=crop(a,old[l0(ord(r['base']))])
            trim=int(r['trim']);opx=opx[trim:];orig_y=oldxy[1]+trim
            assert new[gid][0]==old[l0(ord(r['base']))][0] and bx==oldxy[0] and w==oldxy[2]
            if ch in 'Ğğİ':
                delta=h-len(opx);assert delta>1 and by==(orig_y-delta)&255 and px[delta:]==opx
                assert any(p[3] for row in px[:delta] for p in row)
            elif ch=='ı':
                assert by==orig_y&255 and px==opx
            else:
                assert by==orig_y&255 and px[:len(opx)]==opx and any(p[3] for row in px[len(opx):] for p in row)
            if r['donor'] and r['donor']!='breve':
                _,accent=crop(a,old[l0(ord(r['donor']))]);accent=accent[int(r['start']):]
                coords=[(x,y) for y,row in enumerate(accent) for x,p in enumerate(row) if p[3]]
                xmin,xmax=min(x for x,y in coords),max(x for x,y in coords)+1
                ymin,ymax=min(y for x,y in coords),max(y for x,y in coords)+1
                accent=tuple(tuple(row[xmin:xmax]) for row in accent[ymin:ymax]);xx=(w-len(accent[0]))//2;yy=0 if ch=='İ' else len(opx)
                assert tuple(tuple(row[xx:xx+len(accent[0])]) for row in px[yy:yy+len(accent)])==accent
            page,x,y,*_=struct.unpack('<H6B',new[gid][3]);assert page==n and (x,y)==(int(r['x']),int(r['y']))
            rect={(xx,yy) for xx in range(x,x+w) for yy in range(y,y+h)};assert not used&rect;used|=rect
        d=b[-1];assert all(rgba(d[1],d[2],x,y)==(0,0,0,0) for y in range(d[3]) for x in range(d[2]) if (x,y) not in used)
        old_gids+=len(old);old_pages+=n
        print(font,'6 real Unicode glyphs,',n,'old atlas pages exact')
    print('RGBA8 NATIVE FONT HATA 0 | 30 new glyphs,',old_gids,'old metrics,',old_pages,'old atlas chunks exact;',total,'B')
    return total
