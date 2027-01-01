"""Fixed-size native CMPR license text areas; logos and all nontext blocks remain original."""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from dirt_codec import ROOT,SOURCE,chunks
from strap import tiledecode,tileencode
TARGET='UI/licence_EN.dat'
SHA='229b5c5d7a455673b79083ec6141b0a495732a624a943966cee62ea6ac0cdf9b'
def rows():
    with (ROOT/'ceviri/licence.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def wrap(f,text,maxwidth):
    result=[]
    for paragraph in text.splitlines():
        line=''
        for word in paragraph.split():
            test=(line+' '+word).strip()
            if line and f.getlength(test)>maxwidth:result.append(line);line=word
            else:line=test
        if line:result.append(line)
    return result
def render(w,h,text):
    scale=3
    for size in range(14,9,-1):
        f=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size*scale);lh=(size+2)*scale;lines=wrap(f,text,(w-26)*scale)
        if len(lines)*lh<=(h-4)*scale and max(f.getlength(t) for t in lines)<=(w-26)*scale:break
    assert size>=10 and len(lines)*lh<=(h-4)*scale
    canvas=Image.new('RGB',(w*scale,h*scale),'black');d=ImageDraw.Draw(canvas);y=(h*scale-len(lines)*lh)//2
    for t in lines:
        x=(w*scale-f.getlength(t))/2;box=f.getbbox(t);d.text((x,y-box[1]),t,font=f,fill='white');y+=lh
    print('license',size,'px',len(lines),'lines');return canvas.resize((w,h),Image.Resampling.LANCZOS)
def build_licence(root):
    original=(SOURCE/'licence_EN.dat').read_bytes();assert hashlib.sha256(original).hexdigest()==SHA
    c=chunks(original);assert len(c)==1 and c[0][0]==b'PTEX';b=c[0][1];out=bytearray(original)
    for r in rows():
        i=int(r['texture']);key,fmt,w,h,pw,ph,o,fx,fy,z=struct.unpack_from('>II4H4I',b,12+i*32)
        assert fmt==0 and (w,h)==(pw,ph)==(640,480) and r['hash']==f'{key:08x}' and hashlib.sha256(b[o:o+w*h//2]).hexdigest()==r['sha256']
        x0,y0,x1,y1=(int(r[k]) for k in ('x0','y0','x1','y1'));assert (x0,y0,x1,y1)==((0,24,640,352) if i==0 else (0,56,640,304))
        from native_system import cmpr_image
        im=cmpr_image('licence',r,(key,fmt,w,h,pw,ph,o,fx,fy,z),b[o:o+z])
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                k=o+32*((y//8)*80+x//8);old=tiledecode(b[k:k+32]);new=im.crop((x-x0,y-y0,x-x0+8,y-y0+8))
                assert all(max(v)-min(v)<=12 for v in old.get_flattened_data())
                if old.convert('L').getextrema()[1]<=30 and new.convert('L').getextrema()[1]<=10:continue
                out[16+k:16+k+32]=tileencode(new,(0,0,0))
    dest=root/'R69P36/files'/TARGET;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out);return TARGET
