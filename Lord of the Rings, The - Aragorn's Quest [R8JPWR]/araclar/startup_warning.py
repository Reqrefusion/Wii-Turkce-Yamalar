"""Native English health/safety text, preserve actual icon/URL/art CMPR blocks."""
import csv,struct,gzip,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from startup_strap import SRC,DST,ROOT,colors
HASH={'Warning.btf':'eee94a48a20a3f39f5870b1ee0f257646bbd96f4ef9e32a88c36b6db00aa0f46','WarningUk.btf':'aa85b85aa6c1e86c0c588047b3ad7ec0f62ee0f2398adf9aad56cd4840824abf','ESRBWarning.btf.gz':'b396d5a80a79a2b644bb5d5fd5248dd73ec6cc6f78abb354139449e0458d3db3'}
def regions(name,j):
    if name.endswith('.gz'):return [('esrb',(4,16,412,104),set())]
    if j==1:return [('prompt',(0,8,608,40),set())]
    uk=name=='WarningUk.btf';x=72 if uk else 84
    # Source icon reaches this leftmost column ONLY in bottom rows; all icon blocks excluded.
    excluded={(x,y) for y in (76,80,84)}|{(x+4,y) for y in (80,84)}
    return [('title',(x,52,576,88),excluded),
            ('body_uk' if uk else 'body_us',(40,108,568,248),set()),
            ('extra_uk' if uk else 'extra_us',(32,268 if uk else 280,576,316 if uk else 304),set())]
def mask_for(key,txt,w,h,generated=False):
    if not generated:
        from home_raster_work import startup
        return startup("warning",key,txt,w,h)
    fontname='arial.ttf' if key.startswith('body') else 'arialbd.ttf'
    sz=28 if key=='title' else 21 if key.startswith('body') else 16 if key.startswith('extra') else 24 if key=='prompt' else 23
    step=35 if key.startswith('body') else 25 if key=='extra_uk' else 26 if key=='esrb' else 0
    f=ImageFont.truetype('C:/Windows/Fonts/'+fontname,sz);im=Image.new('L',(w,h));d=ImageDraw.Draw(im);ls=txt.splitlines()
    boxes=[f.getbbox(l) for l in ls];height=(len(ls)-1)*step+max(b-t for l,t,r,b in boxes);top=(h-height)//2
    for i,(line,box) in enumerate(zip(ls,boxes)):
        l,t,r,b=box;xx=(w-r+l)//2;yy=top+i*step
        assert xx>=2 and yy>=2 and xx+r-l<=w-2 and yy+b-t<=h-2
        d.text((xx-l,yy-t),line,font=f,fill=255)
    return im
def change(c,w,h,header,key,rect,excluded,txt,generated=False):
    x0,y0,x1,y1=rect;mask=mask_for(key,txt,x1-x0,y1-y0,generated=generated);wide=(w+7)//8*8;changed=0;cyan=key=='esrb'
    for y in range(y0,y1,4):
        for x in range(x0,x1,4):
            q=header+((y//8)*(wide//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8;old=bytes(c[q:q+8]);cl=colors(old)
            alpha=[mask.getpixel((x-x0+xx,y-y0+yy)) for yy in range(4) for xx in range(4)]
            if (x,y) in excluded:
                assert not any(alpha);continue
            if cyan:assert all(r<=g+15 and g<=b+15 for r,g,b in cl)
            else:assert all(max(v)-min(v)<=15 for v in cl)
            bg=(255,255,255) if cyan else (0,0,0)
            if not any(alpha) and all(v==bg for v in cl):continue
            bits=0
            for v in alpha:
                if cyan:idx=0 if v<43 else 2 if v<128 else 3 if v<213 else 1
                else:idx=1 if v<43 else 3 if v<128 else 2 if v<213 else 0
                bits=(bits<<2)|idx
            new=struct.pack('>HHI',0xffff,0x0d7b if cyan else 0,bits)
            if new!=old:c[q:q+8]=new;changed+=1
    assert changed>0;return changed
def build():
    rows={r['key']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/startup_warning.csv').open(encoding='utf-8',newline=''))};assert len(rows)==7
    DST.mkdir(parents=True,exist_ok=True)
    for name,sha in HASH.items():
        raw=(SRC/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha
        packed=name.endswith('.gz');b=bytearray(gzip.decompress(raw) if packed else raw);assert b[:4]==(b'FTBG' if packed else b'FTBX')
        n=struct.unpack_from('<I',b,8)[0];assert n==(1 if packed else 2);i=12
        for j in range(n):
            l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+l+8];w,h=struct.unpack_from('>II' if packed else '<II',c,40 if packed else 24);header=len(c)-((w+7)//8*8)*((h+7)//8*8)//2
            assert header==(128 if packed else 100) and h in (128,448,48)
            from home_raster_work import prove
            original_chunk=bytes(c)
            for key,rect,excluded in regions(name,j):
                prove('warning',key,name,j,raw,original_chunk,rect,excluded)
                print(name,j,key,change(c,w,h,header,key,rect,excluded,rows[key]))
            b[i:i+l+8]=c;i+=l+8
        assert i==len(b);(DST/name).write_bytes(gzip.compress(b,compresslevel=9,mtime=0) if packed else b)
if __name__=='__main__':build()
