"""Independent native I8 font validator; no builder import."""
import csv,struct
from dogrula import SRC,ROOT
from rgba8_dogrula import fnc
def atlas(b):
    assert b[:4]==b'FTBG' and struct.unpack_from('<I',b,4)[0]+8==len(b)
    n=struct.unpack_from('<I',b,8)[0];offset=12;out=[]
    for k in range(n):
        assert b[offset:offset+4]==b'DXTG';l=struct.unpack_from('<I',b,offset+4)[0];c=b[offset:offset+8+l];offset+=8+l
        w,h=struct.unpack_from('>II',c,40);assert w%8==h%4==0 and c[62:64]==b'8I' and len(c)==128+w*h
        assert c[8:40].split(b'\0')[0].endswith(str(k).encode())
        image=[[None]*w for _ in range(h)];i=128
        for y in range(0,h,4):
            for x in range(0,w,8):
                for j in range(4):
                    image[y+j][x:x+8]=c[i:i+8];i+=8
        assert i==len(c);out.append((c,tuple(tuple(r) for r in image)))
    assert offset==len(b);return out
def crop(a,r):
    p,x,y,bx,by,w,h=struct.unpack('<H6B',r[3][:8]);im=a[p][1]
    assert x+w<=len(im[0]) and y+h<=len(im)
    return p,x,y,bx,by,tuple(tuple(z[x:x+w]) for z in im[y:y+h])
def validate_i8(xml,fpaths,preview=False):
    src=SRC/'files/Data/font';dst=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
    fp='Chisel_CN0.fnc';ap='Chisel_CN.btf';n,old,s0,l0=fnc((src/fp).read_bytes());n1,new,s1,l1=fnc((dst/fp).read_bytes())
    assert n==4 and n1==5 and len(old)==215 and len(new)==221
    assert not any(s0) and s1[1]==2 and sum(s1)==2
    assert all(old[x]==new[x] for x in old) and all(l0(x)==l1(x) for x in range(32,256))
    a,b=atlas((src/ap).read_bytes()),atlas((dst/ap).read_bytes());assert len(a)==n and len(b)==n1 and a==b[:-1]
    assert b[-1][0][:8]==a[0][0][:8] and b[-1][0][40:128]==a[0][0][40:128]
    rows=list(csv.DictReader((ROOT/'ceviri/i8_glifler.csv').open(encoding='utf-8',newline='')));assert [r['TR'] for r in rows]==list('ĞğİıŞş')
    chars={ord(r['TR']) for r in rows};assert all(l1(c)==32 for c in range(256,512) if c not in chars)
    occupied=set()
    for j,r in enumerate(rows):
        ch=r['TR'];gid=l1(ord(ch));assert gid==247+j and new[gid][2]==0
        pg,x,y,bx,by,px=crop(b,new[gid]);w,h=len(px[0]),len(px)
        _,_,_,obx,oby,opx=crop(a,old[l0(ord(r['base']))]);trim=int(r['trim']);opx=opx[trim:];oby+=trim
        assert new[gid][0]==old[l0(ord(r['base']))][0] and bx==obx and w==len(opx[0])
        if ch in 'Ğğİ':
            delta=h-len(opx);assert delta>1 and by==(oby-delta)&255 and px[delta:]==opx
            assert any(v for z in px[:delta] for v in z)
        elif ch=='ı':assert by==oby&255 and px==opx
        else:assert by==oby&255 and px[:len(opx)]==opx and any(v for z in px[len(opx):] for v in z)
        if r['donor'] and r['donor']!='breve':
            *_,mark=crop(a,old[l0(ord(r['donor']))]);mark=mark[int(r['start']):]
            coords=[(xx,yy) for yy,z in enumerate(mark) for xx,v in enumerate(z) if v]
            xmin,xmax=min(x for x,y in coords),max(x for x,y in coords)+1;ymin,ymax=min(y for x,y in coords),max(y for x,y in coords)+1
            mark=tuple(tuple(z[xmin:xmax]) for z in mark[ymin:ymax]);xx=(w-len(mark[0]))//2;yy=0 if ch=='İ' else len(opx)
            assert tuple(tuple(z[xx:xx+len(mark[0])]) for z in px[yy:yy+len(mark)])==mark
        assert pg==n and (x,y)==(int(r['x']),int(r['y']))
        rect={(xx,yy) for xx in range(x,x+w) for yy in range(y,y+h)};assert not occupied&rect;occupied|=rect
        if preview:
            print(ch)
            for z in px:print(''.join(' .:+#'[min(4,v*5//256)] for v in z))
    im=b[-1][1];assert all(v==0 for yy,z in enumerate(im) for xx,v in enumerate(z) if (xx,yy) not in occupied)
    total=0
    for f in (fp,ap):
        key='/Data/font/'+f;assert key in fpaths and (src/f).stat().st_size==fpaths[key]
        nodes=[node for node in xml.findall('.//file') if node.attrib['disc']==key];assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+key;total+=(dst/f).stat().st_size
    print('I8 NATIVE FONT HATA 0 | Chisel_CN 6 true Unicode glyphs, 215 old metrics, 4 old atlas chunks exact;',total,'B')
    return total
