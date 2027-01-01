"""Native IWI CMPR Wii safety warnings, 4 standalone English files; edit only text tiles."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct
ROOT=Path(__file__).resolve().parents[1]
PREFIX='images/'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SC7E52/strap/DATA/files/images'
SHA={
    'strapa_640x480_english.iwi':'bc25b580ce74a04dcc5d089a7746c955004ed8a583fc11b00f7ec0f19ffb15a9',
    'strapa_640x480_english_eu.iwi':'bc25b580ce74a04dcc5d089a7746c955004ed8a583fc11b00f7ec0f19ffb15a9',
    'strapb_640x480_english.iwi':'a55e3afc745ea55217a7f644b9de9d3d5d29b4c5e184edd7f1da58e225089423',
    'strapb_640x480_english_eu.iwi':'a55e3afc745ea55217a7f644b9de9d3d5d29b4c5e184edd7f1da58e225089423',
}
HEADER=bytes.fromhex('4957690b0bc38002e00101000000000020580200205802002058020020580200')
def rows():return list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
def regions(name):return {'grey':(272,224,608,272) if name.startswith('strapa') else (296,224,608,328),'blue':(40,360,608,440)}
def rgb565(v):
    return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def pal(a,b):
    aa,bb=rgb565(a),rgb565(b)
    return [aa,bb,tuple((2*u+v)//3 for u,v in zip(aa,bb)),tuple((u+2*v)//3 for u,v in zip(aa,bb))] if a>b else [aa,bb,tuple((u+v)//2 for u,v in zip(aa,bb)),None]
def tiledecode(d):
    out=Image.new('RGB',(8,8))
    for i,(dy,dx) in enumerate(((0,0),(0,4),(4,0),(4,4))):
        p=8*i;a,b=struct.unpack_from('>HH',d,p);pl=pal(a,b)
        for y in range(4):
            for x in range(4):
                c=pl[(d[p+4+y]>>(6-2*x))&3];assert c is not None
                out.putpixel((dx+x,dy+y),c)
    return out
def word(c):
    return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def tileencode(im,fg):
    out=bytearray()
    a,b=65535,word(fg);pl=pal(a,b)
    for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
        out+=struct.pack('>HH',a,b)
        for y in range(4):
            v=0
            for x in range(4):
                c=im.getpixel((dx+x,dy+y));v=v*4+min(range(4),key=lambda j:sum((c[k]-pl[j][k])**2 for k in range(3)))
            out.append(v)
    return bytes(out)

def decode(data):
    assert len(data)==153632 and data[:32]==HEADER
    im=Image.new('RGB',(640,480));pos=32
    for y in range(0,480,8):
        for x in range(0,640,8):im.paste(tiledecode(data[pos:pos+32]),(x,y));pos+=32
    assert pos==len(data);return im

def patch(name,data):
    assert hashlib.sha256(data).hexdigest()==SHA[name] and len(data)==153632 and data[:32]==HEADER;out=bytearray(data)
    rr=[r for r in rows() if r['file']==name];assert len(rr)==2 and all(r['source_sha256']==SHA[name] for r in rr)
    assert {r['kind']:tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1']))) for r in rr}==regions(name)
    for r in rr:
        x0,y0,x1,y1=regions(name)[r['kind']];ww,hh=x1-x0,y1-y0;assert not any(n%8 for n in (x0,y0,x1,y1))
        fg=(90,90,90) if r['kind']=='grey' else (0,167,215)
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                off=32+((y//8)*80+x//8)*32
                for R,G,B in tiledecode(data[off:off+32]).get_flattened_data():assert max(R,G,B)-min(R,G,B)<=25 if r['kind']=='grey' else R<=G+12 and G<=B+12
        from native_work import image
        proof={k:v for k,v in r.items() if k!='file'}
        def make():
            im=Image.new('RGB',(ww,hh),'white');draw=ImageDraw.Draw(im);lines=r['TR'].split('\n');assert len(lines)==len(r['EN'].split('\n'))
            face=Path('C:/Windows/Fonts')/('arial.ttf' if r['kind']=='grey' else 'arialbd.ttf')
            for size in range(23,13,-1):
                f=ImageFont.truetype(str(face),size);lh=size+2
                if max(f.getlength(t) for t in lines)<=ww-4 and lh*len(lines)<=hh-2:break
            assert size>=14 and max(f.getlength(t) for t in lines)<=ww-4 and lh*len(lines)<=hh-2
            for j,t in enumerate(lines):draw.text((2,1+j*lh-f.getbbox(t)[1]),t,font=f,fill=fg)
            return im,{}
        im,_=image('strap',proof,make)
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                off=32+((y//8)*80+x//8)*32;out[off:off+32]=tileencode(im.crop((x-x0,y-y0,x-x0+8,y-y0+8)),fg)
    return bytes(out)

def build(files):
    rr=rows();assert len(rr)==8 and {r['file'] for r in rr}==set(SHA)
    for n in sorted(SHA):
        old=(SOURCE/n).read_bytes();new=patch(n,old);dst=files/PREFIX/n;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
    return [PREFIX+n for n in sorted(SHA)]
