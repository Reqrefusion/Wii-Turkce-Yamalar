# Native Capcom CI4 atlas + 8-byte FNT glyph records. Original IDs remain unchanged.
import struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from format import SOURCE
P=SOURCE/'msg/ascii/eng'
def parse_fnt(b):
    assert b[:4]==b'\0TNF'
    n=struct.unpack_from('>I',b,8)[0];assert len(b)==32+8*n
    return list(struct.iter_unpack('>4H',b[32:]))
def decode(b):
    t=b.index(b'TEX0');o=t+struct.unpack_from('>I',b,t+16)[0]
    assert struct.unpack_from('>HHI',b,t+28)==(256,256,8) and t+struct.unpack_from('>I',b,t+4)[0]==o+32768
    im=Image.new('L',(256,256));px=im.load();i=o
    for y in range(0,256,8):
        for x in range(0,256,8):
            for yy in range(8):
                for xx in range(0,8,2):
                    q=b[i];i+=1;px[x+xx,y+yy]=q>>4;px[x+xx+1,y+yy]=q&15
    return im,o
def encode(b,im):
    _,o=decode(b);px=im.load();out=bytearray()
    for y in range(0,256,8):
        for x in range(0,256,8):
            for yy in range(8):
                for xx in range(0,8,2):out.append((px[x+xx,y+yy]<<4)|px[x+xx+1,y+yy])
    assert len(out)==32768
    return b[:o]+bytes(out)+b[o+32768:]
def patch():
    from font_assets import font_apply
    return font_apply()

def patch_procedural():
    f=(P/'ascii.fnt').read_bytes();rows=parse_fnt(f);assert len(rows)==184
    a0=(P/'ascii_00_ID_HQ.tex').read_bytes();a1=(P/'ascii_01_ID_HQ.tex').read_bytes()
    im0,_=decode(a0);im1,_=decode(a1);pages=[im0,im1]
    def glyph(gid):
        cell,x,y,w=rows[gid];return pages[cell>>8].crop((x,y,x+22,y+26)),w
    def mark(base,mask):
        # Source palette index 3 fills the contour, 1 is its antialiasing halo.
        thick=mask.filter(ImageFilter.MaxFilter(3))
        top=Image.new('L',(22,26));top.paste(1,mask=thick);top.paste(3,mask=mask)
        return ImageChops.lighter(base,top)
    additions=[]
    # Original raw code units 184/185 occur outside the shipped glyph table. Do
    # not repurpose them: reserve these two blank cells, retain source tokens.
    additions.append((Image.new('L',(22,26)),6))
    additions.append((Image.new('L',(22,26)),8))
    for ch,gid in [('Ğ',38),('İ',40),('Ş',50),('ğ',70),('ı',72),('ş',82)]:
        im,w=glyph(gid);box=im.getbbox();x0,y0,x1,y1=box;cx=(x0+x1)//2
        if ch=='ı':im.paste(0,(0,0,22,9))
        elif ch=='İ':
            dm=Image.new('L',(22,26));ImageDraw.Draw(dm).rectangle((cx-1,1,cx+1,2),fill=255);im=mark(im,dm)
        elif ch in 'Ğğ':
            dm=Image.new('L',(22,26));y=0 if ch=='Ğ' else 3;ww=max(6,(x1-x0)//2)
            ImageDraw.Draw(dm).line([(cx-ww//2,y),(cx-ww//2+1,y+1),(cx-ww//2+2,y+2),(cx+ww//2-2,y+2),(cx+ww//2-1,y+1),(cx+ww//2,y)],fill=255,width=1)
            im=mark(im,dm)
        else:
            donor,_=glyph(129 if ch=='Ş' else 160);tail=donor.crop((0,22,22,26));bb=tail.getbbox();assert bb
            tail=tail.crop(bb);im.paste(tail,(cx-tail.width//2,22))
        assert im.getbbox();additions.append((im,w))
    # Source ASCII map lacks ampersand; explicit encoded text can use this
    # native-style glyph when needed.
    ft=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/arial.ttf'),18)
    dm=Image.new('L',(22,26));bb=ft.getbbox('&');ImageDraw.Draw(dm).text((-bb[0]+1,21-(bb[3]-bb[1])-bb[1]),'&',font=ft,fill=255)
    amp=mark(Image.new('L',(22,26)),dm);additions.append((amp,min(21,amp.getbbox()[2])))
    for gid,(im,w) in enumerate(additions,184):
        cell=85+gid-184;x=(cell%11)*22;y=(cell//11)*27
        assert not im1.crop((x,y,x+22,y+26)).getbbox()
        im1.paste(im,(x,y));rows.append((256+cell,x,y,w))
    out=bytearray(f[:32]);struct.pack_into('>I',out,8,len(rows));out+=b''.join(struct.pack('>4H',*r) for r in rows)
    assert parse_fnt(out)[:184]==parse_fnt(f)
    tex=encode(a1,im1)
    return {'ascii.fnt':bytes(out),'ascii_01_ID_HQ.tex':tex}
