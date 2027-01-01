"""CMPR labels beside control icons; do not rewrite the icon macroblocks."""
import csv,collections,os
from PIL import Image,ImageDraw,ImageFont
import stpl

FONT=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf')

def rows(root=stpl.ROOT):
    with (root/'ceviri/menu_icon_labels.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def render(source,r):
    w,h=source.size;box=source.getbbox();assert box and source.getchannel('A').getextrema()==(0,255)
    text=r['TR'];style=r['style'];base={'green':'#29b62d','on':'#29b62d','off':'#29b62d','blue':'#4ab9ff'}[style]
    font=ImageFont.truetype(FONT,100);canvas=Image.new('RGBA',(int(font.getlength(text))+48,160));d=ImageDraw.Draw(canvas)
    seg=[(text,base)]
    if style in ('on','off'):
        left,right=text.rsplit(' ',1);seg=[(left+' ',base),(right,'#00b5f0' if style=='on' else '#df4927')]
    xx=14
    for t,c in seg:
        d.text((xx,8),t,font=font,fill=c,stroke_width=11,stroke_fill='white')
        d.text((xx,8),t,font=font,fill=c,stroke_width=5,stroke_fill='black')
        xx+=font.getlength(t)
    ink=canvas.crop(canvas.getbbox());avail_w=w-2;avail_h=box[3]-box[1];assert avail_h>=20
    # Do not stretch short labels to fill the former English word.
    min_w=max(1,round(ink.width*avail_h/ink.height));size=(min(avail_w,min_w),avail_h)
    ink=ink.resize(size,Image.Resampling.LANCZOS);ink.putalpha(ink.getchannel('A').point(lambda a:255 if a>=96 else 0))
    out=Image.new('RGBA',(w,h));out.alpha_composite(ink,(1,box[1]));assert out.getbbox();return out

def render_press(text, source):
    """The A-button is a separate texture. Keep its blank slot and put the full
    Turkish instruction to its right instead of swapping two word fragments."""
    assert source.size == (240,32)
    a=source.getchannel('A')
    assert a.crop((0,0,88,32)).getbbox()==(1,7,84,27)
    assert a.crop((88,0,128,32)).getbbox() is None
    assert a.crop((128,0,240,32)).getbbox()==(4,6,110,28)
    font=ImageFont.truetype(FONT,100)
    canvas=Image.new('RGBA',(int(font.getlength(text))+32,140));d=ImageDraw.Draw(canvas)
    x=12
    for i,ch in enumerate(text):
        initial=i==0 or text[i-1]==' '
        d.text((x,7),ch,font=font,fill='white' if initial else '#ffff00',stroke_width=6,stroke_fill='#0808c0' if initial else 'black')
        x+=font.getlength(ch)
    ink=canvas.crop(canvas.getbbox())
    scale=min(106/ink.width,22/ink.height); dims=(round(ink.width*scale),round(ink.height*scale))
    ink=ink.resize(dims,Image.Resampling.LANCZOS); ink.putalpha(ink.getchannel('A').point(lambda a:255 if a>=96 else 0))
    out=Image.new('RGBA',(112,32));out.alpha_composite(ink,(4,6+(22-dims[1])//2))
    return out

def build_icons(root=stpl.ROOT):
    grouped=collections.defaultdict(list)
    for r in rows(root):grouped[r['bank']].append(r)
    for name,rr in grouped.items():
        raw=stpl.decompress((stpl.SOURCE/name).read_bytes());data=bytearray(raw);infos=stpl.entries(raw)
        for r in rr:
            info=infos[int(r['texture'])];_,w,h,fmt,off,n=info
            assert fmt==14 and stpl.sha(raw[off:off+n])==r['source_sha256']
            x0,y0,x1,y1=(int(r[k]) for k in ('x0','y0','x1','y1'))
            if r['style']=='press':
                assert (x0,y0,x1,y1)==(0,0,240,32) and (w,h)==(240,32)
                im=stpl.decode(raw,info)
                from native_work import image
                overlay,_=image('icon',dict(r),lambda:(render_press(r['TR'],im),{}));enc=stpl.cmpr_encode(overlay)
                # 88..127 is the blank native icon slot. Leave every block there exact.
                # Replace former left word with a native transparent donor from the gap.
                for j in range(4):
                    offset=off+j*30*32
                    donor=raw[offset+12*32:offset+13*32]
                    data[offset:offset+11*32]=donor*11
                    data[offset+16*32:offset+30*32]=enc[j*14*32:(j+1)*14*32]
                continue
            assert (x0,y0,x1,y1)==(32,0,w,h) and w%8==0 and h==32
            im=stpl.decode(raw,info);assert not im.crop((31,0,32,h)).getbbox(),r['texture']
            from native_work import image
            overlay,_=image('icon',dict(r),lambda:(render(im.crop((x0,y0,x1,y1)),r),{}));enc=stpl.cmpr_encode(overlay);tw=w//8;rw=(x1-x0)//8
            assert len(enc)==rw*(h//8)*32
            for j in range(h//8):
                start=off+(j*tw+x0//8)*32;data[start:start+rw*32]=enc[j*rw*32:(j+1)*rw*32]
        result=stpl.compress(bytes(data));assert stpl.decompress(result)==bytes(data)
        dest=stpl.PATCH/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(result)
    return set(grouped)
