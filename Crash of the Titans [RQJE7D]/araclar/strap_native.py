"""Native Pure3D tiled strap images: only the English text regions."""
import io,struct,csv
from PIL import Image, ImageDraw, ImageFont, ImageOps
from rcf_codec import chunks,G
from font_native import packchunk

TEXTS={
 'strap_640x480_English.bmp':(56,350),
 'strap_16_9_853x480_English.bmp':(162,466),
}
FONT=r'C:\Windows\Fonts\arial.ttf'
BOLD=r'C:\Windows\Fonts\arialbd.ttf'
def translations():
    with (G/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    assert [r['region'] for r in rows]==['heading','body']
    assert all(set(r['texture'].split('|'))==set(TEXTS) for r in rows)
    head,body=[r['TR'].splitlines() for r in rows];em=rows[1]['emphasis']
    assert len(head)==2 and len(body)==3 and em and body[-1].startswith(em)
    return head,body,em
def name_of(a,p,s):
    data=a[p+12:p+s];return data[1:1+data[0]].rstrip(b"\0").decode("ascii")
def raw_codec(a,p,s,t):
    c,q,sz,tt=next(chunks(a,p+s,p+t));assert c==0x19002 and sz==tt and q+tt==p+t
    size=struct.unpack_from("<I",a,q+12)[0];r=a[q+16:q+sz];assert len(r)==size
    return r

def layout(a,p,s,t):
    tile=[];offset=[0,0]
    for c,q,z,l in chunks(a,p+s,p+t):
        assert c==0x19001
        raw=raw_codec(a,q,z,l);im=Image.open(io.BytesIO(raw));im.load();n=0 if raw[:4]==b"DDS " else 1
        assert n==0 or raw[:8]==b"\x89PNG\r\n\x1a\n"; tile.append((q,z,l,raw,im,n,offset[n]));offset[n]+=im.width
    return tile,offset

def boxes(name):
    x,y=TEXTS[name];return ((x//4*4-4,40,(x+540+3)//4*4,100),(y-1,70,y+286,170))
def _paint_reference(name,canvas):
    h,b=boxes(name); x,y=TEXTS[name];head,body,part=translations()
    canvas=[im.copy() for im in canvas];d=ImageDraw.Draw(canvas[0]);d.rectangle((h[0],h[1],h[2]-1,h[3]-1),fill='white');f=ImageFont.truetype(BOLD,25)
    for yy,txt in zip((40,67),head):
        assert d.textlength(txt,font=f)<=h[2]-x;d.text((x,yy),txt,font=f,fill=(0,177,215,255))
    d=ImageDraw.Draw(canvas[1]);d.rectangle((b[0],b[1],b[2]-1,b[3]-1),fill=(254,254,254,255));f=ImageFont.truetype(FONT,20)
    for yy,txt in zip((70,95,120),body):
        assert d.textlength(txt,font=f)<=b[2]-y
        if yy==120:
            d.text((y,yy),part,font=f,fill=(255,0,31,255));d.text((y+d.textlength(part,font=f),yy),txt[len(part):],font=f,fill=(112,112,112,255))
        else:d.text((y,yy),txt,font=f,fill=(112,112,112,255))
    return canvas

def painted(name,canvas,source):
    from native_work import strap_apply
    return strap_apply(name,canvas,source)

def canvases(tiles,widths):
    arr=[Image.new("RGBA",(w,256),"white") for w in widths]
    for _,_,_,_,im,n,x in tiles:arr[n].paste(ImageOps.flip(im) if n==0 else im.convert("RGBA"),(x,0))
    return arr

def intersect(box,x,w):
    r=(max(box[0]-x,0),box[1],min(box[2]-x,w),box[3]);return r if r[0]<r[2] else None

def patch(a,p,s,t):
    name=name_of(a,p,s)
    if name not in TEXTS:return None
    tiles,widths=layout(a,p,s,t); old=canvases(tiles,widths);new=painted(name,old,a[p:p+t]);out=[]
    for q,z,l,raw,im,n,x in tiles:
        rect=intersect(boxes(name)[n],x,im.width)
        if not rect:out.append(a[q:q+l]);continue
        cut=new[n].crop((x,0,x+im.width,256));left,top,right,bottom=rect
        if n==0:
            assert left%4==right%4==top%4==bottom%4==0 and raw[84:88]==b"DXT1"
            f=io.BytesIO();ImageOps.flip(cut).save(f,format="DDS",pixel_format="DXT1");data=f.getvalue();assert len(data)==len(raw)
            patched=bytearray(raw);pitch=im.width//4*8
            for yy in range((256-bottom)//4,(256-top)//4):
                start=128+yy*pitch+left//4*8;end=128+yy*pitch+right//4*8;patched[start:end]=data[start:end]
            patched=bytes(patched)
        else:
            assert im.mode=='P'; pal=im.getpalette();assert pal;trans=im.info.get('transparency',b'');alpha=[255]*256
            if isinstance(trans,int):alpha[trans]=0
            else:alpha[:len(trans)]=trans
            colors=[tuple(pal[i:i+3])+(alpha[i//3],) for i in range(0,len(pal),3)]; px=im.load();target=cut.load();memo={}
            for yy in range(top,bottom):
                for xx in range(left,right):
                    c=target[xx,yy]
                    if colors[px[xx,yy]]==c:continue
                    if c not in memo:memo[c]=min(range(len(colors)),key=lambda i:sum((v-w)**2 for v,w in zip(c,colors[i])))
                    px[xx,yy]=memo[c]
            f=io.BytesIO();im.save(f,format='PNG',transparency=trans,optimize=False);patched=f.getvalue()
        out.append(packchunk(0x19001,a[q+12:q+z],packchunk(0x19002,struct.pack("<I",len(patched))+patched)))
    return packchunk(0x19005,a[p+12:p+s],b"".join(out))
