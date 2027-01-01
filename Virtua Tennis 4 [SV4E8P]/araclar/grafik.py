"""Translate English visual play-style titles and Wii condition label using original SFO glyphs."""
from PIL import Image
import struct,collections
from font import parse,decode_i4
STYLES=['No Style','Aggressive Volley','All-Round','Big Serve','Serve & Volley','Rocket Serve','Hard Hitter','Strong Forehand','Strong Backhand','Great Return','Attacking Forehand','Tactical','Varied Shots','Wide Rally','Skid Slice','Trick Play','Ground-Strokes','Counter','Solid Defence','Heavy Spin','Fast Runner','Atomic Forehand','Superb Backhand']
PATHS={f'LOW/Frontend/VR/playstyle/ENG/{i}.tpl':s for i,s in enumerate(STYLES)}
PATHS['WorldTour/LOW/menu/I_WLD_map_bar_condition_ENG_ST.tpl']='Condition'
def decode(d):
    h,w,fmt,off=struct.unpack_from('>HHII',d,20);assert fmt==5 and len(d)==off+w*h*2
    im=Image.new('RGBA',(w,h));px=im.load();k=off
    for y in range(0,h,4):
        for x in range(0,w,4):
            for yy in range(4):
                for xx in range(4):
                    v=struct.unpack_from('>H',d,k)[0];k+=2
                    if v&0x8000:r,g,b,a=((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
                    else:r,g,b,a=((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
                    px[x+xx,y+yy]=(r,g,b,a)
    return im
def encode(data,im):
    h,w,fmt,off=struct.unpack_from('>HHII',data,20);assert im.size==(w,h)
    px=im.load();out=bytearray(data[:off])
    for y in range(0,h,4):
        for x in range(0,w,4):
            for yy in range(4):
                for xx in range(4):
                    r,g,b,a=px[x+xx,y+yy]
                    if a>=248:v=0x8000|(round(r*31/255)<<10)|(round(g*31/255)<<5)|round(b*31/255)
                    else:v=(round(a*7/255)<<12)|(round(r/17)<<8)|(round(g/17)<<4)|round(b/17)
                    out+=struct.pack('>H',v)
    assert len(out)==len(data);return bytes(out)
def render(s,font):
    h,g,exp,p=parse(font);atlases=[decode_i4(a[64:],1<<exp) for a in p]
    width=sum(g[ord(c)][8] for c in s);canvas=Image.new('L',(width+16,h*3));x=8;baseline=h
    for c in s:
        _,tx,ty,pg,w,hg,ox,oy,adv=g[ord(c)]
        if ox>127:ox-=256
        if oy>127:oy-=256
        glyph=atlases[pg].crop((tx,ty,tx+w,ty+hg))
        canvas.paste(glyph,(x+ox,baseline-oy));x+=adv
    box=canvas.getbbox();assert box
    return canvas.crop(box)
def replace(path,data,lookup,font,capture=None):
    en=PATHS[path];tr=lookup[en]
    if tr==en:return data
    if capture is None:
        from font_varliklari import apply_rgb5a3
        return apply_rgb5a3(path,data,tr)
    im=decode(data);alpha=im.getchannel('A');box=alpha.getbbox();assert box
    b=render(tr,font)
    allowed_w=im.width-6
    h=box[3]-box[1]
    ratio=min(h/b.height,allowed_w/b.width)
    b=b.resize((max(1,round(b.width*ratio)),max(1,round(b.height*ratio))),Image.Resampling.LANCZOS)
    colors=collections.Counter((r,g,bb) for r,g,bb,a in im.getdata() if a>220)
    color=colors.most_common(1)[0][0]
    out=Image.new('RGBA',im.size,(*color,0))
    if 'condition' in path:x=box[0]
    else:x=(im.width-b.width)//2
    y=box[1]+(h-b.height)//2
    assert 0<=x<x+b.width<=im.width and 0<=y<y+b.height<=im.height
    a=Image.new('L',im.size);a.paste(b,(x,y));out.putalpha(a)
    capture(out,color)
    encoded=encode(data,out);assert decode(encoded).getchannel('A').getbbox()
    return encoded
