"""Source-bounded safety-screen text overlay. CMPR blocks outside text-only rects stay byte-exact."""
import csv,collections,os
from PIL import Image,ImageDraw,ImageFont
import stpl

def block_offsets(w,h,offset,box):
    x0,y0,x1,y1=box
    assert all(n%4==0 for n in box) and 0<=x0<x1<=w and 0<=y0<y1<=h
    tw=(w+7)//8
    return [offset+((y//8)*tw+x//8)*32+((y%8)//4*2+(x%8)//4)*8
            for y in range(y0,y1,4) for x in range(x0,x1,4)]

def text_overlay(im,box,text,style):
    x0,y0,x1,y1=box;w,h=x1-x0,y1-y0
    region=im.crop(box)
    pixels=region.get_flattened_data()
    if style.startswith('gray'):
        assert all(a==255 and max(r,g,b)-min(r,g,b)<=12 for r,g,b,a in pixels),style
        color=(86,86,86,255);face='arial.ttf';base=23
    else:
        assert all(a==255 and not (r>g+8 and g>b+8) for r,g,b,a in pixels),style
        color=(0,172,217,255);face='arialbd.ttf';base=24
    factor=.75 if style.endswith('wide') else 1
    lines=text.split('\n')
    for size in range(base,10,-1):
        font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts',face),size)
        lineh=size+2
        if max(font.getlength(t)*factor for t in lines)<=w-4 and lineh*len(lines)<=h-2:break
    assert size>=15
    cover=Image.new('RGBA',(w,h),'white')
    for j,t in enumerate(lines):
        mask=Image.new('RGBA',(max(1,int(font.getlength(t))+6),lineh),(255,255,255,0));draw=ImageDraw.Draw(mask)
        draw.text((1,-font.getbbox(t)[1]),t,font=font,fill=color)
        if factor!=1:mask=mask.resize((round(mask.width*factor),lineh),Image.Resampling.LANCZOS)
        cover.alpha_composite(mask,(2,j*lineh+1))
    im.paste(cover,box)

def build_strap():
    grouped=collections.defaultdict(list)
    for r in csv.DictReader((stpl.ROOT/'ceviri/strap_labels.csv').open(encoding='utf-8-sig',newline='')):
        grouped[r['bank']].append(r)
    for name,rows in grouped.items():
        raw=stpl.decompress((stpl.SOURCE/name).read_bytes());out=bytearray(raw);infos=stpl.entries(raw)
        for idx in sorted({int(r['texture']) for r in rows}):
            info=infos[idx];_,w,h,fmt,off,size=info;assert fmt==14
            src=raw[off:off+size];im=stpl.decode(raw,info);blocks=set()
            for r in rows:
                if int(r['texture'])!=idx:continue
                assert stpl.sha(src)==r['source_sha256']
                box=tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
                from native_work import image
                def make():
                    copy=im.copy();text_overlay(copy,box,r['TR'],r['style']);return copy.crop(box),{}
                overlay,_=image('strap',dict(r),make);im.paste(overlay,box);blocks.update(block_offsets(w,h,off,box))
            enc=stpl.cmpr_encode(im);assert len(enc)==size
            for b in blocks:out[b:b+8]=enc[b-off:b-off+8]
        result=stpl.compress(bytes(out));assert stpl.decompress(result)==bytes(out)
        dest=stpl.PATCH/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(result)
    return set(grouped)

if __name__=='__main__':print('STRAP',build_strap())
