"""Sabit boyutlu HOME bitmap düğmelerini Türkçeleştir (I4 TPL)."""
from pathlib import Path
import csv,struct,hashlib
from PIL import Image,ImageDraw,ImageFont
import atlas_incele as atlas
ROOT=Path(__file__).resolve().parents[1]
FONT=Path.home().drive+'/Windows/Fonts/segoeui.ttf'
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def labels():
    with (ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig',newline='') as f:return {r['dosya']:r for r in csv.DictReader(f)}
def need(ok,m):
    if not ok:raise ValueError(m)
def render(orig,tr):
    tt=list(atlas.tpl(orig));need(len(tt)==1 and tt[0][4]==0,'HOME I4 TPL bekleniyor')
    o,k,w,h,fmt,off,data,pal,pt=tt[0]
    old=atlas.decode(tt[0]).convert('L');bbox=old.getbbox()
    need(bbox is not None,'Özgün etiket boş')
    x0,y0,x1,y1=bbox;maxw=min(w-2,max(x1-x0,w-8));maxh=min(h,y1-y0+2)
    font=None
    for size in range(maxh+10,7,-1):
        f=ImageFont.truetype(FONT,size);bb=f.getbbox(tr)
        if bb[2]-bb[0]<=maxw and bb[3]-bb[1]<=maxh:
            font=f;break
    need(font is not None,'Etiket sığmadı')
    bb=font.getbbox(tr);tw,th=bb[2]-bb[0],bb[3]-bb[1]
    # Orijinale ait merkez/sol hizayı izle.
    if x0<4:x=x0
    elif abs((x0+x1)-w)<w//6:x=(w-tw)//2
    else:x=max(0,min(w-tw,(x0+x1-tw)//2))
    y=max(0,min(h-th,(y0+y1-th)//2))
    image=Image.new('L',(w,h));draw=ImageDraw.Draw(image)
    draw.text((x-bb[0],y-bb[1]),tr,font=font,fill=255)
    import native_editable as E
    if E.use_saved():image=E.home_img(orig,tr)
    coded=bytearray();px=image.load()
    for by in range(0,h,8):
        for bx in range(0,w,8):
            for yy in range(8):
                for xx in range(0,8,2):
                    a=round(px[bx+xx,by+yy]*15/255);b=round(px[bx+xx+1,by+yy]*15/255)
                    coded.append((a<<4)|b)
    need(len(coded)==len(data),'I4 boyut')
    out=orig[:off]+bytes(coded)+orig[off+len(data):]
    check=atlas.decode(list(atlas.tpl(out))[0]).convert('L')
    need(check.getbbox() is not None and check.tobytes()!=old.tobytes(),'Etiket üretimi başarısız')
    return out
def patch_u8(data):
    labels_=labels();root=struct.unpack_from('>I',data,4)[0];count=struct.unpack_from('>I',data,root+8)[0];pool=root+12*count;out=bytearray(data);found=set()
    for i in range(count):
        t,o,n=struct.unpack_from('>III',data,root+i*12)
        if t>>24:continue
        q=pool+(t&0xffffff);name=data[q:data.index(0,q)].decode('ascii')
        if name not in labels_:continue
        need(name not in found,'Etiket tekrar');found.add(name)
        b=render(data[o:o+n],labels_[name]['TR']);need(len(b)==n,'Etiket uzunluğu');out[o:o+n]=b
    need(found==set(labels_),'HOME eksik grafik etiket');return bytes(out)

def patch_title(data):
    """Grup 637/1, ilk RGBA8 atlas girdisi: PRESS BUTTON → TUŞA BAS."""
    t=list(atlas.tpl(data))[0];o,k,w,h,fmt,off,raw,pal,ptype=t
    need((o,k,w,h,fmt)==(384,0,256,32,6),'Başlık atlas yapısı değişti')
    tr='TUŞA BAS';font=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/arialbi.ttf'),28)
    bb=font.getbbox(tr,stroke_width=2);tw,th=bb[2]-bb[0],bb[3]-bb[1]
    need(tw<=w and th<=h,'Başlık yazısı sığmadı')
    x=(w-tw)//2-bb[0];y=(h-th)//2-bb[1]
    out=Image.new('RGBA',(w,h),(143,20,22,0))
    dr=ImageDraw.Draw(out);dr.text((x,y),tr,font=font,fill=(255,255,180,255),stroke_width=2,stroke_fill=(143,20,22,255))
    mask=Image.new('L',(w,h));ImageDraw.Draw(mask).text((x,y),tr,font=font,fill=255)
    grad=Image.new('RGBA',(w,h));px=grad.load()
    for yy in range(h):
        f=yy/max(1,h-1)
        c=(round(255-21*f),round(176+79*f),round(212-120*f),255)
        for xx in range(w):px[xx,yy]=c
    out.paste(grad,(0,0),mask)
    import native_editable as E
    if E.use_saved():out=E.title_img(data)
    pixels=out.load();coded=bytearray()
    for by in range(0,h,4):
        for bx in range(0,w,4):
            ar=bytearray();gb=bytearray()
            for yy in range(4):
                for xx in range(4):
                    r,g,b,a=pixels[bx+xx,by+yy];ar+=bytes((a,r));gb+=bytes((g,b))
            coded+=ar+gb
    need(len(coded)==len(raw),'Başlık RGBA8 boyut')
    return data[:off]+bytes(coded)+data[off+len(raw):]
