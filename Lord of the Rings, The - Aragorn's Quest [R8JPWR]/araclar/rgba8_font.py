"""Native additive real Unicode glifs for four verified tiled RGBA8 fonts."""
import csv,struct,collections
from pathlib import Path
from PIL import Image
from font_geometri_denetim import BASE,metrics
from csans_font import encode
ROOT=Path(__file__).resolve().parent.parent
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
FONTS=('Carla_Thin','Leo','vsmall','valhallas','valhallabig')

def unpack_atlas(b):
    wide=b[:4]==b'FTBG';assert wide or b[:4]==b'FTBX'
    n=struct.unpack_from('<I',b,8)[0];i=12;out=[]
    for j in range(n):
        l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+l+8];i+=l+8
        name_len=32 if wide else 16
        endian='>' if wide else '<'
        w,h=struct.unpack_from(endian+'II',c,8+name_len)
        q=len(c)-w*h*4
        # Source headers independently encode actual length: FTBG PIM may have 24-byte padding.
        assert q in (100,128,152) and b'PIM' in c[:q]
        raw=c[q:];im=Image.new('RGBA',(w,h))
        for y in range(h):
            for x in range(w):
                p=((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2
                a,r=raw[p:p+2];g,bb=raw[p+32:p+34];im.putpixel((x,y),(r,g,bb,a))
        assert encode(im)==raw
        out.append((c,im,q,name_len))
    assert i==len(b)
    return out

def build_font(font,rows):
    fp=next(p for p in BASE.glob('*.fnc') if p.stem.lower()==font.lower()+'0')
    ap=next(p for p in BASE.glob('*.btf') if p.stem.lower()==font.lower())
    f,a=fp.read_bytes(),ap.read_bytes();n,m,rec=metrics(f);pages=unpack_atlas(a);assert len(pages)==n
    def glyph(ch):
        adv,l,k,off,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0];return adv,bx,by,pages[p][1].crop((x,y,x+w,y+h))
    # The dominant fully visible color in G provides the correct native ink (Carla is brown).
    rgb=collections.Counter(p[:3] for p in glyph('G')[3].getdata() if p[3]>200).most_common(1)[0][0]
    breve=Image.new('RGBA',(5,3));alpha=((120,0,0,0,120),(230,65,0,65,230),(0,160,245,160,0))
    for yy,ar in enumerate(alpha):
        for xx,v in enumerate(ar):breve.putpixel((xx,yy),rgb+(v,))
    if font=='valhallabig':
        # Preserve source bronze hue and dark border, using the original source RGB values.
        mark=Image.new('RGBA',(7,4)); outline=(48,16,5); ink=(140,106,41)
        for yy,row in enumerate(((0,160,0,0,0,160,0),(160,255,150,0,150,255,160),(0,180,255,255,255,180,0),(0,0,160,180,160,0,0))):
            for xx,v in enumerate(row):mark.putpixel((xx,yy),(ink if v==255 else outline)+(v,))
        breve=mark.resize((14,8),Image.Resampling.NEAREST)
    page=Image.new('RGBA',pages[0][1].size);oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8]
    assert f[tail-8:tail]==bytes(8) and len(oldlayers)%8==0
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+48+len(oldlayers)
    for j,row in enumerate(rows):
        ch,base,donor=row['TR'],row['base'],row['donor'];trim,start,x,y=map(int,(row['trim'],row['start'],row['x'],row['y']))
        adv,bx,by,im=glyph(base)
        if trim:im=im.crop((0,trim,im.width,im.height));by+=trim
        if donor:
            if donor=='breve':mark=breve
            else:
                mark=glyph(donor)[3];mark=mark.crop((0,start,mark.width,mark.height));box=mark.getchannel('A').getbbox();assert box;mark=mark.crop(box)
            assert mark.width<=im.width
            above=ch in 'Ğğİ';delta=mark.height+1 if above else 0
            out=Image.new('RGBA',(im.width,im.height+mark.height+int(above)))
            out.paste(im,(0,delta));out.paste(mark,((im.width-mark.width)//2,0 if above else im.height))
            im=out;by-=delta
        assert x+im.width<=page.width and y+im.height<=page.height and not page.crop((x,y,x+im.width,y+im.height)).getbbox()
        page.paste(im,(x,y));off=(new_layerstart+len(layers)-24)//8
        newmet+=struct.pack('<IBBH',adv,1,0,off);layers+=struct.pack('<H6B',n,x,y,bx,by&255,im.width,im.height)
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    c,_,q,nl=pages[0];newc=bytearray(c[:q]);name=c[8:8+nl].split(b'\0')[0];assert name.endswith(b'0');name=name[:-1]+str(n).encode();newc[8:8+nl]=name.ljust(nl,b'\0');newc+=encode(page)
    anew=bytearray(a[:12])+b''.join(z[0] for z in pages)+newc;struct.pack_into('<II',anew,4,len(anew)-8,n+1)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    (DST/fp.name).write_bytes(fnew);(DST/ap.name).write_bytes(anew)
def build():
    rows=list(csv.DictReader((ROOT/'ceviri/rgba8_glifler.csv').open(encoding='utf-8',newline='')))
    assert len(rows)==30
    for font in FONTS:
        group=[r for r in rows if r['font']==font];assert [r['TR'] for r in group]==list('ĞğİıŞş');build_font(font,group)
if __name__=='__main__':build()
