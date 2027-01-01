"""Native RGBA8 Wii safety text regions; original illustration and all other bytes preserved."""
import csv,hashlib,os,struct
from PIL import Image,ImageDraw,ImageFont
SOURCE_SHA='bd950a4e0bfaaa5e39745af53dfd3f61e793877ce1be7e5bbdcb6c6d5f131aa2'
PATH='StrapReminder/en.tpl'
def entries(data):
    assert hashlib.sha256(data).hexdigest()==SOURCE_SHA
    magic,n,t=struct.unpack_from('>III',data);assert (magic,n,t)==(0x20af30,2,12)
    out=[]
    for i in range(n):
        ptr,pal=struct.unpack_from('>II',data,t+8*i)
        h,w,fmt,offset=struct.unpack_from('>HHII',data,ptr)
        assert (h,w,fmt,pal)==(480,640,6,0)
        out.append((w,h,offset))
    return out
def pos(w,off,x,y):
    ar=off+((y//4)*(w//4)+x//4)*64+(y%4*4+x%4)*2
    return ar,ar+32
def pixel(b,w,o,x,y):
    ar,gb=pos(w,o,x,y);return b[ar+1],b[gb],b[gb+1],b[ar]
def build(game,source):
    raw=(source/PATH).read_bytes();info=entries(raw);data=bytearray(raw)
    rows=list(csv.DictReader((game/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==4
    for r in rows:
        idx=int(r['texture']);w,h,o=info[idx]
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        box=(x0,y0,x1,y1);assert 0<=x0<x1<=w and 0<=y0<y1<=h
        orig=[pixel(raw,w,o,x,y) for y in range(y0,y1) for x in range(x0,x1)]
        assert sum(p==(255,255,255,255) for p in orig)>len(orig)*.65
        cyan=r['style']=='cyan';assert r['style'] in ('gray','cyan')
        assert all(a==255 and (r0<=g+8<=b+16 if cyan else r0==g==b) for r0,g,b,a in orig)
        from native_inputs import generated,strap_image
        if not generated():canvas=strap_image(raw,r)
        else:
            canvas=Image.new('RGBA',(x1-x0,y1-y0),'white');d=ImageDraw.Draw(canvas)
            fontpath=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf' if cyan else 'arial.ttf')
            lines=r['TR'].splitlines()
            for size in range(24 if cyan else 22,15,-1):
                font=ImageFont.truetype(fontpath,size);lh=size+2
                if max(font.getlength(s) for s in lines)<=canvas.width-4 and lh*len(lines)<=canvas.height:break
            assert size>=18
            color=(0,166,216,255) if cyan else (95,95,95,255)
            y=(canvas.height-lh*len(lines))//2
            for line in lines:
                d.text((2,y-font.getbbox(line)[1]),line,font=font,fill=color);y+=lh
        for y in range(y0,y1):
            for x in range(x0,x1):
                red,g,b,a=canvas.getpixel((x-x0,y-y0));ar,gb=pos(w,o,x,y)
                data[ar:ar+2]=bytes((a,red));data[gb:gb+2]=bytes((g,b))
    return bytes(data)
