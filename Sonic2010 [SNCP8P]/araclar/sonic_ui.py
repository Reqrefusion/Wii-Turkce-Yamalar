import csv,hashlib,struct
from collections import defaultdict
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from colours_codec import u8
import sonic_rgb as RGB
import native_editable as E
def read_rows(root):
    rows=defaultdict(list)
    for row in csv.DictReader((root/'ceviri'/'ui_labels.csv').open(encoding='utf-8-sig',newline='')):
        for key in ('index','x','y','w','h'):row[key]=int(row[key])
        rows[row['archive']].append(row)
    return rows
def render(r):
    w,h=r['w'],r['h']; outline=r['style']=='outline'
    font=ImageFont.truetype(str(Path('C:/Windows/Fonts')/('arialbd.ttf' if outline or r['style']=='language' else 'impact.ttf')),160)
    stroke=8 if outline else 0
    x,y,X,Y=font.getbbox(r['TR'],stroke_width=stroke)
    img=Image.new('LA',(X-x,Y-y),(0,0));draw=ImageDraw.Draw(img)
    draw.text((-x,-y),r['TR'],font=font,fill=(255,255),stroke_width=stroke,stroke_fill=(0,255))
    neww=min(w,max(1,round(img.width*h/img.height*1.15)))
    img=img.resize((neww,h),Image.Resampling.LANCZOS)
    out=Image.new('LA',(w,h),(0,0));out.paste(img,((w-neww)//2,0));return out
def patch_archive(data,name,rows):
    result=bytearray(data);members={n:(o,l) for n,o,l,_ in u8(data)};count=0;checked=set();edited=set()
    for r in rows[name]:
        o,l=members[r['member']];magic,num,t=struct.unpack_from('>III',data,o);assert magic==0x20af30
        ih,pa=struct.unpack_from('>II',data,o+t+r['index']*8);h,w,fmt,off=struct.unpack_from('>HHII',data,o+ih)
        assert fmt in (2,5)
        assert (fmt==5)==(r['style'] in ('hud','hud_white','hud_red','record','clear_banner') or r['style'].startswith('rating_'))
        n=((h+3)//4)*((w+(3 if fmt==5 else 7))//(4 if fmt==5 else 8))*32; key=(o,r['index'])
        if key not in checked:
            assert hashlib.sha256(data[o+off:o+off+n]).hexdigest()==r['source_sha'];checked.add(key)
        assert r['x']+r['w']<=w and r['y']+r['h']<=h
        if r['EN']==r['TR']:
            assert fmt==2
            src=Image.new('LA',(r['w'],r['h']));px=src.load()
            for sy in range(r['h']):
                for sx in range(r['w']):
                    x=r['x']+sx;y=r['y']+sy
                    p=o+off+((y//4)*((w+7)//8)+x//8)*32+(y%4)*8+x%8
                    v=data[p];px[sx,sy]=((v&15)*17,(v>>4)*17)
            im=E.get(r,w,h,fmt,off,lambda:src)
            assert im.tobytes()==src.tobytes(),('source-preserved label must retain original IA4 pixels',r)
        else:im=E.get(r,w,h,fmt,off,lambda:RGB.render(r) if fmt==5 else render(r))
        before=after=0
        for yy in range(r['h']):
            for xx in range(r['w']):
                x=r['x']+xx;y=r['y']+yy
                if fmt==5:
                    pos=RGB.pos(o+off,w,x,y)
                    assert pos not in edited and pos+1 not in edited;edited.update((pos,pos+1))
                    old=struct.unpack_from('>H',data,pos)[0];new=RGB.pack(im.getpixel((xx,yy)))
                    oa,na=RGB.alpha(old),RGB.alpha(new);before+=bool(oa);after+=bool(na)
                    if na or oa:struct.pack_into('>H',result,pos,new)
                else:
                    pos=o+off+((y//4)*((w+7)//8)+x//8)*32+(y%4)*8+x%8
                    assert pos not in edited;edited.add(pos)
                    i,a=im.getpixel((xx,yy));a=(a+8)//17;i=(i+8)//17;old=data[pos]
                    before+=bool(old>>4);after+=bool(a)
                    if a or old>>4:result[pos]=(a<<4)|i
        assert before>0 and after>0
        count+=1
    return bytes(result),count
