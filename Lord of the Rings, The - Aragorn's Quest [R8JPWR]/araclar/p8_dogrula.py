"""Independent P8 native atlas + real FNC Unicode expansion source proof."""
import csv,struct
from pathlib import Path
from dogrula import SRC,ROOT
from rgba8_dogrula import fnc
def alpha(v):return 255 if v&0x8000 else ((v>>12)&7)*255//7
def atlas(b):
    assert b[:4]==b'FTBX' and struct.unpack_from('<I',b,4)[0]+8==len(b)
    n=struct.unpack_from('<I',b,8)[0];offset=12;out=[]
    for k in range(n):
        assert b[offset:offset+4]==b'TXET';l=struct.unpack_from('<I',b,offset+4)[0];c=b[offset:offset+8+l];offset+=8+l
        w,h=struct.unpack_from('<II',c,24);assert w%8==h%4==0 and c[40:44]==b'P8\0\0'
        q=len(c)-w*h;p=q-520
        assert c[p-7:p-4]==b'LAP' and c[q-7:q-4]==b'PIM'
        assert c[8:24].split(b'\0')[0].endswith(str(k).encode())
        palette=struct.unpack_from('>256H',c,p)
        # Independent inverse tiling, block iteration rather than coordinate indexed encoder.
        image=[[None]*w for _ in range(h)];i=q
        for y in range(0,h,4):
            for x in range(0,w,8):
                for j in range(4):
                    image[y+j][x:x+8]=[palette[v] for v in c[i:i+8]];i+=8
        assert i==len(c);out.append((c,p,q,tuple(tuple(r) for r in image)))
    assert offset==len(b);return out
def crop(a,r):
    p,x,y,bx,by,w,h=struct.unpack('<H6B',r[3][:8]);im=a[p][3]
    assert x+w<=len(im[0]) and y+h<=len(im)
    return p,x,y,bx,by,tuple(tuple(z[x:x+w]) for z in im[y:y+h])
def validate_p8(xml,fpaths,preview=False):
    src=SRC/'files/Data/font';dst=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
    rows=list(csv.DictReader((ROOT/'ceviri/p8_glifler.csv').open(encoding='utf-8',newline='')));assert len(rows)==48
    total=old_gids=old_pages=new_count=0
    for font in ('fonta','tcktape','Nottke','fontb','NottkeL','NottkeO','KomikaDT','BSTWARS'):
        fp=next(p for p in src.glob('*.fnc') if p.stem.lower()==font.lower()+'0')
        ap=next(p for p in src.glob('*.btf') if p.stem.lower()==font.lower())
        n,old,s0,l0=fnc(fp.read_bytes());n1,new,s1,l1=fnc((dst/fp.name).read_bytes())
        assert n1==n+1 and len(old)==215 and len(new)==221
        assert not any(s0) and s1[1]==2 and sum(s1)==2
        assert all(old[x]==new[x] for x in old) and all(l0(x)==l1(x) for x in range(32,256))
        a,b=atlas(ap.read_bytes()),atlas((dst/ap.name).read_bytes());assert len(a)==n and len(b)==n1 and a==b[:-1]
        p,q=b[-1][1:3]
        assert b[-1][0][:8]==a[0][0][:8] and b[-1][0][24:p]==a[0][0][24:p] and b[-1][0][p+512:q]==a[0][0][p+512:q]
        rr=[r for r in rows if r['font']==font];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        chars={ord(r['TR']) for r in rr};assert all(l1(c)==32 for c in range(256,512) if c not in chars)
        occupied=set()
        for j,r in enumerate(rr):
            ch=r['TR'];gid=l1(ord(ch));assert gid==247+j and new[gid][2]==0
            pg,x,y,bx,by,px=crop(b,new[gid]);w,h=len(px[0]),len(px)
            _,_,_,obx,oby,opx=crop(a,old[l0(ord(r['base']))])
            trim=int(r['trim']);opx=opx[trim:];oby+=trim
            assert new[gid][0]==old[l0(ord(r['base']))][0] and bx==obx and w==len(opx[0])
            if ch in 'Ğğİ':
                delta=h-len(opx);assert delta>1 and by==(oby-delta)&255 and px[delta:]==opx
                assert any(alpha(v) for z in px[:delta] for v in z)
            elif ch=='ı':
                assert by==oby&255 and px==opx
            else:
                assert by==oby&255 and px[:len(opx)]==opx and any(alpha(v) for z in px[len(opx):] for v in z)
            if r['donor'] and r['donor']!='breve':
                *_,mark=crop(a,old[l0(ord(r['donor']))]);mark=mark[int(r['start']):]
                coords=[(xx,yy) for yy,z in enumerate(mark) for xx,v in enumerate(z) if alpha(v)]
                xmin,xmax=min(x for x,y in coords),max(x for x,y in coords)+1;ymin,ymax=min(y for x,y in coords),max(y for x,y in coords)+1
                mark=tuple(tuple(z[xmin:xmax]) for z in mark[ymin:ymax]);xx=(w-len(mark[0]))//2;yy=0 if ch=='İ' else len(opx)
                assert tuple(tuple(z[xx:xx+len(mark[0])]) for z in px[yy:yy+len(mark)])==mark
            assert pg==n and (x,y)==(int(r['x']),int(r['y']))
            rect={(xx,yy) for xx in range(x,x+w) for yy in range(y,y+h)};assert not occupied&rect;occupied|=rect
            if preview:
                print(font,ch)
                for z in px:print(''.join(' .:+#'[min(4,alpha(v)*5//256)] for v in z))
        im=b[-1][3];assert all(alpha(v)==0 for yy,z in enumerate(im) for xx,v in enumerate(z) if (xx,yy) not in occupied)
        for sub in ('','ModelView') if font in ('fonta','tcktape') else ('',):
            for f in (fp,ap):
                srcp=src/sub/f.name;dstp=dst/sub/f.name;key='/Data/font/'+('/'.join([sub,f.name]) if sub else f.name)
                assert key in fpaths and srcp.stat().st_size==fpaths[key]
                nodes=[node for node in xml.findall('.//file') if node.attrib['disc']==key]
                assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+key
                if sub:assert srcp.read_bytes()==f.read_bytes() and dstp.read_bytes()==(dst/f.name).read_bytes()
                total+=dstp.stat().st_size
            old_gids+=len(old);old_pages+=n;new_count+=6
        print(font,'6 real Unicode glyphs,',n,'old P8 chunks exact')
    print('P8 NATIVE FONT HATA 0 |',new_count,'physical glyphs, 48 unique;',old_gids,'old metrics,',old_pages,'old atlas chunks exact;',total,'B')
    return total
