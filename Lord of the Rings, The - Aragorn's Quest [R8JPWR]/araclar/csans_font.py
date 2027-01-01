"""Add genuine Turkish Unicode page to the proven csans native font."""
from pathlib import Path
import struct, csv
from PIL import Image
from font_geometri_denetim import BASE, metrics
ROOT=Path(__file__).resolve().parent.parent
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'

def chunks(b):
    assert b[:4]==b'FTBX'
    i=12; out=[]
    for _ in range(struct.unpack_from('<I',b,8)[0]):
        l=struct.unpack_from('<I',b,i+4)[0]
        out.append(b[i:i+l+8]); i+=l+8
    assert i==len(b)
    return out

def native(c):
    w,h=struct.unpack_from('<II',c,24)
    q=c.index(b' PIM')+8
    assert len(c)-q==4*w*h and w%4==h%4==0
    raw=c[q:]; im=Image.new('RGBA',(w,h))
    for y in range(h):
        for x in range(w):
            p=((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2
            a,r=raw[p:p+2]; g,b=raw[p+32:p+34]
            im.putpixel((x,y),(r,g,b,a))
    return im,q
def encode(im):
    w,h=im.size; out=bytearray(4*w*h)
    for y in range(h):
        for x in range(w):
            p=((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2
            r,g,b,a=im.getpixel((x,y));out[p:p+2]=bytes((a,r));out[p+32:p+34]=bytes((g,b))
    return out

def build():
    f=(BASE/'csans0.fnc').read_bytes(); a=(BASE/'csans.btf').read_bytes()
    n,m,rec=metrics(f); cc=chunks(a); assert len(cc)==n==5
    images=[native(c)[0] for c in cc]; assert encode(images[0])==cc[0][native(cc[0])[1]:]
    def glyph(ch):
        adv,l,k,off,rr=rec[m[ord(ch)]];assert l==1
        p,x,y,bx,by,w,h=rr[0]
        return adv,bx,by,images[p].crop((x,y,x+w,y+h))
    def add_above(im,mark):
        w,h=im.size; mw,mh=mark.size
        dst=Image.new('RGBA',(w,h+mh+1))
        dst.paste(im,(0,mh+1));dst.paste(mark,((w-mw)//2,0))
        return dst,mh+1
    # The actual csans i-dot and C/c cedillas come from source native pixels.
    dot=glyph('i')[3].crop((0,1,3,3))
    assert dot.getbbox()
    # A small curved breve, rendered to the same white alpha style as csans.
    breve=Image.new('RGBA',(5,3)); alpha=((160,0,0,0,160),(240,95,0,95,240),(0,185,255,185,0))
    for y,row in enumerate(alpha):
        for x,v in enumerate(row):breve.putpixel((x,y),(255,255,255,v))
    generated={}
    for tr,base in [('Ğ','G'),('ğ','g'),('İ','I')]:
        adv,bx,by,im=glyph(base); out,d=add_above(im,dot if tr=='İ' else breve)
        generated[tr]=(adv,bx,by-d,out)
    adv,bx,by,im=glyph('i');generated['ı']=(adv,bx,by+4,im.crop((0,4,im.width,im.height)))
    for tr,base,donor,top in [('Ş','S','Ç',13),('ş','s','ç',9)]:
        adv,bx,by,im=glyph(base); c=glyph(donor)[3]; accent=c.crop((0,top,c.width,c.height))
        box=accent.getchannel('A').getbbox();assert box;accent=accent.crop(box)
        out=Image.new('RGBA',(im.width,im.height+accent.height))
        out.paste(im,(0,0));out.paste(accent,((im.width-accent.width)//2,im.height))
        generated[tr]=(adv,bx,by,out)
    rows=list(csv.DictReader((ROOT/'ceviri/csans_glifler.csv').open(encoding='utf-8',newline='')))
    assert [r['TR'] for r in rows]==list('ĞğİıŞş')
    page=Image.new('RGBA',images[0].size)
    oldend=16+215*8; tail=len(f)-0x304; oldlayers=f[oldend:tail-8]
    assert len(oldlayers)%8==0 and f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]); newmet=bytearray(); layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+6*8+len(oldlayers)
    for j,row in enumerate(rows):
        ch=row['TR'];x,y=int(row['x']),int(row['y']);adv,bx,by,im=generated[ch]
        assert 0<=bx<=255 and -128<=by<=127 and x+im.width<=page.width and y+im.height<=page.height
        assert not page.crop((x,y,x+im.width,y+im.height)).getbbox()
        page.paste(im,(x,y));off=(new_layerstart+len(layers)-24)//8
        newmet+=struct.pack('<IBBH',adv,1,0,off)
        layers+=struct.pack('<H6B',n,x,y,bx,by&255,im.width,im.height)
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104])
    mapdata[5]=2
    # Unmapped U+01xx use normal space glyph; old Latin page is completely untouched.
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    p0,q=native(cc[0]);newc=bytearray(cc[0][:q]);newc[8:24]=b'csans5'+bytes(10)
    newc+=encode(page)
    anew=bytearray(a[:12])+b''.join(cc)+newc;struct.pack_into('<II',anew,4,len(anew)-8,n+1)
    from font_work import apply
    fnew,anew=apply(f,a,fnew,anew)
    DST.mkdir(parents=True,exist_ok=True);(DST/'csans0.fnc').write_bytes(fnew);(DST/'csans.btf').write_bytes(anew)
if __name__=='__main__':build()
