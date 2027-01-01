"""Standalone English SD/Wii strap TPLs, native RGB5A3 text pixels only."""
import csv,hashlib,os,struct
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont
from loc_codec import GAME as ROOT, ROOT as SOURCE_ROOT
PREFIX='files/Warning/'
SOURCE=SOURCE_ROOT.parent/'warning'
def sha(b):return hashlib.sha256(b).hexdigest()
def info(b):
    assert struct.unpack_from('>III',b)==(0x20af30,1,12)
    assert struct.unpack_from('>II',b,12)==(20,0)
    h,w,fmt,o=struct.unpack_from('>HHII',b,20);assert (h,fmt,o)==(480,5,64) and w in (640,854)
    assert len(b)==o+32*((w+3)//4)*(h//4)
    return w,h,o
def pos(w,o,x,y):return o+32*((y//4)*((w+3)//4)+x//4)+2*((y%4)*4+x%4)
def color(v):
    if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
    return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def word(c):
    r,g,b=c;return 0x8000|(round(r*31/255)<<10)|(round(g*31/255)<<5)|round(b*31/255)
def _patch_reference(raw,rows):
    w,h,o=info(raw);out=bytearray(raw)
    for r in rows:
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert 0<=x0<x1<=w and 0<=y0<y1<=h
        cyan=r['style']=='cyan';assert r['style'] in ('gray','cyan')
        old={(x,y):color(struct.unpack_from('>H',raw,pos(w,o,x,y))[0]) for y in range(y0,y1) for x in range(x0,x1)}
        assert sum(c==(255,255,255,255) for c in old.values())>len(old)*.65
        assert all(a==255 and (max(red,g,b)-min(red,g,b)<=12 if not cyan else (red<=g+8<=b+16 or red>=g>=b and min(red,g,b)>=222)) for red,g,b,a in old.values())
        im=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0));d=ImageDraw.Draw(im)
        lines=r['TR'].splitlines();fontpath=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf' if cyan else 'arial.ttf')
        for size in range(23 if cyan else 22,15,-1):
            font=ImageFont.truetype(fontpath,size);lh=size+2
            if max(font.getlength(t) for t in lines)<=im.width-4 and lh*len(lines)<=im.height:break
        assert size>=18
        yy=(im.height-lh*len(lines))//2;ink=(0,166,216,255) if cyan else (95,95,95,255)
        for line in lines:d.text((2,yy-font.getbbox(line)[1]),line,font=font,fill=ink);yy+=lh
        for (x,y),c in old.items():
            red,g,b,a=c;ink=im.getpixel((x-x0,y-y0))
            # Preserve warm, near-white controller artwork/fade pixels exactly.
            protected=cyan and red>b
            if protected:assert not ink[3];continue
            # Remove old text (cyan or grayscale), leave true blank source words intact.
            if c==(255,255,255,255) and not ink[3]:continue
            alpha=ink[3]
            rgb=tuple(round((v*alpha+255*(255-alpha))/255) for v in ink[:3])
            struct.pack_into('>H',out,pos(w,o,x,y),word(rgb))
    return bytes(out)

def patch(raw,rows):
    from native_work import warning_apply
    return warning_apply(raw,rows)

def payloads():
    groups=defaultdict(list)
    for r in csv.DictReader((ROOT/'ceviri/warning.csv').open(encoding='utf-8-sig',newline='')):groups[r['file']].append(r)
    assert len(groups)==2 and all(len(v)==2 for v in groups.values())
    result={}
    for name,rows in groups.items():
        p=PREFIX+name;alias=p.replace('.tpl','EU.tpl')
        raw=(SOURCE/p).read_bytes();assert all(sha(raw)==r['sha'] for r in rows)
        assert (SOURCE/alias).read_bytes()==raw
        result[p]=result[alias]=patch(raw,rows)
    return result
