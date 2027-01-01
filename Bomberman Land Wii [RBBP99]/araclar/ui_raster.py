"""Source-proven ordinary UI RGBA8 labels, editable CSV, fixed UV bounds."""
from pathlib import Path
import csv,hashlib,collections,struct,math
from PIL import Image,ImageDraw,ImageFont
import atlas_incele as atlas
ROOT=Path(__file__).resolve().parents[1]
STYLES={
 'green':((32,87,22),(231,255,199),(145,247,104)),
 'blue':((32,61,140),(232,255,255),(113,196,255)),
 'yellow':((70,65,10),(255,255,218),(250,239,99)),
 'gold':((97,61,22),(255,244,190),(250,196,81)),
 'purple':((108,63,142),(255,225,255),(211,130,228)),
 'pink':((100,40,120),(255,225,246),(255,126,185)),
 'news':((20,54,232),(255,235,249),(252,158,208)),
 'gray':((62,62,62),(255,255,255),(185,185,185)),
 'red':((150,40,20),(255,239,227),(255,143,119)),
}
def read_rows():
    with (ROOT/'ceviri/ui_raster.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert rows and all(r['archive']=='cddata.dig' and r['format']=='6' and r['TR'] and r['EN']!=r['TR'] and r['style'] in STYLES for r in rows)
    grouped=collections.defaultdict(list)
    for r in rows:grouped[(int(r['group']),int(r['item']))].append(r)
    return grouped

def tex_key(r):return (int(r['tpl_offset']),int(r['texture']))
def bounds(r):return tuple(map(int,r['rect'].split(',')))
def source_tex(data,r):
    k=tex_key(r);matches=[t for t in atlas.tpl(data) if t[:2]==k];assert len(matches)==1
    t=matches[0];assert (t[2],t[3],t[4])==(int(r['width']),int(r['height']),6) and atlas.identity(t)==r['sha']
    return t

def check_region(im,rect):
    x,y,r,b=rect;assert 0<=x<r<=im.width and 0<=y<b<=im.height;alpha=im.getchannel('A');bb=alpha.crop(rect).getbbox();assert bb
    for yy in range(y,b):
        assert not(x and alpha.getpixel((x,yy)) and alpha.getpixel((x-1,yy)))
        assert not(r<im.width and alpha.getpixel((r-1,yy)) and alpha.getpixel((r,yy)))
    for xx in range(x,r):
        assert not(y and alpha.getpixel((xx,y)) and alpha.getpixel((xx,y-1)))
        assert not(b<im.height and alpha.getpixel((xx,b-1)) and alpha.getpixel((xx,b)))
    return x+bb[0],y+bb[1],x+bb[2],y+bb[3]

def raster(im,r):
    # Source bbox determines display area; all output ink remains inside original UV footprint.
    rect=bounds(r);x,y,X,Y=check_region(im,rect);w,h=X-x,Y-y;stroke,top,bot=STYLES[r['style']]
    import native_editable as E
    if E.use_saved():
        e,img=E.ui_img(r,'raster');assert tuple(e['source_rect'])==rect and img.size==(rect[2]-rect[0],rect[3]-rect[1])
        out=im.copy();out.paste(img,(rect[0],rect[1]));return out
    font=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/'+('arialbi.ttf' if '\n' in r['EN'] else 'arialbd.ttf')),64)
    txt=r['TR'].replace('\r\n','\n');probe=ImageDraw.Draw(Image.new('L',(1,1)));st=5 if h>=20 else 4;space=4
    z=probe.multiline_textbbox((0,0),txt,font=font,stroke_width=st,spacing=space,align='center');tw,th=math.ceil(z[2]-z[0]),math.ceil(z[3]-z[1])
    masks=[]
    for s in (st,0):
        m=Image.new('L',(tw,th));ImageDraw.Draw(m).multiline_text((-z[0],-z[1]),txt,font=font,fill=255,stroke_width=s,stroke_fill=255,spacing=space,align='center');masks.append(m)
    target_h=h;target_w=max(1,min(w,round(tw*target_h/th)));assert target_w>=round(tw*target_h/th*.42),(r['EN'],r['TR'],w,h)
    a=masks[0].resize((target_w,target_h),Image.Resampling.LANCZOS);fill=masks[1].resize((target_w,target_h),Image.Resampling.LANCZOS)
    tile=Image.new('RGBA',(target_w,target_h));px=tile.load()
    # Gradient fill and original-style dark outline. Use normal RGBA with true alpha, not palette substitutes.
    for yy in range(target_h):
        k=yy/max(1,target_h-1);col=tuple(round(u*(1-k)+v*k) for u,v in zip(top,bot))
        for xx in range(target_w):
            av=a.getpixel((xx,yy));fv=min(av,fill.getpixel((xx,yy)))
            mix=fv/av if av else 0;rgb=tuple(round(u*(1-mix)+v*mix) for u,v in zip(stroke,col));px[xx,yy]=(*rgb,av)
    # Do not rewrite source transparent backing pixels unless a visible glyph is added/removed.
    out=im.copy();px=out.load();old=im.load();tx=(x+X-target_w)//2;ty=(y+Y-target_h)//2
    for yy in range(rect[1],rect[3]):
        for xx in range(rect[0],rect[2]):
            pix=tile.getpixel((xx-tx,yy-ty)) if tx<=xx<tx+target_w and ty<=yy<ty+target_h else (0,0,0,0)
            if pix[3]:px[xx,yy]=pix
            elif old[xx,yy][3]:px[xx,yy]=(*old[xx,yy][:3],0)
    assert out.crop(rect).getchannel('A').getbbox() is not None
    return out

def pos(w,x,y):return ((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2

def replace(data,rows):
    groups=collections.defaultdict(list)
    for r in rows:groups[tex_key(r)].append(r)
    out=bytearray(data);count=0
    for k,rr in groups.items():
        t=source_tex(data,rr[0]);o,idx,w,h,f,off,raw,pal,pt=t;im=atlas.decode(t);vis=im.copy();rects=[]
        for r in rr:
            assert source_tex(data,r)==t;rect=bounds(r)
            assert not any(rect[0]<z[2] and z[0]<rect[2] and rect[1]<z[3] and z[1]<rect[3] for z in rects);rects.append(rect);vis=raster(vis,r);count+=1
        for x,y,X,Y in rects:
            for yy in range(y,Y):
                for xx in range(x,X):
                    c=vis.getpixel((xx,yy));p=off+pos(w,xx,yy);r,g,b,a=c;out[p:p+2]=bytes((a,r));out[p+32:p+34]=bytes((g,b))
        assert len(out)==len(data)
    return bytes(out),count
