"""Validate the localized strap tile data without invoking the producer."""
import struct,io,csv
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import chunks,G

REGIONS={"strap_640x480_English.bmp":((52,40,596,100),(349,70,636,170)),"strap_16_9_853x480_English.bmp":((156,40,704,100),(465,70,752,170))}

def name(b,p,s):
    a=b[p+12:p+s];return a[1:1+a[0]].rstrip(b"\0").decode("ascii")

def tile_data(b,p,s,t):
    a=list(chunks(b,p+s,p+t)); assert len(a)==1
    c,o,z,l=a[0];assert c==0x19002 and z==l
    size=struct.unpack_from("<I",b,o+12)[0];r=b[o+16:o+z];assert size==len(r)
    return r

def expected_drawings(a,aa,n,source):
    # Read editable source/translation manifest independently of the builder.
    with (G/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==2 and [r['region'] for r in rows]==['heading','body']
    assert [r['EN'] for r in rows]==['Reminder:\nSecurely fasten the wrist strap as shown.','When using a controller\nconnected to the Wii Remote,\nput the wrist strap through\nthe connector hook.']
    assert all(set(r['texture'].split('|'))==set(REGIONS) for r in rows)
    assert [r['codec'] for r in rows]==['DDS DXT1','PNG CI8'] and not rows[0]['emphasis']
    head,body=[r['TR'].splitlines() for r in rows];em=rows[1]['emphasis']
    assert len(head)==2 and len(body)==3 and em and body[2].startswith(em) and all(head+body)
    layers=[[],[]]
    for i,p,s,t in aa:
        raw=tile_data(a,p,s,t);im=Image.open(io.BytesIO(raw)).convert('RGBA');layer=0 if raw.startswith(b'DDS ') else 1
        layers[layer].append(ImageOps.flip(im) if layer==0 else im)
    drawings=[]
    for layer,imgs in enumerate(layers):
        canvas=Image.new('RGBA',(sum(im.width for im in imgs),256));off=0
        for im in imgs:canvas.paste(im,(off,0));off+=im.width
        drawings.append(canvas)
    from native_work import strap_apply
    return strap_apply(n,drawings,source)

def verify(a,b,p,s,t,q,v,w):
    n=name(a,p,s);assert n in REGIONS and n==name(b,q,v) and a[p+12:p+s]==b[q+12:q+v]
    aa=list(chunks(a,p+s,p+t));bb=list(chunks(b,q+v,q+w));assert len(aa)==len(bb)==(10 if '16_9' in n else 8)
    offset=[0,0];counts=[0,0];npix=0;drawings=expected_drawings(a,aa,n,a[p:p+t])
    for (i,x,z,l),(j,y,zz,ll) in zip(aa,bb):
        assert i==j==0x19001 and a[x+12:x+z]==b[y+12:y+zz]
        old=tile_data(a,x,z,l);new=tile_data(b,y,zz,ll);aimg=Image.open(io.BytesIO(old));bimg=Image.open(io.BytesIO(new));aimg.load();bimg.load();assert aimg.size==bimg.size and aimg.mode==bimg.mode
        layer=0 if old[:4]==b'DDS ' else 1; width,height=aimg.size;assert height==256
        candidate=drawings[layer].crop((offset[layer],0,offset[layer]+width,height));r=REGIONS[n][layer];left=max(0,r[0]-offset[layer]);right=min(width,r[2]-offset[layer]);offset[layer]+=width
        if left>=right:assert old==new;continue
        top,bottom=r[1],r[3]
        if layer==0:
            assert old[:128]==new[:128] and len(old)==len(new) and old[84:88]==b'DXT1'; top,bottom=256-bottom,256-top;pitch=width//4*8
            f=io.BytesIO();ImageOps.flip(candidate).save(f,format="DDS",pixel_format="DXT1");native=f.getvalue();assert len(native)==len(new)
            for yy in range(height//4):
                for xx in range(width//4):
                    off=128+yy*pitch+xx*8
                    if not(left<=xx*4<right and top<=yy*4<bottom): assert old[off:off+8]==new[off:off+8]
                    else:assert native[off:off+8]==new[off:off+8]
        else:
            assert aimg.getpalette()==bimg.getpalette() and aimg.info.get('transparency')==bimg.info.get('transparency')
            source_rgba=aimg.convert('RGBA');palette=aimg.getpalette();trans=aimg.info.get('transparency',b'');alpha=[255]*256
            if isinstance(trans,int):alpha[trans]=0
            else:alpha[:len(trans)]=trans
            colors=[tuple(palette[i:i+3])+(alpha[i//3],) for i in range(0,len(palette),3)];cache={}
            for yy in range(top,bottom):
                for xx in range(left,right):
                    pixel=candidate.getpixel((xx,yy));before=aimg.getpixel((xx,yy));after=bimg.getpixel((xx,yy))
                    if source_rgba.getpixel((xx,yy))==pixel:assert before==after
                    else:
                        if pixel not in cache:cache[pixel]=min(range(len(colors)),key=lambda i:sum((a-b)**2 for a,b in zip(pixel,colors[i])))
                        assert after==cache[pixel],(n,xx,yy)
        ap=aimg.load();bp=bimg.load();changes=0
        for yy in range(height):
            for xx in range(width):
                if ap[xx,yy]==bp[xx,yy]:continue
                assert left<=xx<right and top<=yy<bottom,(n,layer,xx,yy)
                changes+=1
        counts[layer]+=changes;npix+=changes
    assert all(c>100 for c in counts);print('STRAP HATA 0',n,'changed native pixels',counts)
    return npix
