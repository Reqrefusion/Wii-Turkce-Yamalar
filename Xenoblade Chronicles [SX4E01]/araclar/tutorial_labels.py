"""An editable, conservatively selected tutorial graphic overlay for English menu.pkb.

CMPR (GX_TF_CMPR) is four BC1-style 4x4 subblocks per 8x8 macroblock.
Only manually inventoried, aligned text rectangles are encoded. Source artwork,
controller glyphs, arrows, screenshots, frame borders, archive layout and every
outside subblock are copied byte-for-byte.
"""
import collections,csv,hashlib,math,re,struct,os
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from menu_audit import archives,tpl_header,decode_tpl,rgb565,SOURCE,TARGET
ROOT=Path(__file__).resolve().parents[1]
FONT=Path('C:/Windows/Fonts/arial.ttf')
TUTORIAL=re.compile(r'/arc/timg/[rc]ttrl_i\d{3}_\d{2}\.tpl$')
def sha(b):return hashlib.sha256(b).hexdigest()
def groups(root):
    rows=list(csv.DictReader((root/'ceviri/tutorial_labels.csv').open(encoding='utf8',newline='')))
    out={}
    for row in rows:
        assert row['EN'] and row['TR'] and row['EN']!=row['TR']
        w=tuple(map(int,row['roi'].split(',')))
        assert len(w)==4 and all(v%4==0 for v in w)
        assert 0<=w[0]<w[2]<=640 and 0<=w[1]<w[3]<=308
        assert row['style'] in ('black','gray','title','orange','orange_native','black_native','dialogue') and row['align'] in ('left','right','center')
        rs=out.setdefault(row['sha256'],[])
        for prior in rs:
            p=tuple(map(int,prior['roi'].split(',')))
            assert w[2]<=p[0] or p[2]<=w[0] or w[3]<=p[1] or p[3]<=w[1]
            assert prior['members']==row['members'] and prior['count']==row['count']
        rs.append(row)
    return out
def inventory(root,d):
    gs=groups(root);counts=collections.Counter();names=collections.defaultdict(list)
    for x,e,ar in archives(d):
        for name,(_,p,l) in ar.items():
            if not TUTORIAL.fullmatch(name):continue
            b=d[x+p:x+p+l];s=sha(b)
            if s not in gs:continue
            rs=gs[s]
            assert name in rs[0]['members'].split('|')
            assert tpl_header(b)[:3]==(640,308,14)
            counts[s]+=1;names[s].append(name)
            yield s,x+p,b,rs
    for s,rs in gs.items():
        assert counts[s]==int(rs[0]['count'])
        assert sorted(names[s])==sorted(rs[0]['members'].split('|'))
def pack565(p):
    r,g,b=p[:3]
    return (round(r*31/255)<<11)|(round(g*63/255)<<5)|round(b*31/255)
