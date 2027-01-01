"""Magma 0x8f bitmap font: glyph records, 16-bit paged cmap and DDS DXT3 pages.
Primary font contains controller icons at Unicode Turkish codepoints. Do not
replace them: render six Turkish letters through reserved private-use aliases.
"""
from __future__ import annotations
import struct as S, io, math
from PIL import Image,ImageDraw
FORMAT='<Hbbbbbffff'; GS=S.calcsize(FORMAT)
ALIASES=dict(zip('ĞğİıŞş',map(chr,range(0xe000,0xe006))))
FONTS={0xf4544db5:(0xa094b6f6,0x9df49f46,0xda54e596),0x9c3a56e2:(0xdf0bdce7,0xe26bf557),0xc820c1ac:(0xdf9aec91,)}
NUMERIC=(0x445576e5,0xf340824e)
TR='ÇçĞğİıÖöŞşÜü'
def parse_font(b):
    assert b.startswith(b'Magma Font\0\x8f\x00\xcd\xab')
    q=83+S.unpack_from('<I',b,79)[0]; count=S.unpack_from('<H',b,q+10)[0]; pos=q+12
    glyphs=[S.unpack_from(FORMAT,b,pos+i*GS) for i in range(count)]; cur=pos+count*GS; maps={}
    for page in range(256):
        flag=b[cur];cur+=1;assert flag in (0,1)
        if flag: maps[page]=list(S.unpack_from('<256H',b,cur));cur+=512
    tail=b[cur:];n=tail[8]; dims=[S.unpack_from('<HH',tail,9+4*i) for i in range(n)]; assert tail[9+4*n:9+4*n+4]==b'DXT3'
    for i,g in enumerate(glyphs):assert maps[g[0]>>8][g[0]&255]==i or i==0
    return q,pos,glyphs,maps,tail,dims

def parse_dds(b):
    assert b.startswith(b'DDS ') and b[84:88]==b'DXT3'
    h,w=S.unpack_from('<II',b,12);assert len(b)==128+w*h
    im=Image.open(io.BytesIO(b)).convert('RGBA').getchannel('A');assert im.size==(w,h)
    return im

def crop_alpha(g,imgs):
    page=int(g[6]); im=imgs[page]; w,h=im.size
    u,v,U,V=(f-page for f in g[6:]); box=(math.floor(u*w), math.floor(v*h),math.ceil(U*w),math.ceil(V*h))
    tile=im.crop(box); assert tile.width==g[1]+2 and tile.height==g[2]+2,(g,box,tile.size)
    return tile.crop((1,1,tile.width-1,tile.height-1))

