"""Render only source-proven native RGB565 safety text regions."""
import csv,hashlib,os,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
PATH='Wii/strap_eng.tpl'
SOURCE_SHA='9e3e28125f5433fb85ca8fb79a56183fecc52ed5c013dcbab34d767deea597ec'
def locate():
    return Path.home()/'AppData/Local/Temp/opencode/wii/RB4P08/kaynak/DATA/files'/PATH
def pixel_pos(x,y):
    return 64+32*((y//4)*128+x//4)+2*((y%4)*4+x%4)
def decode(v):
    return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def encode(r,g,b):
    return (round(r*31/255)<<11)|(round(g*63/255)<<5)|round(b*31/255)
def build(root,path=None):
    raw=(path or locate()).read_bytes()
    rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
    from sdk_assets import strap_apply
    return strap_apply(raw,rows)
def build_procedural(root,path=None):
    raw=(path or locate()).read_bytes();assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA
    assert struct.unpack_from('>III',raw)==(0x20af30,1,12)
    assert struct.unpack_from('>HHII',raw,20)==(336,512,4,64)
    assert len(raw)==344128
    out=bytearray(raw)
    rows=list(csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==2
    for r in rows:
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert 0<=x0<x1<=512 and 0<=y0<y1<=336
        pix=[decode(struct.unpack_from('>H',raw,pixel_pos(x,y))[0]) for y in range(y0,y1) for x in range(x0,x1)]
        assert sum(c==(255,255,255) for c in pix)>len(pix)*.65
        cyan=r['style']=='cyan'
        assert all(red<=g+8<=b+16 if cyan else max(red,g,b)-min(red,g,b)<=12 or (red>=g and red>=b and abs(g-b)<=40) for red,g,b in pix)
        canvas=Image.new('RGB',(x1-x0,y1-y0),'white');dr=ImageDraw.Draw(canvas)
        lines=r['TR'].splitlines();face=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf' if cyan else 'arial.ttf')
        for size in range(18 if cyan else 17,11,-1):
            font=ImageFont.truetype(face,size);lh=size+2
            if max(font.getlength(t) for t in lines)<=canvas.width-4 and lh*len(lines)<=canvas.height-2:break
        assert size>=14
        color=(0,165,222) if cyan else (125,125,125);yy=(canvas.height-lh*len(lines))//2
        for t in lines:
            x=3;y=yy-font.getbbox(t)[1]
            if not cyan and t.endswith('bağlantı'):
                a=t[:-len('bağlantı')];dr.text((x,y),a,font=font,fill=color);dr.text((x+font.getlength(a),y),'bağlantı',font=font,fill=(246,32,57))
            elif not cyan and t.startswith('kancasından'):
                a='kancasından';dr.text((x,y),a,font=font,fill=(246,32,57));dr.text((x+font.getlength(a),y),t[len(a):],font=font,fill=color)
            else:dr.text((x,y),t,font=font,fill=color)
            yy+=lh
        for y in range(y0,y1):
            for x in range(x0,x1):
                struct.pack_into('>H',out,pixel_pos(x,y),encode(*canvas.getpixel((x-x0,y-y0))))
    return bytes(out)
