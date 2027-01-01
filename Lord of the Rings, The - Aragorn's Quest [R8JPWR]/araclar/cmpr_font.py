"""Add true Unicode glyphs using exact native source CMPR blocks and I4 alpha crops.
Multi-layer FNC glyph rendering loop: source DOL 0x8045c1b8..0x8045c1d4.
No color compression or palette reconstruction; each fragment keeps original encoded blocks.
"""
import csv,struct,re
from pathlib import Path
from font_geometri_denetim import BASE,metrics
ROOT=Path(__file__).resolve().parent.parent
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
FONTS=('subtitles','Techno_HB','Chisel_CN_L','Chisel_CN_O','valhallabold','Debugging','valhalla')
def chunks(a):
    assert a[:4]==b'FTBG';i=12;out=[];pages={}
    for j in range(struct.unpack_from('<I',a,8)[0]):
        l=struct.unpack_from('<I',a,i+4)[0];c=a[i:i+l+8];i+=l+8;out.append(c)
        name=c[8:40].split(b'\0')[0].decode();mt=re.search(r'(\d+)(_alpha)?$',name);assert mt
        idx=int(mt[1]);alpha=bool(mt[2]);w,h=struct.unpack_from('>II',c,40)
        assert len(c)==152+(w*h if alpha and c[62:64]==b'8I' else w*h//2) and w%8==h%8==0
        assert c[62:64] in (b'4I',b'8I') if alpha else c[60:64]==b'1TXD'
        pages[idx,alpha]=(c,w,h,c[152:])
    assert i==len(a);return out,pages
def blockoff(w,x,y):
    return ((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def alphaoff(w,x,y):
    return ((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
def getalpha(w,d,x,y,bpp=4):
    if bpp==8:return d[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8]
    return (d[alphaoff(w,x,y)]>>(4 if x%2==0 else 0))&15
def setalpha(w,d,x,y,v,bpp=4):
    if bpp==8:
        d[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8]=v;return
    q=alphaoff(w,x,y);shift=4 if x%2==0 else 0;d[q]=(d[q]&~(15<<shift))|(v<<shift)
def signed(v):return v if v<128 else v-256
def build_font(font,rows):
    fp=BASE/(font+'0.fnc');ap=BASE/(font+'.btf');f,a=fp.read_bytes(),ap.read_bytes();n,m,rec=metrics(f);cc,pg=chunks(a)
    actual=len(pg)//2;assert {(k,a) for k in range(actual) for a in (False,True)}==set(pg)
    assert actual==n or (font=='Debugging' and actual==6 and n==7 and max(z[0] for v in rec.values() for z in v[4])==5)
    newpage=actual;newcount=max(n,actual+1);bpp=8 if pg[0,True][0][62:64]==b'8I' else 4
    def glyph(ch,trim=0):
        adv,l,k,off,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0];assert trim<h
        return adv,(p,x,y+trim,signed(bx),signed(by)+trim,w,h-trim)
    def mark(ch,start):
        _,(p,x,y,bx,by,w,h)=glyph(ch,start);d=pg[p,True];coords=[(xx,yy) for yy in range(h) for xx in range(w) if getalpha(d[1],d[3],x+xx,y+yy,bpp)]
        x0=min(xx for xx,yy in coords);x1=max(xx for xx,yy in coords)+1;y0=min(yy for xx,yy in coords);y1=max(yy for xx,yy in coords)+1
        return p,x+x0,y+y0,x1-x0,y1-y0
    w,h=pg[0,False][1:3]; cell=32 if w==128 else 48; columns=w//cell;col=bytearray(w*h//2);alpha=bytearray(w*h if bpp==8 else w*h//2);occupied=set();slot=0
    def fragment(p,x,y,bx,by,gw,gh):
        nonlocal slot
        # Preserve source 4x4 block alignment. Each fragment owns its complete destination blocks.
        dx=(slot%columns)*cell+4+(x%4);dy=(slot//columns)*cell+4+(y%4);slot+=1
        assert dx+gw<=w and dy+gh<=h and gxok(dx,dy,gw,gh)
        for yy in range(y//4*4,(y+gh+3)//4*4,4):
            for xx in range(x//4*4,(x+gw+3)//4*4,4):
                tx=dx+xx-x;ty=dy+yy-y;key=(tx//4,ty//4);assert key not in occupied;occupied.add(key)
                d=pg[p,False];so=blockoff(d[1],xx,yy);to=blockoff(w,tx,ty);col[to:to+8]=d[3][so:so+8]
        d=pg[p,True]
        for yy in range(gh):
            for xx in range(gw):setalpha(w,alpha,dx+xx,dy+yy,getalpha(d[1],d[3],x+xx,y+yy,bpp),bpp)
        return struct.pack('<H6B',newpage,dx,dy,bx&255,by&255,gw,gh)
    def gxok(dx,dy,gw,gh):return (dx//cell)==((dx+gw-1)//cell) and (dy//cell)==((dy+gh-1)//cell)
    oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8];assert f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,newcount);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    newstart=oldend+48+len(oldlayers)
    for row in rows:
        ch,base,donor=row['TR'],row['base'],row['donor'];trim,start=map(int,(row['trim'],row['start']))
        adv,(p,x,y,bx,by,gw,gh)=glyph(base,trim);off=(newstart+len(layers)-24)//8
        layers+=fragment(p,x,y,bx,by,gw,gh);count=1
        if donor:
            p,x,y,mw,mh=mark(donor,start);assert mw<=gw+2
            mx=bx+(gw-mw)//2;gap=int(row['gap']);my=by-mh-gap if ch in 'Ğğİ' else by+gh+gap
            layers+=fragment(p,x,y,mx,my,mw,mh);count=2
        newmet+=struct.pack('<IBBH',adv,count,0,off)
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    new=[]
    for isalpha,payload in [(False,col),(True,alpha)]:
        c,sw,sh,_=pg[0,isalpha];assert (sw,sh)==(w,h)
        suffix=b'_alpha' if isalpha else b'';name=c[8:40].split(b'\0')[0];assert name.endswith(b'0'+suffix)
        name=name[:len(name)-len(suffix)-1]+str(newpage).encode()+suffix
        hdr=bytearray(c[:152]);hdr[8:40]=name.ljust(32,b'\0');new.append(bytes(hdr)+payload)
    anew=bytearray(a[:12])+b''.join(cc)+b''.join(new);struct.pack_into('<II',anew,4,len(anew)-8,len(cc)+2)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    (DST/fp.name).write_bytes(fnew);(DST/ap.name).write_bytes(anew)
def build():
    rows=list(csv.DictReader((ROOT/'ceviri/cmpr_glifler.csv').open(encoding='utf-8',newline='')));assert len(rows)==42
    for font in FONTS:
        rr=[r for r in rows if r['font']==font];assert [r['TR'] for r in rr]==list('ĞğİıŞş');build_font(font,rr)
if __name__=='__main__':build()
