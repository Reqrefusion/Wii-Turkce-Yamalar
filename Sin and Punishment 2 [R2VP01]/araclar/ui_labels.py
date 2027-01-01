"""Four source-native, text-only ordinary confirmation/score labels; all mip and art boundaries retained."""
import csv,struct,collections
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import opening_subtitles as O
import native_editable as E
G=Path(__file__).resolve().parents[1]
def rows():
    return list(csv.DictReader((G/'ceviri/ui_labels.csv').open(encoding='utf8',newline='')))
def filename(n):return 'label_'+n.lower()+'.bin'
def native(w,fmt,x,y):return ((y//4)*(w//4)+x//4)*(64 if fmt==6 else 32)+(y%4*4+x%4)*2
def render(text,w,h,size):
    scale=4;font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size*scale)
    z=font.getbbox(text,stroke_width=scale);tw,th=z[2]-z[0],z[3]-z[1]
    masks=[]
    for stroke in (scale,0):
        im=Image.new('L',(tw+scale*2,th+scale*2));ImageDraw.Draw(im).text((scale-z[0],scale-z[1]),text,font=font,fill=255,stroke_width=stroke,stroke_fill=255)
        width=min(w,round(im.width/scale));height=min(h,round(im.height/scale));assert width>=round(im.width/scale*.55)
        im=im.resize((width,height),Image.Resampling.LANCZOS);out=Image.new('L',(w,h));out.paste(im,((w-width)//2,(h-height)//2));masks.append(out)
    return masks
def apply(part,w,h,fmt,roi,text,size):
    x,y,X,Y=roi;ww,hh=X-x,Y-y
    am,im=render(text,ww,hh,size)
    for yy in range(hh):
        for xx in range(ww):
            p=native(w,fmt,x+xx,y+yy);a=am.getpixel((xx,yy));i=min(a,im.getpixel((xx,yy)))
            if fmt==3:
                if a or part[p]:part[p:p+2]=bytes((a,i))
            else:
                if not a and not part[p]:continue
                if a:
                    t=i/a;rgb=tuple(round(u+(255-u)*t) for u in (35,52,70))
                else:rgb=(35,52,70)
                part[p:p+2]=bytes((a,rgb[0]));part[p+32:p+34]=bytes(rgb[1:])
def hud_masks(text,w,h,size,stroke=2,left=False):
    scale=4;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',size*scale)
    z=font.getbbox(text,stroke_width=stroke);tw,th=z[2]-z[0],z[3]-z[1];out=[]
    for st in (stroke,0):
        im=Image.new('L',(tw+scale*2,th+scale*2))
        ImageDraw.Draw(im).text((scale-z[0],scale-z[1]),text,font=font,fill=255,stroke_width=st,stroke_fill=255)
        ww=min(w,round(im.width/scale));hh=min(h,round(im.height/scale));assert ww>=round(im.width/scale*.55)
        im=im.resize((ww,hh),Image.Resampling.LANCZOS);dst=Image.new('L',(w,h))
        dst.paste(im,(0 if left else (w-ww)//2,(h-hh)//2));out.append(dst)
    return out

def hud_text(part,w,h,roi,text,frame,size):
    # Text-only source frames: original two role colors and red/green alert accents.
    x,y,X,Y=roi;ww,hh=X-x,Y-y;base=(35,52,70)
    if frame in (1,3):
        assert (ww,hh)==(136,32) and text[0]=='K'
        a,k=hud_masks(text[0],22,32,30,3);b,l=hud_masks(text[1:],114,23,20,2,True)
        hue=(255,182,138) if frame==1 else (221,153,254)
    else:
        assert frame in (13,14) and hh==16
        a,k=hud_masks(text,ww,hh,size,2);hue=(230,80,80) if frame==13 else (90,220,150)
    for yy in range(hh):
        for xx in range(ww):
            if frame in (1,3):
                if xx<22:av=a.getpixel((xx,yy));iv=k.getpixel((xx,yy));hi=hue
                elif 1<=yy<24:av=b.getpixel((xx-22,yy-1));iv=l.getpixel((xx-22,yy-1));hi=(255,255,255)
                else:av=iv=0;hi=(255,255,255)
                bg=base
            else:
                av=a.getpixel((xx,yy));iv=k.getpixel((xx,yy));hi=(255,255,255)
                blend=max(0,1-abs(yy-7.5)/3)*.4
                bg=tuple(round(c+(u-c)*blend) for c,u in zip(base,hue))
            p=native(w,6,x+xx,y+yy)
            if not av and not part[p]:continue
            t=min(av,iv)/av if av else 0
            rgb=tuple(round(c+(u-c)*t) for c,u in zip(bg,hi))
            part[p:p+2]=bytes((av,rgb[0]));part[p+32:p+34]=bytes(rgb[1:])


def alpha_label(part,w,roi,text,frame,member,target_width):
    # Five source-proven static menu labels. Native GX RGB is flat; only alpha is changed.
    x,y,X,Y=roi;ww,hh=X-x,Y-y;inverse=member=='MSICON04EEN' and frame in (8,11)
    scale=4;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',48)
    box=font.getbbox(text);im=Image.new('L',(box[2]-box[0]+4,box[3]-box[1]+4));ImageDraw.Draw(im).text((2-box[0],2-box[1]),text,font=font,fill=255)
    im=im.crop(im.getbbox());assert target_width<=ww and hh>=9
    mask=im.resize((target_width,min(hh,10)),Image.Resampling.LANCZOS)
    m=Image.new('L',(ww,hh));m.paste(mask,((ww-target_width)//2 if inverse else 0,(hh-mask.height)//2))
    expected=(47,36,32) if inverse else ((76,68,41) if member=='MSICON04EEN' else (69,73,77))
    for yy in range(hh):
        for xx in range(ww):
            p=native(w,6,x+xx,y+yy)
            assert (part[p+1],part[p+32],part[p+33])==expected and part[p]<=110
            a=round(m.getpixel((xx,yy))*110/255)
            part[p]=110-a if inverse else a

def build(source):
    rr=rows();assert len(rr)==13
    src=source/'files/texture_eu.arc'
    by=collections.defaultdict(list)
    for r in rr:by[r['member']].append(r)
    out=[]
    with src.open('rb') as f:
        idx=O.index(f);assert len(idx)==555
        for n,group in by.items():
            off,b=O.member(f,idx,n);assert b[:4]==b'bres' and b[128:132]==b'TEX0'
            w,h,fmt,l=struct.unpack_from('>HHII',b,156);dat=128+struct.unpack_from('>I',b,144)[0]
            assert dat==192 and (n,w,h,fmt,l) in (('M_FONT02EU',512,128,3,2),('MENU02EEN',256,128,6,1),('MSICON04EEN',256,512,6,1),('M_ICON03EEN',512,512,6,1))
            stride=2 if fmt==3 else 4;p=dat;parts=[]
            for i in range(l):
                W,H=w>>i,h>>i;size=W*H*stride;part=bytearray(b[p:p+size]);p+=size
                for r in group:
                    assert O.sha(b)==r['source_sha256']
                    with (source/'files'/r['archive']).open('rb') as a:_,spr=O.member(a,O.index(a),r['sprite'])
                    assert O.sha(spr)==r['sprx_sha256'];frame=int(r['frame']);q=struct.unpack_from('>I',spr,24)[0]+40*frame
                    _,_,u,v,_,_,U,V=struct.unpack_from('>8f',spr,q+8);box=tuple(round(k) for k in (u*w,v*h,U*w,V*h));assert box==tuple(map(int,r['box'].split()))
                    assert spr[:4]==b'SPRX' and frame<spr[5] and spr[q:q+2]==b'\0(' and spr[32+16*spr[q+2]:48+16*spr[q+2]].split(b'\0')[0].decode().upper()==n+'.TGA'
                    roi=tuple(map(int,r['mip_roi' if i else 'roi'].split()));x,y,X,Y=roi
                    assert box[0]>>i<=x<X<=box[2]>>i and box[1]>>i<=y<Y<=box[3]>>i
                    if E.use_saved():
                        E.apply_ui(part,W,H,fmt,roi,r,i)
                    elif n=='MENU02EEN' and frame in (1,3,13,14):
                        assert fmt==6 and i==0 and roi==box
                        hud_text(part,W,H,roi,r['TR'],frame,int(r['size']))
                    elif n in ('MSICON04EEN','M_ICON03EEN'):
                        assert fmt==6 and i==0
                        alpha_label(part,W,roi,r['TR'],frame,n,int(r['size']))
                    else:apply(part,W,H,fmt,roi,r['TR'],max(6,int(r['size'])>>i))
                parts.append(bytes(part))
            out.append((n,off+dat,b''.join(parts)))
    return out,len(rr)
