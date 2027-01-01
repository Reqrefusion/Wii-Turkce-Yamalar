"""Native text-only CMPR color + I4 alpha label textures. Fixed descriptor and payload sizes."""
import csv,hashlib,os,struct
from PIL import Image,ImageDraw,ImageFont,ImageChops
from font_native import ptex,i4_decode,i4_encode,cmpr_encode
from dirt_codec import ROOT,chunks
FONT=os.path.join(os.environ['WINDIR'],'Fonts','ROCKEB.TTF')
def rows(name):
    return [r for r in csv.DictReader((ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig',newline='')) if r['file']==name]
def render(old,w,h,pw,ph,tr):
    orig=old.crop((0,0,w,h)).getbbox();assert orig
    x0,y0,x1,y1=orig;oh=y1-y0;depth=max(2,min(7,round(oh*.10)))
    font=ImageFont.truetype(FONT,120)
    # Rockwell Extra Bold lacks five Turkish codepoints. Compose the genuine
    # native face from its I/G/S glyph and the existing cedilla donor.
    bases={'Ğ':'G','ğ':'g','İ':'I','Ş':'S','ş':'s'}
    base=''.join(bases.get(c,c) for c in tr);baseline=170
    mask=Image.new('L',(round(font.getlength(base))+24,220));d=ImageDraw.Draw(mask)
    d.text((10,baseline),base,font=font,fill=255,anchor='ls')
    for j,c in enumerate(tr):
        if c not in bases:continue
        letter=bases[c]
        start=10+font.getlength(base[:j+1])-font.getlength(letter)
        # Center the mark on the glyph rather than on surrounding kerning.
        a,top,b,bottom=font.getbbox(letter,anchor='ls')
        cx=round(start+(a+b)/2)
        if c=='İ':
            y=baseline+top-18;d.ellipse((cx-7,y,cx+7,y+13),fill=255)
        elif c in 'Şş':
            donor='Ç' if c=='Ş' else 'ç'
            dm=Image.new('L',(200,220));ImageDraw.Draw(dm).text((10,baseline),donor,font=font,fill=255,anchor='ls')
            body=font.getbbox('C' if c=='Ş' else 'c',anchor='ls')[3]
            tail=dm.crop((0,baseline+body,200,220));bb=tail.getbbox();assert bb
            tail=tail.crop(bb);mask.paste(tail,(cx-tail.width//2,baseline+bottom),tail)
        else:
            y=baseline+top-26;d.arc((cx-19,y,cx+19,y+22),0,180,fill=255,width=8)
    mask=mask.crop(mask.getbbox())
    ht=max(1,oh-depth-1);wt=round(mask.width*ht/mask.height);wt=min(w-depth-2,max(1,wt))
    mask=mask.resize((wt,ht),Image.Resampling.LANCZOS)
    # Align text inside the original centered label anchor; longer Turkish words may use blank margins.
    cx=(x0+x1)//2;xx=max(depth,min(w-wt-1,cx-wt//2));yy=max(0,min(h-ht-depth,y0))
    face=Image.new('L',(pw,ph));face.paste(mask,(xx,yy))
    shade=Image.new('L',(pw,ph))
    for z in range(1,depth+1):
        layer=Image.new('L',(pw,ph));layer.paste(mask,(xx-z,yy+z));shade=ImageChops.lighter(shade,layer)
    alpha=ImageChops.lighter(face,shade)
    # Straight luminance, not premultiplied; separate native alpha plane contains the antialiasing.
    color=Image.new('L',(pw,ph));pc=color.load();pa=face.load();ps=shade.load()
    for y in range(yy,min(h,yy+ht+depth)):
        for x in range(max(0,xx-depth),min(w,xx+wt)):
            a=pa[x,y];s=ps[x,y]
            if a or s:
                v=212+round(15*(1-(y-yy)/max(1,ht)))
                pc[x,y]=v if a>=s else round((v*a+122*(s-a))/s)
    # Logical texture excludes any pad rows; retain original padding style by extending edge alpha.
    return color,alpha

def patch_ptex(name,b):
    rs=rows(name)
    if not rs:return b
    # Common UI uses mixed native formats; parse only explicitly selected CMPR+I4 descriptors.
    wanted={int(r['hash'],16) for r in rs};tx={};out=bytearray(b)
    for i in range(struct.unpack_from('>I',b,8)[0]):
        off=12+32*i;d=struct.unpack_from('>II4H4I',b,off);key,fmt,w,h,pw,ph,o,fx,fy,z=d
        if key not in wanted:continue
        assert key not in tx and fmt==2 and pw%8==0 and ph%8==0 and z==pw*ph//2 and o+2*z<=len(b)
        tx[key]=(off,d,b[o:o+z],b[o+z:o+2*z])
    assert set(tx)==wanted
    for r in rs:
        key=int(r['hash'],16);_,d,col,a=tx[key]
        _,fmt,w,h,pw,ph,o,fx,fy,z=d
        assert w==int(r['width']) and h==int(r['height']) and fmt==2
        assert hashlib.sha256(col+a).hexdigest()==r['source_sha256']
        from native_system import planes
        color,alpha=planes(name,r,d,col,a)
        nc=cmpr_encode(color);na=i4_encode(alpha);assert len(nc)==len(na)==z
        # Each 8x8 tile is 32 bytes in both planes. Blank source+target tiles remain byte exact.
        for y in range(0,ph,8):
            for x in range(0,pw,8):
                q=32*((y//8)*(pw//8)+x//8)
                if any(a[q:q+32]) or any(na[q:q+32]):
                    out[o+q:o+q+32]=nc[q:q+32];out[o+z+q:o+z+q+32]=na[q:q+32]
    return bytes(out)

def patch_dat(name,raw):
    out=bytearray(raw);off=0
    for tag,b,pad in chunks(raw):
        if tag==b'PTEX':
            new=patch_ptex(name,b);assert len(new)==len(b);out[off+16:off+16+len(b)]=new
        off+=16+len(b)+len(pad)
    assert off==len(raw)
    return bytes(out)
