"""Actual all-12 Turkish glyphs for nottke2 CMPR-only atlas.
Six Latin1 source mappings are placeholder boxes (same alpha mask as ¸/é/À).
Keep all source 215 metric records, replace only those six placeholder lookup entries.
Native compressed blocks copied losslessly into additive page; no synthesis.
"""
import csv,struct
from pathlib import Path
from font_geometri_denetim import BASE,metrics
ROOT=Path(__file__).resolve().parent.parent;DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
def offset(w,x,y):return ((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def atlas(a):
    assert a[:4]==b'FTBX';n=struct.unpack_from('<I',a,8)[0];i=12;out=[]
    for j in range(n):
        l=struct.unpack_from('<I',a,i+4)[0];c=a[i:i+l+8];i+=l+8;w,h=struct.unpack_from('<II',c,24);assert c[40:44]==b'DXT1' and len(c)==100+w*h//2
        assert c[8:24].split(b'\0')[0]==('nottke2%d'%j).encode();out.append((c,w,h,c[100:]))
    assert i==len(a);return out
def opaque(pg,p,x,y):
    c,w,h,d=pg[p];q=offset(w,x,y);a,b,bits=struct.unpack_from('>HHI',d,q)
    return not(a<=b and (bits>>(30-2*((y%4)*4+x%4)))&3==3)
def build():
    f=(BASE/'nottke20.fnc').read_bytes();a=(BASE/'nottke2.btf').read_bytes();n,m,rec=metrics(f);pg=atlas(a);assert n==len(pg)==6
    def glyph(ch):
        adv,l,k,o,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0];return adv,(p,x,y,bx,by,w,h)
    def mask(ch):
        _,(p,x,y,bx,by,w,h)=glyph(ch);return tuple(tuple(opaque(pg,p,xx,yy) for xx in range(x,x+w)) for yy in range(y,y+h))
    assert all(mask(ch)==mask('¸') for ch in 'ÇçÖöÜüéÀ') and mask('C')!=mask('¸')
    w=h=128;blank=b'\0\0\0\0\xff\xff\xff\xff';data=bytearray(blank*(w*h//16));occupied=set();slot=0
    def fragment(p,x,y,bx,by,gw,gh):
        nonlocal slot
        dx=(slot%6)*20+4+x%4;dy=(slot//6)*20+4+y%4;slot+=1
        assert dx+gw<=w and dy+gh<=h and dx//20==(dx+gw-1)//20 and dy//20==(dy+gh-1)//20
        for yy in range(y//4*4,(y+gh+3)//4*4,4):
            for xx in range(x//4*4,(x+gw+3)//4*4,4):
                tx=dx+xx-x;ty=dy+yy-y;key=(tx//4,ty//4);assert key not in occupied;occupied.add(key)
                c,sw,sh,d=pg[p];so=offset(sw,xx,yy);to=offset(w,tx,ty);data[to:to+8]=d[so:so+8]
        return struct.pack('<H6B',n,dx,dy,bx&255,by&255,gw,gh)
    rows=list(csv.DictReader((ROOT/'ceviri/nottke2_glifler.csv').open(encoding='utf-8',newline='')));assert [r['TR'] for r in rows]==list('ĞğİıŞşÇçÖöÜü')
    oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8];assert f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,258)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+12)
    start=oldend+96+len(oldlayers)
    for row in rows:
        ch,base,mark,mode=row['TR'],row['base'],row['mark'],row['mode'];trim=int(row['start'])
        adv,(p,x,y,bx,by,gw,gh)=glyph(base);off=(start+len(layers)-24)//8;layers+=fragment(p,x,y,bx,by,gw,gh);count=1
        if mark:
            _,(p,x,y,_,_,mw,mh)=glyph(mark);y+=trim;mh-=trim
            coords=[(xx,yy) for yy in range(mh) for xx in range(mw) if opaque(pg,p,x+xx,y+yy)]
            x0=min(xx for xx,yy in coords);x1=max(xx for xx,yy in coords)+1;y0=min(yy for xx,yy in coords);y1=max(yy for xx,yy in coords)+1
            x+=x0;y+=y0;mw=x1-x0;mh=y1-y0;assert mw<=gw
            if mode=='double':
                for mx in (bx+1,bx+gw-mw-1):layers+=fragment(p,x,y,mx,by-mh-1,mw,mh);count+=1
            else:
                my=by+gh if mode=='below' else by-mh-1;layers+=fragment(p,x,y,bx+(gw-mw)//2,my,mw,mh);count+=1
        newmet+=struct.pack('<IBBH',adv,count,0,off)
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):
        cp=ord(row['TR']);gid=247+j
        if cp<256:struct.pack_into('<H',mapdata,260+2*cp,gid)
        else:second[cp&255]=gid
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    c=bytearray(pg[0][0][:100]);c[8:24]=b'nottke26'.ljust(16,b'\0');anew=bytearray(a[:12])+b''.join(z[0] for z in pg)+c+data;struct.pack_into('<II',anew,4,len(anew)-8,7)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    (DST/'nottke20.fnc').write_bytes(fnew);(DST/'nottke2.btf').write_bytes(anew)
if __name__=='__main__':build()
