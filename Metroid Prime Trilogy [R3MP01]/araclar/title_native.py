"""Native Retro CMPR Press Start texture; only isolated label blocks are replaced."""
import csv,hashlib,struct,collections
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pak_codec import ROOT,S,package,extract_member

def rows(root=ROOT):
    with (root/'ceviri/title_native.csv').open(encoding='utf-8-sig',newline='') as f: out=list(csv.DictReader(f))
    assert len(out)==2 and len({(r['pak'],r['member']) for r in out})==2
    assert len({(r['source_sha256'],r['rect'],r['EN'],r['TR']) for r in out})==1
    return out

def mask(row):
    import os
    if os.environ.get('R3MP01_GRAPHICS_MODE')!='generated':
        from graphics_work import title_mask
        return title_mask(row)
    rect=tuple(map(int,row['rect'].split(',')));x,y,X,Y=rect;assert rect==(48,0,208,32)
    font=ImageFont.truetype('C:/Windows/Fonts/consolab.ttf',80);s=row['TR'];assert s and s!=row['EN']
    b=font.getbbox(s);im=Image.new('L',(b[2]-b[0]+4,b[3]-b[1]+4));ImageDraw.Draw(im).text((2-b[0],2-b[1]),s,font=font,fill=255);im=im.crop(im.getbbox())
    nw=min(147,round(im.width*17/im.height));assert nw>=round(im.width*17/im.height*.65)
    canvas=Image.new('L',(256,32));canvas.paste(im.resize((nw,17),Image.Resampling.LANCZOS),((256-nw)//2,8));return ImageOps.flip(canvas)

def patch(d,row):
    assert hashlib.sha256(d).hexdigest()==row['source_sha256'] and struct.unpack_from('>IHHI',d)==(10,256,32,1) and len(d)==4108
    m=mask(row);out=bytearray(d)
    # Source texture has opaque black background. White/black endpoint mode provides four grayscale values.
    for y in range(0,32,8):
        for x in range(48,208,8):
            for sub in range(4):
                X=x+sub%2*4;Y=y+sub//2*4;off=12+(y//8*32+x//8)*32+sub*8
                data=bytearray(b'\xff\xff\x00\x00')
                for yy in range(4):
                    v=0
                    for xx in range(4):
                        c=m.getpixel((X+xx,Y+yy));idx=min(range(4),key=lambda k:abs(c-(255,0,170,85)[k]));v|=idx<<(6-2*xx)
                    data.append(v)
                # For untouched all-black blocks retain exact source encoding instead of canonicalizing.
                if data[4:]==b'\x55'*4 and d[off:off+8]==bytes.fromhex('0000000100000000'):continue
                out[off:off+8]=data
    return bytes(out)

def build(root=ROOT,source=S):
    changes=collections.defaultdict(dict)
    for r in rows(root):
        path=r['pak'];i=int(r['member']);b=(source/path).read_bytes();info=package(b);node=info[4][i]
        assert node[1]==b'TXTR' and node[2]==int(r['asset'],16) and info[5][(node[1],node[2])]=='TXTR_PressStart'
        d=extract_member(b,info,i);changes[path][i]=patch(d,r)
    return changes
