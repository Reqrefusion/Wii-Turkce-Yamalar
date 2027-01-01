"""SFO font codec: preserve original glyph metadata and GX I4 pages, append Turkish glyphs."""
import struct
from PIL import Image, ImageDraw
PATTERN='ÇĞİÖŞÜçğıöşü'
ACTIVE=('NewRodin_DB_36_ST.sfo','NewRodin_DB_26_ST.sfo','NewRodin_DB_29_MI.sfo','NewRodin_EB_36_MI.sfo','NewRodin_EB_68_ST.sfo')
def decode_i4(data,size):
    assert len(data)==size*size//2
    out=Image.new('L',(size,size));pix=out.load();p=0
    for y in range(0,size,8):
        for x in range(0,size,8):
            for v in range(8):
                for u in range(0,8,2):
                    q=data[p];p+=1;pix[x+u,y+v]=(q>>4)*17;pix[x+u+1,y+v]=(q&15)*17
    return out
def encode_i4(im):
    w,h=im.size;assert w==h and w%8==0
    pix=im.load();out=bytearray()
    for y in range(0,h,8):
        for x in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    out.append(((pix[x+u,y+v]+8)//17<<4)|((pix[x+u+1,y+v]+8)//17))
    return bytes(out)
def parse(data):
    h,c=struct.unpack_from('>BH',data);pos=3+c*12
    glyphs={}
    for i in range(c):
        rec=struct.unpack_from('>HHHBBBBBB',data,3+i*12)
        assert rec[0] not in glyphs
        glyphs[rec[0]]=rec
    assert list(glyphs)==sorted(glyphs)
    num,exp=data[pos:pos+2];pos+=2;size=1<<exp;pages=[]
    for _ in range(num):
        n=struct.unpack_from('>I',data,pos)[0];pos+=4;tpl=data[pos:pos+n];pos+=n
        assert struct.unpack_from('>I',tpl)[0]==0x0020af30
        assert struct.unpack_from('>HHII',tpl,20)==(size,size,0,64)
        assert n==64+size*size//2
        pages.append(tpl)
    assert pos==len(data)
    for k,x,y,pg,w,hg,ox,oy,adv in glyphs.values():
        assert pg<num and x+w<=size and y+hg<=size
    return h,glyphs,exp,pages
def add(data,generated=False):
    h,glyphs,exp,pages=parse(data);size=1<<exp
    orig=[decode_i4(p[64:],size) for p in pages]
    if all(ord(c) in glyphs for c in PATTERN):return data
    assert all(ord(c) in glyphs for c in 'ÇÖÜçöüCGIScgis')
    def crop(ch):
        r=glyphs[ord(ch)];_,x,y,pg,w,hg,ox,oy,adv=r
        return orig[pg].crop((x,y,x+w,y+hg)),r
    def mark(ch):
        im,r=crop(ch)
        return im,r
    def render(c):
        base={'Ğ':'G','İ':'I','Ş':'S','ğ':'g','ı':'i','ş':'s'}[c]
        im,r=crop(base);_,_,_,_,w,hg,ox,oy,adv=r
        if c=='ı':
            # Dot and stem separated by a blank horizontal row.
            blank=[y for y in range(1,hg//2) if not im.crop((0,y,w,y+1)).getbbox()]
            cut=max(blank)+1 if blank else min(range(max(1,hg//5),max(2,hg//2)),key=lambda y:sum(im.crop((0,y,w,y+1)).getdata()))+1
            return im.crop((0,cut,w,hg)),ox,oy-cut,adv
        if c in 'Şş':
            ced,cr=crop('Ç' if c=='Ş' else 'ç')
            top=max(0,cr[7]+hg-oy)
            # Cedilla is below baseline, using original cedilla outline.
            tail=ced.crop((0,top,ced.width,ced.height));bbox=tail.getbbox()
            if bbox is None:
                top=ced.height-max(1,ced.height//4);tail=ced.crop((0,top,ced.width,ced.height));bbox=tail.getbbox()
            tail=tail.crop(bbox);out=Image.new('L',(max(w,tail.width),hg+tail.height))
            out.paste(im,((out.width-w)//2,0));out.paste(tail,((out.width-tail.width)//2,hg))
            return out,ox,oy,adv
        if c=='İ':
            dot,_=crop('i')
            blank=[y for y in range(1,dot.height//2) if not dot.crop((0,y,dot.width,y+1)).getbbox()]
            cut=min(blank) if blank else min(range(max(1,dot.height//5),max(2,dot.height//2)),key=lambda y:sum(dot.crop((0,y,dot.width,y+1)).getdata()))
            d=dot.crop((0,0,dot.width,cut));d=d.crop(d.getbbox())
        else:
            # Breve: draw smooth U arc in scale matching the original font.
            mw=max(4,round(w*.53));mh=max(2,round(hg*.20))
            d=Image.new('L',(mw*4,mh*4));dr=ImageDraw.Draw(d)
            thick=max(4,int(hg*.095*4))
            dr.arc((thick//2,-mh*4, mw*4-thick//2-1,mh*4-1),0,180,fill=255,width=thick)
            d=d.resize((mw,mh),Image.Resampling.LANCZOS)
            if not d.getbbox():raise ValueError('empty breve')
            d=d.crop(d.getbbox())
        gap=max(1,hg//12);out=Image.new('L',(max(w,d.width),hg+d.height+gap))
        out.paste(im,((out.width-w)//2,d.height+gap));out.paste(d,((out.width-d.width)//2,0))
        return out,ox,oy+d.height+gap,adv
    new=Image.new('L',(size,size));x=y=1;row=0;page=len(pages)
    for ch in PATTERN:
        if ord(ch) in glyphs:continue
        if generated:im,ox,oy,adv=render(ch)
        else:
            from font_varliklari import sfo_input
            im,ox,oy,adv=sfo_input(data,ch)
        w,hg=im.size
        if x+w+1>size:x=1;y+=row+1;row=0
        assert y+hg+1<=size and hg<256 and oy<256
        new.paste(im,(x,y))
        glyphs[ord(ch)]=(ord(ch),x,y,page,w,hg,ox,oy,adv)
        x+=w+1;row=max(row,hg)
    pages.append(pages[0][:64]+encode_i4(new))
    result=bytearray(struct.pack('>BH',h,len(glyphs)))
    for k in sorted(glyphs):result+=struct.pack('>HHHBBBBBB',*glyphs[k])
    result+=bytes([len(pages),exp])
    for tpl in pages:result+=struct.pack('>I',len(tpl))+tpl
    result=bytes(result);parse(result);return result