def letter_image(c,rows,imgs,uppercase=False):
    base={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}[c]
    if uppercase:base=base.upper()
    g=rows[ord(base)]; im=crop_alpha(g,imgs);w,h=im.size; top=g[4]
    if c=='ı':
        if uppercase:return im,g[3],top,g[5]
        # Remove only disconnected dot; source i has one blank row run.
        occupied=[bool(im.crop((0,y,w,y+1)).getbbox()) for y in range(h)];sep=next(i for i,v in enumerate(occupied) if not v and any(occupied[:i]) and any(occupied[i+1:]));start=next(i for i in range(sep,h) if occupied[i]);return im.crop((0,start,w,h)),g[3],top-start,g[5]
    if c in 'Ğğİ':
        ah=max(3,round(h*.23)); pad=1; canvas=Image.new('L',(w,h+ah+pad));canvas.paste(im,(0,ah+pad));draw=ImageDraw.Draw(canvas)
        if c=='İ':
            dot=max(1,min(w-1,round(h*.10)));left=(w-dot)//2;draw.rectangle((left,0,left+dot-1,dot-1),fill=255)
        else:
            aw=max(3,min(w,round(w*.65)));left=(w-aw)//2;draw.arc((left,-ah//2,left+aw-1,ah-1),0,180,fill=255,width=max(1,round(h*.075)))
        return canvas,g[3],top+ah+pad,g[5]
    # Use the native C cedilla as style-matched tail, not a foreign font.
    cc='Ç' if c=='Ş' or uppercase else 'ç'; cg=rows[ord(cc)]; ci=crop_alpha(cg,imgs); tailh=max(2,cg[2]-cg[4]);tail=ci.crop((0,max(0,ci.height-tailh),ci.width,ci.height));box=tail.getbbox();assert box;tail=tail.crop(box)
    out=Image.new('L',(w,h+tail.height));out.paste(im);out.paste(tail,((w-tail.width)//2,h));return out,g[3],top,g[5]

def dxt3_append(src,alpha):
    im=parse_dds(src);w,h=im.size;assert alpha.size==(w,h) and h*2<=1024; head=bytearray(src[:128]);S.pack_into('<I',head,12,h*2)
    if S.unpack_from('<I',head,20)[0]==w*h:S.pack_into('<I',head,20,w*h*2)
    data=bytearray(src[128:]);pix=alpha.load()
    for y in range(0,h,4):
        for x in range(0,w,4):
            word=0
            for k in range(16):word|=round(pix[x+k%4,y+k//4]/17)<<(k*4)
            data+=S.pack('<QHHI',word,0xffff,0xffff,0)
    return bytes(head+data)

def patch_font(h,resources):
    b=resources[h];q,pos,old,maps,tail,dims=parse_font(b); ds=FONTS[h];imgs=[parse_dds(resources[x]) for x in ds];assert [im.size for im in imgs]==dims; rows={g[0]:g for g in old}; target=len(ds)-1; w,H=imgs[target].size;canvas=Image.new('L',(w,H));gnew=[]
    # Reserve bottom half of last atlas; keep every original DDS block intact.
    x=y=2;rowheight=0; uppercase=h==0xc820c1ac
    for c in TR:
        code=ord(ALIASES.get(c,c)); assert code not in rows or c not in ALIASES
        if code in rows:continue
        import font_assets as E
        if E.saved():
            im,bearing,top,advance=E.get(h,c,resources,rows,imgs)
        elif c in ALIASES:
            im,bearing,top,advance=letter_image(c,rows,imgs,uppercase)
        else:
            # Native uppercase-only title typeface: lowercase has same visual style.
            g=rows[ord(c.upper())]; im=crop_alpha(g,imgs);bearing,top,advance=g[3:6]
        iw,ih=im.size;assert iw+4<=w and ih+4<=H
        if x+iw+2>w:x=2;y+=rowheight+2;rowheight=0
        assert y+ih+2<=H;canvas.paste(im,(x,y));u=(x-.5)/w;v=(H+y-.5)/(2*H);U=(x+iw+.5)/w;V=(H+y+ih+.5)/(2*H)
        gnew.append((code,iw,ih,bearing,top,advance,target+u,target+v,target+U,target+V));x+=iw+3;rowheight=max(rowheight,ih+2)
    # Existing records on expanded page retain same pixel location and metrics.
    keep=[]
    for g in old:
        if int(g[6])==target:g=g[:7]+(target+(g[7]-target)/2,g[8],target+(g[9]-target)/2)
        keep.append(g)
    allg=keep+gnew
    for i,g in enumerate(gnew,len(keep)):
        page=g[0]>>8; m=maps.setdefault(page,[0]*256);assert m[g[0]&255]==0;m[g[0]&255]=i
    # Native alias map is common to all three text fonts. Original glyphs retained.
    header=bytearray(b[:pos]);S.pack_into('<H',header,q+10,len(allg));lut=bytearray()
    for page in range(256):
        if page in maps:lut+=b'\1'+S.pack('<256H',*maps[page])
        else:lut+=b'\0'
    tail=bytearray(tail);S.pack_into('<HH',tail,9+4*target,w,H*2)
    font=bytes(header)+b''.join(S.pack(FORMAT,*g) for g in allg)+lut+tail
    texture=dxt3_append(resources[ds[target]],canvas)
    return {h:font,ds[target]:texture}

def patch_all(resources):
    updates={}
    for h in FONTS:updates.update(patch_font(h,resources))
    return updates

def validate_font(original,patched):
    checks=0
    for h,ds in FONTS.items():
        _,_,old,om,_,dims=parse_font(original[h]);_,_,new,nm,_,ndims=parse_font(patched[h]);oi=[parse_dds(original[x]) for x in ds];ni=[parse_dds(patched[x]) for x in ds];target=len(ds)-1
        assert dims[:-1]==ndims[:-1] and ndims[-1]==(dims[-1][0],dims[-1][1]*2)
        for code in (g[0] for g in old):assert om[code>>8][code&255]==nm[code>>8][code&255]
        assert all(a[:6]==b[:6] and crop_alpha(a,oi).tobytes()==crop_alpha(b,ni).tobytes() for a,b in zip(old,new))
        assert original[ds[target]][128:]==patched[ds[target]][128:128+len(original[ds[target]])-128]
        for c in TR:
            code=ord(ALIASES.get(c,c));g=new[nm[code>>8][code&255]];assert g[0]==code and crop_alpha(g,ni).getbbox();checks+=1
        for x in ds[:-1]: assert patched[x]==original[x]
    for h in NUMERIC:assert patched[h]==original[h]
    return checks