def compress4(pixels):
    assert len(pixels)==16 and all(p[3]==255 for p in pixels)
    # Farthest pair in RGB, quantized; evaluate the native 4-colour interpolation.
    cols=list(set(pixels))
    c0,c1=max(((a,b) for a in cols for b in cols),key=lambda q:sum((u-v)**2 for u,v in zip(q[0][:3],q[1][:3])))
    h,l=sorted((pack565(c0),pack565(c1)),reverse=True)
    if h==l:
        # Native opaque four-colour mode even for a solid block.
        if h==0:h=1
        else:l=h-1
    p0,p1=rgb565(h),rgb565(l)
    pal=[p0,p1,tuple((2*u+v)//3 for u,v in zip(p0,p1)),tuple((u+2*v)//3 for u,v in zip(p0,p1))]
    idx=[min(range(4),key=lambda j:sum((u-v)**2 for u,v in zip(px[:3],pal[j][:3]))) for px in pixels]
    return struct.pack('>HH',h,l)+bytes(sum(idx[y*4+x]<<(6-2*x) for x in range(4)) for y in range(4))
def draw_rich_region(im,row):
    box=tuple(map(int,row['roi'].split(',')));x,y,X,Y=box;cw,ch=X-x,Y-y
    assert row['style'] in ('orange','black','orange_native','black_native')
    assert all(p[3]==255 for p in im.crop(box).getdata())
    assert collections.Counter(im.crop(box).getdata()).most_common(1)[0][0][:3]==(0,0,0)
    t=row['TR'];assert t.count('{o}')==t.count('{/o}')
    S=4;shade=(238,238,238,255);orange=(255,113,36,255)
    if row['style'].endswith('_native'):
        source=collections.Counter(im.crop(box).getdata())
        candidates=[(n,p) for p,n in source.items() if p[0]>=144 and p[0]>=p[1]+36 and p[1]>=p[2]+10]
        assert candidates,(row['sha256'],row['roi'])
        orange=max(candidates)[1]
        whites=[(n,p) for p,n in source.items() if min(p[:3])>=180 and max(p[:3])-min(p[:3])<=20]
        if whites:shade=max(whites)[1]
    lines=[]
    for line in t.splitlines():
        parts=[];mark=row['style'].startswith('orange')
        for seg in re.split(r'({o}|{/o})',line):
            if seg=='{o}':mark=True
            elif seg=='{/o}':mark=False
            elif seg:parts.append((seg,orange if mark else shade))
        lines.append(parts)
    assert all(lines)
    probe=ImageDraw.Draw(Image.new('L',(1,1)))
    for px in range(int(row['px']),9,-1):
        font=ImageFont.truetype(str(FONT),px*S)
        metrics=[]
        for line in lines:
            string=''.join(s for s,c in line)
            bb=probe.textbbox((0,0),string,font=font)
            width=max(bb[2]-bb[0],font.getlength(string))
            metrics.append((bb,width))
        lineheight=max(b[3]-b[1] for b,w in metrics)+2*S
        height=lineheight*len(lines)-2*S
        width=max(w for b,w in metrics)
        if width<=(cw-3)*S and height<=(ch-2)*S:break
    assert width<=(cw-3)*S and height<=(ch-2)*S and px>=10,(row,width,height)
    high=Image.new('RGBA',(cw*S,ch*S),(0,0,0,255));draw=ImageDraw.Draw(high)
    yy=(ch*S-height)//2
    for line,(bb,w) in zip(lines,metrics):
        a=row['align'];xx=2*S if a=='left' else (cw*S-w-2*S if a=='right' else (cw*S-w)//2)
        for seg,color in line:
            draw.text((xx,yy-bb[1]),seg,font=font,fill=color)
            xx+=font.getlength(seg)
        yy+=lineheight
    return high.resize((cw,ch),Image.Resampling.LANCZOS)

def dialogue_background(im,box):
    """Source-proof for isolated solid dialogue text: all four edges are flat
    and opaque, matching the dominant native beige. Reject all controller glyph,
    portrait, wedge-border and artwork overlaps rather than extrapolate a mask."""
    crop=im.crop(box); pix=crop.load(); w,h=crop.size
    colors=collections.Counter(crop.getdata());bg,n=colors.most_common(1)[0]
    assert bg[3]==255 and 180<=bg[0]<=235 and 175<=bg[1]<=220 and 135<=bg[2]<=190
    assert n>=w*h*.40,(box,bg,n,w*h)
    def near(p):return p[3]==255 and max(abs(p[i]-bg[i]) for i in range(3))<=10
    # All perimeter pixels must be native background, not the source text itself.
    assert all(near(pix[x,y]) for y in range(h) for x in range(w) if x==0 or x==w-1 or y==0 or y==h-1),(box,bg,'edge')
    assert all(p[3]==255 for p in colors)
    return bg

def draw_dialogue(im,row):
    box=tuple(map(int,row['roi'].split(','))); x,y,X,Y=box;cw,ch=X-x,Y-y
    bg=dialogue_background(im,box);S=4
    colors={'brown':(74,60,32,255),'r':(238,64,38,255),'b':(42,46,161,255)}
    lines=[];active='brown'
    for line in row['TR'].splitlines():
        parts=[]
        for seg in re.split(r'({[rb]}|{/[rb]})',line):
            if seg in ('{r}','{b}'):assert active=='brown';active=seg[1]
            elif seg in ('{/r}','{/b}'):assert active==seg[2];active='brown'
            elif seg:parts.append((seg,active))
        assert parts;lines.append(parts)
    assert active=='brown'
    probe=ImageDraw.Draw(Image.new('L',(1,1)))
    for px in range(int(row['px']),9,-1):
        font=ImageFont.truetype(str(FONT),px*S)
        dims=[]
        for line in lines:
            plain=''.join(seg for seg,_ in line);bb=probe.textbbox((0,0),plain,font=font,stroke_width=S)
            dims.append((bb,max(font.getlength(plain)+2*S,bb[2]-bb[0])))
        lh=max(bb[3]-bb[1] for bb,w in dims)+S
        h=lh*len(lines)-S;w=max(w for bb,w in dims)
        if w<=(cw-3)*S and h<=(ch-2)*S:break
    assert w<=(cw-3)*S and h<=(ch-2)*S and px>=10,(row,w,h)
    high=Image.new('RGBA',(cw*S,ch*S),bg);draw=ImageDraw.Draw(high)
    yy=(ch*S-h)//2
    for line,(bb,w) in zip(lines,dims):
        xx=(2*S if row['align']=='left' else ((cw*S-w)//2+S if row['align']=='center' else cw*S-w-2*S))
        for seg,kind in line:
            draw.text((xx,yy-bb[1]),seg,font=font,fill=colors[kind],stroke_width=S if kind=='r' else 0,stroke_fill=(250,249,240,255))
            xx+=font.getlength(seg)
        yy+=lh
    return high.resize((cw,ch),Image.Resampling.LANCZOS)

def draw_region(im,row):
    if row['style']=='dialogue':return draw_dialogue(im,row)
    if row['style'].startswith('orange') or row['style']=='black_native' or '{o}' in row['TR']:return draw_rich_region(im,row)
    box=tuple(map(int,row['roi'].split(',')));x,y,X,Y=box;cw,ch=X-x,Y-y
    crop=im.crop(box)
    src=collections.Counter(crop.getdata())
    assert all(p[3]==255 for p in src),row
    style=row['style']
    bg=(0,0,0,255) if style=='black' else src.most_common(1)[0][0]
    assert (max(bg[:3])==0 if style=='black' else min(bg[:3])>120),row
    # Native text style: white header/tip, brown-gray callout, orange callout title.
    fill=(238,238,238,255) if style=='black' else ((236,74,43,255) if style=='title' else (68,49,33,255))
    st=1 if style=='title' else 0
    S=4;spacing=2*S if style=='black' else S
    max_px=int(row['px']);t=row['TR'];probe=ImageDraw.Draw(Image.new('L',(1,1)))
    for px in range(max_px,9,-1):
        font=ImageFont.truetype(str(FONT),px*S)
        bb=probe.multiline_textbbox((0,0),t,font=font,spacing=spacing,stroke_width=st*S,align='center' if row['align']=='center' else 'left')
        tw,th=bb[2]-bb[0],bb[3]-bb[1]
        if tw<=(cw-3)*S and th<=(ch-2)*S:break
    assert tw<=(cw-3)*S and th<=(ch-2)*S and px>=10,(row,tw,th)
    high=Image.new('RGBA',(cw*S,ch*S),bg)
    a=row['align'];xx=(2*S if a=='left' else (cw*S-tw-2*S if a=='right' else (cw*S-tw)//2))
    yy=(ch*S-th)//2
    ImageDraw.Draw(high).multiline_text((xx-bb[0],yy-bb[1]),t,font=font,fill=fill,spacing=spacing,stroke_width=st*S,stroke_fill=(245,245,245,255),align='center' if a=='center' else 'left')
    return high.resize((cw,ch),Image.Resampling.LANCZOS)
def render(b,rows):
    w,h,f,o,p=tpl_header(b)
    assert (w,h,f)==(640,308,14)
    im=decode_tpl(b);q=bytearray(b)
    for r in rows:
        x,y,X,Y=map(int,r['roi'].split(','))
        if os.environ.get("SX4E01_RENDER_GENERATED")=="1":tile=draw_region(im,r)
        else:
            from grafik_varliklari import tile_tutorial
            tile=tile_tutorial(b,r)
        for yy in range(y,Y,4):
            for xx in range(x,X,4):
                macro=((yy//8)*((w+7)//8)+xx//8)*32
                offset=o+macro+8*((yy%8//4)*2+xx%8//4)
                pixels=[tile.getpixel((xx-x+i,yy-y+j)) for j in range(4) for i in range(4)]
                if r['style']=='dialogue':
                    bg=dialogue_background(im,(x,y,X,Y)) if yy==y and xx==x else bg
                    near=lambda p:max(abs(p[i]-bg[i]) for i in range(3))<=10
                    if all(near(p) for p in pixels) and all(near(im.getpixel((xx+i,yy+j))) for j in range(4) for i in range(4)):continue
                q[offset:offset+8]=compress4(pixels)
    assert len(q)==len(b) and q!=b
    return bytes(q)
def overlay_tutorials(root,source,base):
    d=(source/TARGET).read_bytes()
    assert len(d)==len(base)
    out=bytearray(base);cache={}
    for s,o,b,rs in inventory(root,d):
        assert base[o:o+len(b)]==b # no collision with existing menu labels
        if s not in cache:cache[s]=render(b,rs)
        out[o:o+len(b)]=cache[s]
    return bytes(out)
def preview(root=ROOT,source=SOURCE,dest=None):
    d=(source/TARGET).read_bytes();seen=set()
    dest=dest or source.parent.parent/'tutorial_after';dest.mkdir(exist_ok=True)
    for s,o,b,rs in inventory(root,d):
        if s in seen:continue
        seen.add(s)
        decode_tpl(render(b,rs)).save(dest/f'{rs[0]["members"].split("|")[0].rsplit("/",1)[-1].split(".")[0]}_{s[:8]}.png')
    print('preview',len(seen))
if __name__=='__main__':preview()
