"""RGB5A3 text-only panel patches; every native pixel outside approved ROI is retained."""
import csv,collections,os,struct
from PIL import Image,ImageDraw,ImageFont
import stpl

def word(c):
    r,g,b,a=c
    if a>=250:return 0x8000|round(r*31/255)<<10|round(g*31/255)<<5|round(b*31/255)
    return round(a*7/255)<<12|round(r/17)<<8|round(g/17)<<4|round(b/17)

def pix_index(w,x,y,off):
    return off+((y//4)*((w+3)//4)+x//4)*32+((y%4)*4+x%4)*2

def draw_label(src,box,text,style):
    x0,y0,x1,y1=box;w,h=x1-x0,y1-y0
    if style=='bubble':
        # The native speech bubble is semitransparent white (5FFF).
        crop=src.crop(box);p=crop.get_flattened_data()
        assert sum(c==(255,255,255,182) for c in p)>len(p)*.25
        assert all(not (r>g+12 and g>b+12) for r,g,b,a in p),'art intersects'
        canvas=Image.new('RGBA',(w,h),(255,255,255,182))
        stroke=3;inner=(223,249,255,255);outline=(0,0,0,255);maxsize=30
    else:
        assert style=='title' and box==(0,0,*src.size)
        canvas=Image.new('RGBA',(w,h),(0,0,0,0));stroke=3;inner=(255,239,0,255);outline=(53,18,0,255);maxsize=38
    for size in range(maxsize,10,-1):
        font=ImageFont.truetype(os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf'),size)
        left,top,right,bottom=font.getbbox(text,stroke_width=stroke+2)
        if right-left<=w-4 and bottom-top<=h-3:break
    assert size>=15
    x=(w-right+left)//2-left;y=(h-bottom+top)//2-top-1
    ink=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(ink)
    if style=='title':d.text((x,y),text,font=font,fill=inner,stroke_width=stroke+2,stroke_fill='white')
    else:d.text((x+2,y+2),text,font=font,fill=(128,128,128,218),stroke_width=stroke,stroke_fill=(128,128,128,218))
    d.text((x,y),text,font=font,fill=inner,stroke_width=stroke,stroke_fill=outline)
    canvas.alpha_composite(ink)
    return canvas


def gradient_patch(raw,data,info,r):
    _,w,h,fmt,off,n=info
    x0,y0,x1,y1=(int(r[k]) for k in ('x0','y0','x1','y1'))
    d0,d1=int(r['donor_y0']),int(r['donor_y1'])
    src=stpl.decode(raw,info)
    split=int(r.get('donor_split') or 0);d20=int(r.get('donor2_y0') or 0);d21=int(r.get('donor2_y1') or 0)
    donor_y=lambda x:d20 if split and x>=split else d0
    end=lambda x:d21 if split and x>=split else d1
    bg={x:src.getpixel((x,donor_y(x))) for x in range(x0,x1)}
    assert all(src.getpixel((x,y))==bg[x] and bg[x][3]==255 and max(bg[x][:3])-min(bg[x][:3])>=30 for x in bg for y in range(donor_y(x),end(x)+1))
    diff={(x,y) for x in bg for y in range(y0,y1) if src.getpixel((x,y))!=bg[x]}
    seen=set();remove=set();edge=set()
    for v in diff:
        if v in seen:continue
        comp=[];todo=[v];seen.add(v);touch=False
        while todo:
            x,y=todo.pop();comp.append((x,y));touch|=x in (x0,x1-1) or y in (y0,y1-1)
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    a=(x+dx,y+dy)
                    if a in diff and a not in seen:todo.append(a);seen.add(a)
        (edge if touch else remove).update(comp)
    assert len(remove)==int(r['mask_pixels'])
    # Native donor rows are identical per column. Copy native donor words for old text.
    for x,y in remove:
        dest=pix_index(w,x,y,off);don=pix_index(w,x,donor_y(x),off);data[dest:dest+2]=raw[don:don+2]
    # Locate text within the measured original body region, not over the decorative banners.
    bx0=min(x for x,y in remove);by0=min(y for x,y in remove);bx1=max(x for x,y in remove)+1;by1=max(y for x,y in remove)+1
    from native_work import image
    def make():
        lines=r['TR'].split('\n');width=bx1-bx0;height=by1-by0
        face=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf')
        for size in range(20,12,-1):
            font=ImageFont.truetype(face,size);lh=size+4
            if max(font.getlength(t)+6 for t in lines)<=width and lh*len(lines)<=height:break
        assert size>=14
        ink=Image.new('RGBA',(w,h),(0,0,0,0));draw=ImageDraw.Draw(ink)
        yy=by0+(height-lh*len(lines))//2
        for line in lines:
            x=bx0+(width-font.getlength(line))/2
            draw.text((round(x),yy-font.getbbox(line)[1]),line,font=font,fill='white',stroke_width=2,stroke_fill=(30,19,42,255))
            yy+=lh
        return ink.crop((x0,y0,x1,y1)),{}
    overlay,_=image('caution',dict(r),make);ink=Image.new('RGBA',(w,h));ink.paste(overlay,(x0,y0))
    bbox=ink.getbbox();assert bbox
    for y in range(bbox[1],bbox[3]):
        for x in range(bbox[0],bbox[2]):
            c=ink.getpixel((x,y))
            if c[3]==0:continue
            assert x0<=x<x1 and y0<=y<y1 and (x,y) not in edge
            assert (x,y) in remove or src.getpixel((x,y))==bg[x]
            a=c[3];base=bg[x];new=tuple(round((c[k]*a+base[k]*(255-a))/255) for k in range(3))+(255,)
            struct.pack_into('>H',data,pix_index(w,x,y,off),word(new))

def row_gradient_patch(raw,data,info,r):
    import collections
    _,w,h,fmt,off,n=info
    x0,y0,x1,y1=(int(r[k]) for k in ('x0','y0','x1','y1'))
    src=stpl.decode(raw,info)
    def donor_ranges(y):
        if int(r.get('donor_split') or 0) and y>=int(r['donor_split']):
            return ((int(r['donor2_y0']),int(r['donor2_y1'])),(int(r['other2_x0']),int(r['other2_x1'])))
        return ((int(r['donor_y0']),int(r['donor_y1'])),(int(r['other_x0']),int(r['other_x1'])))
    def native(x,y):
        i=pix_index(w,x,y,off);return raw[i:i+2]
    bg={};rawbg={}
    for y in range(y0,y1):
        spans=donor_ranges(y);x=spans[0][0];bg[y]=src.getpixel((x,y));rawbg[y]=native(x,y)
        assert bg[y][3]>=218 and max(bg[y][:3])-min(bg[y][:3])>=30
        assert all(native(z,y)==rawbg[y] for lo,hi in spans for z in range(lo,hi+1))
    diff={(x,y) for y in bg for x in range(x0,x1) if native(x,y)!=rawbg[y]}
    edge={q for q in diff if q[0] in (x0,x1-1) or q[1] in (y0,y1-1)}
    queue=collections.deque(edge)
    while queue:
        x,y=queue.popleft()
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                q=(x+dx,y+dy)
                if q in diff and q not in edge:edge.add(q);queue.append(q)
    remove=diff-edge;assert len(remove)==int(r['mask_pixels'])
    for x,y in remove:
        dest=pix_index(w,x,y,off);data[dest:dest+2]=rawbg[y]
    bx0=min(x for x,y in remove);by0=min(y for x,y in remove)
    bx1=max(x for x,y in remove)+1;by1=max(y for x,y in remove)+1
    width,height=bx1-bx0,by1-by0
    from native_work import image
    def make():
        lines=r['TR'].split('\n');face=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf')
        for size in range(23,12,-1):
            font=ImageFont.truetype(face,size);lh=size+4
            if max(font.getlength(t)+6 for t in lines)<=width and lh*len(lines)<=height-4:break
        assert size>=14
        ink=Image.new('RGBA',(w,h),(0,0,0,0));draw=ImageDraw.Draw(ink)
        yy=by0+(height-lh*len(lines))//2
        for line in lines:
            x=bx0+(width-font.getlength(line))/2
            draw.text((round(x),yy-font.getbbox(line,stroke_width=2)[1]),line,font=font,fill='white',stroke_width=2,stroke_fill=(20,20,27,255));yy+=lh
        return ink.crop((x0,y0,x1,y1)),{}
    overlay,_=image('caution',dict(r),make);ink=Image.new('RGBA',(w,h));ink.paste(overlay,(x0,y0))
    bbox=ink.getbbox();assert bbox
    for y in range(bbox[1],bbox[3]):
        for x in range(bbox[0],bbox[2]):
            c=ink.getpixel((x,y))
            if c[3]==0:continue
            assert x0<=x<x1 and y0<=y<y1 and (x,y) not in edge,(r['texture'],x,y,bbox)
            assert (x,y) in remove or native(x,y)==rawbg[y]
            a=c[3]/255;base=bg[y];ba=base[3]/255;oa=a+ba*(1-a)
            new=tuple(round((c[k]*a+base[k]*ba*(1-a))/oa) for k in range(3))+(round(255*oa),)
            struct.pack_into('>H',data,pix_index(w,x,y,off),word(new))



def transparent_label(src,box,text,style):
    x0,y0,x1,y1=box; w,h=x1-x0,y1-y0
    source=src.crop(box)
    assert source.getchannel('A').getextrema()==(0,255)
    original=source.getbbox()
    assert original and original[2]-original[0]>12
    # Transparent atlas cells contain lettering only. Controller icons are excluded by exact x bounds.
    atlas=style.startswith('atlas_')
    colors={'orange':'#ff9200','green':'#1ce500','red':'#f43030','teal':'#00bfab','violet':'#9479ff','blue':'#19baff','mirror':'#ffd600'}
    color=colors[style.split('_')[1]]
    face=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf')
    margin=1
    for size in range(26,10,-1):
        font=ImageFont.truetype(face,size); bb=font.getbbox(text,stroke_width=3)
        if bb[2]-bb[0]<=w-2*margin and bb[3]-bb[1]<=h-2*margin:break
    assert size>=14
    ink=Image.new('RGBA',(w,h),(0,0,0,0));d=ImageDraw.Draw(ink)
    xx=(w-bb[2]+bb[0])//2-bb[0];yy=(h-bb[3]+bb[1])//2-bb[1]
    d.text((xx,yy),text,font=font,fill=color,stroke_width=3,stroke_fill='white')
    if not atlas:d.text((xx,yy),text,font=font,fill=color,stroke_width=2,stroke_fill='black')
    if style.endswith('mirror'):ink=ink.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    assert ink.getbbox()
    return ink

def rgba_index(w,x,y,off):
    base=off+((y//4)*((w+3)//4)+x//4)*64+((y%4)*4+x%4)*2
    return base,base+32

def transparent_patch(raw,data,info,r,rect):
    _,w,h,fmt,off,n=info
    x0,y0,x1,y1=rect
    source=stpl.decode(raw,info)
    from native_work import image
    overlay,_=image('caution',dict(r),lambda:(transparent_label(source,rect,r['TR'],r['style']),{}))
    for y in range(y0,y1):
        for x in range(x0,x1):
            r,g,b,a=overlay.getpixel((x-x0,y-y0))
            if fmt==5:struct.pack_into('>H',data,pix_index(w,x,y,off),word((r,g,b,a)))
            elif fmt==6:
                ar,gb=rgba_index(w,x,y,off)
                data[ar:ar+2]=bytes((a,r));data[gb:gb+2]=bytes((g,b))
            else:raise ValueError('format')

def build_caution(only=None):
    groups=collections.defaultdict(list)
    for r in csv.DictReader((stpl.ROOT/'ceviri/caution_labels.csv').open(encoding='utf-8-sig',newline='')):groups[r['bank']].append(r)
    for name,rows in groups.items():
        if only is not None and name not in only:continue
        raw=stpl.decompress((stpl.SOURCE/name).read_bytes());data=bytearray(raw);infos=stpl.entries(raw)
        for r in rows:
            info=infos[int(r['texture'])];_,w,h,fmt,off,n=info
            assert fmt==(6 if r['style'].startswith('atlas_') else 5) and stpl.sha(raw[off:off+n])==r['source_sha256']
            rect=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));x0,y0,x1,y1=rect
            assert 0<=x0<x1<=w and 0<=y0<y1<=h
            if r['style'].startswith(('transparent_','atlas_')):
                transparent_patch(raw,data,info,r,rect);continue
            if r['style']=='gradient_row':
                row_gradient_patch(raw,data,info,r);continue
            if r['style']=='gradient':
                gradient_patch(raw,data,info,r);continue
            from native_work import image
            overlay,_=image('caution',dict(r),lambda:(draw_label(stpl.decode(raw,info),rect,r['TR'],r['style']),{}))
            for y in range(y0,y1):
                for x in range(x0,x1):
                    loc=pix_index(w,x,y,off);struct.pack_into('>H',data,loc,word(overlay.getpixel((x-x0,y-y0))))
        result=stpl.compress(bytes(data));assert stpl.decompress(result)==bytes(data)
        dest=stpl.PATCH/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(result)
    return set(groups)

if __name__=='__main__':print('CAUTION',build_caution())
