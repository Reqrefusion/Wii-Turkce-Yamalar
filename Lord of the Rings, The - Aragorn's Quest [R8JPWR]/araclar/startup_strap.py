"""Source-native CMPR startup English A/B warnings, precise text-only regions."""
import csv,struct,gzip,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/R8JPWR/startup_audit/files/Data/Startup'
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/Startup'
HASH={
'strap_16_9_English.btf.gz':'97f5d7c6a2850be9ccb5ae09e2fbf5634d83c172e7670ad556ddeeb35167a404',
'strap_English.btf.gz':'ed6c4d688a93424bf9c947a4c254ed382e162931318ec7c5b20f1bb055d148ca'}
def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def colors(block):
    a,b,bits=struct.unpack('>HHI',block);p0,p1=rgb(a),rgb(b)
    if a>b:p=[p0,p1,tuple((2*x+y)//3 for x,y in zip(p0,p1)),tuple((x+2*y)//3 for x,y in zip(p0,p1))]
    else:
        p=[p0,p1,tuple((x+y)//2 for x,y in zip(p0,p1)),(0,0,0)]
        assert all((bits>>(30-2*i))&3!=3 for i in range(16))
    return [p[(bits>>(30-2*i))&3] for i in range(16)]
def render(key,txt,w,h,generated=False):
    if not generated:
        from home_raster_work import startup
        return startup("strap",key,txt,w,h)
    common=key=='common';font=ImageFont.truetype('C:/Windows/Fonts/'+('arialbd.ttf' if common else 'arial.ttf'),23 if common else 20)
    mask=Image.new('L',(w,h));d=ImageDraw.Draw(mask)
    for i,line in enumerate(txt.splitlines()):
        box=font.getbbox(line);x=3 if common else 5;y=(3 if common else 2)+i*(27 if common else 25)
        assert x+box[2]-box[0]<=w-2 and y+box[3]-box[1]<=h-2
        d.text((x-box[0],y-box[1]),line,font=font,fill=255)
    return mask
def change(c,w,rect,key,txt,generated=False):
    x0,y0,x1,y1=rect;mask=render(key,txt,x1-x0,y1-y0,generated=generated);pw=(w+7)//8*8;changed=0
    ink=0x0d7b if key=='common' else 0x632c
    for y in range(y0,y1,4):
        for x in range(x0,x1,4):
            q=152+((y//8)*(pw//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8;old=bytes(c[q:q+8]);cl=colors(old)
            if key=='common':assert all(r<=g+15 and g<=b+15 for r,g,b in cl)
            else:assert all(max(v)-min(v)<=15 for v in cl)
            alpha=[mask.getpixel((x-x0+xx,y-y0+yy)) for yy in range(4) for xx in range(4)]
            if not any(alpha) and all(v==(255,255,255) for v in cl):continue
            bits=0
            for a in alpha:bits=(bits<<2)|(0 if a<43 else 2 if a<128 else 3 if a<213 else 1)
            new=struct.pack('>HHI',0xffff,ink,bits)
            if old!=new:c[q:q+8]=new;changed+=1
    assert changed>0
    return changed
def build():
    rows={r['key']:r for r in csv.DictReader((ROOT/'ceviri/startup_strap.csv').open(encoding='utf-8',newline=''))};assert set(rows)=={'common','A','B'}
    DST.mkdir(parents=True,exist_ok=True)
    for name,sha in HASH.items():
        packed=(SRC/name).read_bytes();assert hashlib.sha256(packed).hexdigest()==sha
        b=bytearray(gzip.decompress(packed));assert b[:4]==b'FTBG' and struct.unpack_from('<II',b,4)==(len(b)-8,2);i=12
        for j in range(2):
            l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+l+8];w,h=struct.unpack_from('>II',c,40);assert c[:4]==b'DXTG' and c[60:64]==b'1TXD' and w in (640,853) and h==480
            common=(144,360,704,436) if w==853 else (40,360,600,436)
            side=(376 if j==0 else 400,224,684,272 if j==0 else 324) if w==853 else (272 if j==0 else 296,224,576,272 if j==0 else 324)
            k='A' if j==0 else 'B'
            from home_raster_work import prove
            prove('strap','common',name,j,packed,bytes(c),common,set());prove('strap',k,name,j,packed,bytes(c),side,set())
            a=change(c,w,common,'common',rows['common']['TR']);d=change(c,w,side,k,rows[k]['TR']);print(name,j,a,d,'native blocks changed')
            b[i:i+l+8]=c;i+=l+8
        assert i==len(b);(DST/name).write_bytes(gzip.compress(b,compresslevel=9,mtime=0))
if __name__=='__main__':build()
