"""Native DDS/TGA Wii strap tiles. Lossless source metadata, text regions only."""
import csv,hashlib,io,struct
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import chunks,G

@lru_cache(None)
def rows():
    with (G/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f: data=list(csv.DictReader(f))
    assert len(data)==8 and len({r['texture'] for r in data})==8
    return {r['texture']:r for r in data}

def name(b,p,s):
    a=b[p+12:p+s];return a[1:1+a[0]].rstrip(b"\0").decode('ascii')

def geometry(n):
    off=106 if '16_9' in n else 0;x=(276 if n.startswith('strapA') else 299)+off
    left=x//4*4-4;right=((608+off+3)//4)*4
    return x,74+off,((left,224,right,256),),((left+32,0,640+off,68),(72+off,108,637+off,184))

def parse(b,p,s,t):
    out=[];prefix=[0,0]
    for i,q,z,l in chunks(b,p+s,p+t):
        assert i==0x19001
        (c,r,v,w),=list(chunks(b,q+z,q+l));assert c==0x19002 and v==w and r+w==q+l
        raw=b[r+16:r+v];assert len(raw)==struct.unpack_from('<I',b,r+12)[0]
        im=Image.open(io.BytesIO(raw));im.load();layer=0 if raw[:4]==b'DDS ' else 1
        assert im.height==256 and (layer==0 or im.mode=='P')
        out.append((r+16-p,raw,im,layer,prefix[layer]));prefix[layer]+=im.width
    return out,prefix

def render(n,tiles,widths,row):
    x,blue,top_rects,bot_rects=geometry(n)
    canvas=Image.new('RGBA',(max(widths),512),'white')
    for _,raw,im,layer,start in tiles:
        canvas.paste(ImageOps.flip(im) if layer==0 else im.convert('RGBA'),(start+(32 if layer==0 else 0),layer*256))
    d=ImageDraw.Draw(canvas)
    for l,t,r,b in top_rects:d.rectangle((l+32,t,r+31,b-1),fill=(255,255,255,255))
    for l,t,r,b in bot_rects:d.rectangle((l,t+256,r-1,b+255),fill=(254,254,254,255))
    gray_lines=row['TR_gray'].splitlines();blue_lines=row['TR_blue'].splitlines();assert len(gray_lines)==(2 if n.startswith('strapA') else 3) and len(blue_lines)==3
    gray_font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',20);blue_font=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf',22)
    # Draw across the native DDS/TGA seam; portrait coordinates include the bottom 32px spacer.
    for i,txt in enumerate(gray_lines):
        assert txt and d.textlength(txt,font=gray_font)<=640+(106 if '16_9' in n else 0)-x-32
        d.text((x+32,221+25*i),txt,font=gray_font,fill=(104,104,104,255))
    for i,txt in enumerate(blue_lines):
        assert txt and d.textlength(txt,font=blue_font)<=637+(106 if '16_9' in n else 0)-blue
        d.text((blue,360+i*27),txt,font=blue_font,fill=(0,173,218,255))
    return (canvas.crop((32,0,widths[0]+32,256)),canvas.crop((0,256,widths[1],512)))

def patch(b,p,s,t):
    n=name(b,p,s)
    if n not in rows():return None
    from native_assets import apply_tex
    return apply_tex(b[p:p+t],'strap',n)

def patch_procedural(b,p,s,t):
    n=name(b,p,s);row=rows().get(n)
    if row is None:return None
    assert hashlib.sha256(b[p:p+t]).hexdigest()==row['source_sha256']
    tiles,widths=parse(b,p,s,t);drawn=render(n,tiles,widths,row);_,_,top,bot=geometry(n);out=bytearray(b[p:p+t])
    for pos,raw,im,layer,start in tiles:
        rects=[]
        for l,y,r,z in (top if layer==0 else bot):
            l=max(l-start,0);r=min(r-start,im.width)
            if l<r:rects.append((l,y,r,z))
        if not rects:continue
        im2=drawn[layer].crop((start,0,start+im.width,256));updated=bytearray(raw)
        if layer==0:
            assert raw[84:88]==b'DXT1';buf=io.BytesIO();ImageOps.flip(im2).save(buf,format='DDS',pixel_format='DXT1');encoded=buf.getvalue();assert len(encoded)==len(raw)
            pitch=im.width//4*8
            for l,y,r,z in rects:
                assert l%4==y%4==r%4==z%4==0
                for yy in range((256-z)//4,(256-y)//4):
                    a=128+yy*pitch+l//4*8;end=128+yy*pitch+r//4*8;updated[a:end]=encoded[a:end]
        else:
            assert raw[:8]==bytes.fromhex('0001010000000120') and raw[16:18]==b'\x08\x20' and len(raw)==1042+im.width*256 and raw[1042:]==im.tobytes()
            pal=[(r,g,b,a) for b,g,r,a in struct.iter_unpack('4B',raw[18:1042])];memo={};pixels=im2.load()
            for l,y,r,z in rects:
                for yy in range(y,z):
                    for xx in range(l,r):
                        a=1042+yy*im.width+xx;pix=pixels[xx,yy]
                        if pal[raw[a]]==pix:continue
                        if pix not in memo:memo[pix]=min(range(256),key=lambda i:sum((v-w)**2 for v,w in zip(pix,pal[i])))
                        updated[a]=memo[pix]
        out[pos:pos+len(raw)]=updated
    assert len(out)==t;return bytes(out)
