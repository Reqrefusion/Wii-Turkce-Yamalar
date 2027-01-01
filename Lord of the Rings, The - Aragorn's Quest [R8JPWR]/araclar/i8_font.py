"""Native I8 additive page for Chisel_CN. No conversion of source texels."""
import csv,struct
from pathlib import Path
from font_geometri_denetim import BASE,metrics
ROOT=Path(__file__).resolve().parent.parent
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
def pages(b):
    assert b[:4]==b'FTBG';i=12;out=[]
    for j in range(struct.unpack_from('<I',b,8)[0]):
        l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+l+8];i+=l+8
        w,h=struct.unpack_from('>II',c,40);q=len(c)-w*h
        assert q==128 and c[62:64]==b'8I' and w%8==h%4==0
        raw=c[q:];im=[[raw[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8] for x in range(w)] for y in range(h)]
        out.append((c,w,h,im))
    assert i==len(b);return out
def paste(dst,src,x,y):
    for j,row in enumerate(src):dst[y+j][x:x+len(row)]=row
def build():
    f=(BASE/'Chisel_CN0.fnc').read_bytes();a=(BASE/'Chisel_CN.btf').read_bytes();n,m,rec=metrics(f);pg=pages(a);assert len(pg)==n==4
    def glyph(ch):
        adv,l,k,off,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0];return adv,bx,by,[row[x:x+w] for row in pg[p][3][y:y+h]]
    breve=[[120,0,0,0,120],[230,65,0,65,230],[0,160,245,160,0]]
    w,h=pg[0][1:3];page=[[0]*w for _ in range(h)];oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8]
    assert f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+48+len(oldlayers);occupied=set()
    rows=list(csv.DictReader((ROOT/'ceviri/i8_glifler.csv').open(encoding='utf-8',newline='')));assert [x['TR'] for x in rows]==list('ĞğİıŞş')
    for j,row in enumerate(rows):
        ch,base,donor=row['TR'],row['base'],row['donor'];trim,start,x,y=map(int,(row['trim'],row['start'],row['x'],row['y']))
        adv,bx,by,im=glyph(base);im=im[trim:];by+=trim;gw=len(im[0])
        if donor:
            if donor=='breve':mark=breve
            else:
                mark=glyph(donor)[3][start:];coords=[(xx,yy) for yy,r in enumerate(mark) for xx,v in enumerate(r) if v]
                xmin,xmax=min(x for x,y in coords),max(x for x,y in coords)+1;ymin,ymax=min(y for x,y in coords),max(y for x,y in coords)+1
                mark=[r[xmin:xmax] for r in mark[ymin:ymax]]
            assert len(mark[0])<=gw
            above=ch in 'Ğğİ';delta=len(mark)+1 if above else 0
            out=[[0]*gw for _ in range(len(im)+len(mark)+int(above))]
            paste(out,im,0,delta);paste(out,mark,(gw-len(mark[0]))//2,0 if above else len(im));im=out;by-=delta
        rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+len(im))}
        assert x+gw<=w and y+len(im)<=h and not occupied&rect;occupied|=rect;paste(page,im,x,y)
        off=(new_layerstart+len(layers)-24)//8;newmet+=struct.pack('<IBBH',adv,1,0,off);layers+=struct.pack('<H6B',n,x,y,bx,by&255,gw,len(im))
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    newc=bytearray(pg[0][0][:128]);name=newc[8:40].split(b'\0')[0];assert name.endswith(b'0');newc[8:40]=(name[:-1]+str(n).encode()).ljust(32,b'\0')
    raw=bytearray(w*h)
    for yy,row in enumerate(page):
        for xx,v in enumerate(row):raw[((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8]=v
    newc+=raw;anew=bytearray(a[:12])+b''.join(z[0] for z in pg)+newc;struct.pack_into('<II',anew,4,len(anew)-8,n+1)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    (DST/'Chisel_CN0.fnc').write_bytes(fnew);(DST/'Chisel_CN.btf').write_bytes(anew)
if __name__=='__main__':build()
