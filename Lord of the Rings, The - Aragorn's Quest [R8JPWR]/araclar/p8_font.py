"""Add real Unicode glyphs to RGB5A3 P8 font atlases. Source pixels retain original raw 16-bit color words."""
import csv,struct
from pathlib import Path
from font_geometri_denetim import BASE,metrics
ROOT=Path(__file__).resolve().parent.parent
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
FONTS=('fonta','tcktape','Nottke','fontb','NottkeL','NottkeO','KomikaDT','BSTWARS')
def alpha(v):return 255 if v&0x8000 else ((v>>12)&7)*255//7
def unpack(b):
    assert b[:4]==b'FTBX';i=12;result=[]
    for k in range(struct.unpack_from('<I',b,8)[0]):
        l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+l+8];i+=l+8
        w,h=struct.unpack_from('<II',c,24);p=c.index(b'LAP')+7;q=c.index(b'PIM')+7
        assert c[40:44]==b'P8\0\0' and q+4*w*h!=len(c)
        assert q+w*h==len(c) and p+512+8==q and w%8==h%4==0
        pal=struct.unpack_from('>256H',c,p);raw=c[q:]
        pixels=[[pal[raw[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8]] for x in range(w)] for y in range(h)]
        result.append((c,p,q,w,h,pixels))
    assert i==len(b);return result
def paste(dst,src,x,y):
    for j,row in enumerate(src):dst[y+j][x:x+len(row)]=row
def build_font(font,rows):
    fp=next(p for p in BASE.glob('*.fnc') if p.stem.lower()==font.lower()+'0')
    ap=next(p for p in BASE.glob('*.btf') if p.stem.lower()==font.lower())
    f,a=fp.read_bytes(),ap.read_bytes();n,m,rec=metrics(f);pg=unpack(a);assert len(pg)==n
    def glyph(ch):
        adv,l,k,off,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0];return adv,bx,by,[row[x:x+w] for row in pg[p][5][y:y+h]]
    # White-source palette with true RGB5A3 words. Use only original 3-bit alpha levels.
    empty=0 if font in ('Nottke','NottkeL','NottkeO','KomikaDT') else 0x0fff
    breve=[[0x3fff,empty,empty,empty,0x3fff],[0x6fff,0x1fff,empty,0x1fff,0x6fff],[empty,0x4fff,0x6fff,0x4fff,empty]]
    if font=='BSTWARS':
        # Source glyph dominant opaque native gold hue; match its RGB4 components.
        from collections import Counter
        opaque=Counter(v&0xfff for row in glyph('G')[3] for v in row if alpha(v)>220 and not v&0x8000)
        ink=opaque.most_common(1)[0][0]
        breve=[[((v&0x7000)|ink) if alpha(v) else empty for v in row] for row in breve]
    if font in ('fontb','BSTWARS'):
        breve=[[v for v in row for _ in range(2)] for row in breve for _ in range(2)]
    if font in ('NottkeO','KomikaDT'):
        # Outline fonts use native black edge and white interior.
        breve=[[0x4222,empty,empty,empty,0x4222], [0x7222,0xffff,empty,0xffff,0x7222], [0x4222,0xffff,0xffff,0xffff,0x4222], [empty,0x4222,0x7222,0x4222,empty]]
    w,h=pg[0][3:5];page=[[empty]*w for _ in range(h)];oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8]
    assert f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+48+len(oldlayers);occupied=set()
    for j,row in enumerate(rows):
        ch,base,donor=row['TR'],row['base'],row['donor'];trim,start,x,y=map(int,(row['trim'],row['start'],row['x'],row['y']))
        adv,bx,by,im=glyph(base);im=im[trim:];by+=trim;gw=len(im[0])
        if donor:
            if donor=='breve':mark=breve
            else:
                mark=glyph(donor)[3][start:];coords=[(xx,yy) for yy,r in enumerate(mark) for xx,v in enumerate(r) if alpha(v)]
                xmin,xmax=min(x for x,y in coords),max(x for x,y in coords)+1;ymin,ymax=min(y for x,y in coords),max(y for x,y in coords)+1
                mark=[r[xmin:xmax] for r in mark[ymin:ymax]]
            assert len(mark[0])<=gw
            above=ch in 'Ğğİ';delta=len(mark)+1 if above else 0
            out=[[empty]*gw for _ in range(len(im)+len(mark)+int(above))]
            paste(out,im,0,delta);paste(out,mark,(gw-len(mark[0]))//2,0 if above else len(im));im=out;by-=delta
        rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+len(im))}
        assert x+gw<=w and y+len(im)<=h and not occupied&rect;occupied|=rect;paste(page,im,x,y)
        off=(new_layerstart+len(layers)-24)//8;newmet+=struct.pack('<IBBH',adv,1,0,off);layers+=struct.pack('<H6B',n,x,y,bx,by&255,gw,len(im))
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    c,p,q,w,h,_=pg[0];newc=bytearray(c[:q]);name=c[8:24].split(b'\0')[0];assert name.endswith(b'0');name=name[:-1]+str(n).encode();newc[8:24]=name.ljust(16,b'\0')
    colors=[empty]+sorted({v for row in page for v in row}-{empty});assert len(colors)<=256
    lookup={v:k for k,v in enumerate(colors)};newc[p:p+512]=struct.pack('>256H',*(colors+[empty]*(256-len(colors))))
    raw=bytearray(w*h)
    for yy,row in enumerate(page):
        for xx,v in enumerate(row):raw[((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8]=lookup[v]
    newc+=raw
    anew=bytearray(a[:12])+b''.join(z[0] for z in pg)+newc;struct.pack_into('<II',anew,4,len(anew)-8,n+1)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    (DST/fp.name).write_bytes(fnew);(DST/ap.name).write_bytes(anew)
    if font in ('fonta','tcktape'):
        assert (BASE/'ModelView'/fp.name).read_bytes()==f and (BASE/'ModelView'/ap.name).read_bytes()==a
        mv=DST/'ModelView';mv.mkdir(exist_ok=True);(mv/fp.name).write_bytes(fnew);(mv/ap.name).write_bytes(anew)
def build():
    rows=list(csv.DictReader((ROOT/'ceviri/p8_glifler.csv').open(encoding='utf-8',newline='')))
    assert len(rows)==48
    for font in FONTS:
        rr=[r for r in rows if r['font']==font];assert [r['TR'] for r in rr]==list('ĞğİıŞş');build_font(font,rr)
if __name__=='__main__':build()
