"""Source-proven isolated HOLD instruction in two native Sumo dual-plane textures."""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from format import GAME,SOURCE,unpack,chunks,repack
from font import parse_tex,decode_atlas,cmpr_encode
FILES={f'Ingame/{base}_{lang}.stz' for base in ('CommonHud','CommonHud_4_3') for lang in ('EN','US')}
def rows():
    with (GAME/'ceviri/ui_hold.csv').open(encoding='utf-8-sig',newline='') as f:
        return {int(r['hash'],16):r for r in csv.DictReader(f)}
def prove(k,r):
    for lang in ('FR','IT'):
        q=SOURCE/f'Ingame/CommonHud_4_3_{lang}.stz'
        d=next(d for m,o,d in chunks(unpack(q.read_bytes())[3]) if m==b'PTEX')
        info,raw=parse_tex(d)[k]
        assert hashlib.sha256(raw).hexdigest()==r[lang+'_sha']
        # In both official other locales row 61 is entirely transparent:
        # the button artwork is above it, the independently localized text below.
        assert not decode_atlas(info,raw).getchannel('A').crop((0,61,112,62)).getbbox()
def make_label(r,w,h):
    im=Image.new('RGBA',(w,h),(0,0,0,0))
    font=ImageFont.truetype('C:/Windows/Fonts/impact.ttf',160)
    stroke=11;x,y,X,Y=font.getbbox(r['TR'],stroke_width=stroke)
    t=Image.new('RGBA',(X-x,Y-y),(0,0,0,0))
    dr=ImageDraw.Draw(t);dr.text((-x,-y),r['TR'],font=font,fill=(255,204,0,255),stroke_width=stroke,stroke_fill=(44,27,0,255))
    t=t.resize((68,14),Image.Resampling.LANCZOS);im.paste(t,(16,64))
    assert im.getbbox() and im.getbbox()[1]>=64 and im.getbbox()[3]<=80
    return im
def patch_raw(k,info,raw,r,generated=False):
    assert info[1]==2 and info[2:6]==(100,100,112,104)
    assert hashlib.sha256(raw).hexdigest()==r['source_sha']
    prove(k,r)
    w,h,n=info[4],info[5],info[9];assert n==w*h//2
    from ui_hold_work import mask
    text=make_label(r,w,h) if generated else mask(k,info,raw,r)
    # CMPR color blocks up through y63 (including controller art) stay exact.
    # The transparent alpha plane clears the old uppermost text at y61..63;
    # new lettering only begins at y64, all affected colors in isolated blocks.
    clr=cmpr_encode(text.convert('RGB').convert('RGBA'))
    out=bytearray(raw)
    for y in range(64,80,4):
        for x in range(16,84,4):
            pos=((y//8)*(w//8)+x//8)*32+8*(2*((y%8)//4)+(x%8)//4)
            out[pos:pos+8]=clr[pos:pos+8]
    for y in range(61,80):
        for x in range(16,84):
            a=n+32*((y//8)*(w//8)+x//8)+(y%8)*4+(x%8)//2
            v=(text.getpixel((x,y))[3]+8)//17
            if x%2:out[a]=out[a]&240|v
            else:out[a]=out[a]&15|(v<<4)
    assert out!=raw
    return bytes(out)
def patch_pt(path,d):
    if path not in FILES:return d
    rr=rows();out=bytearray(d);mp=parse_tex(d)
    if not (set(rr)&set(mp)):return d
    assert set(rr)<=set(mp)
    for k,r in rr.items():
        info,raw=mp[k];offset=16+info[6]
        out[offset:offset+len(raw)]=patch_raw(k,info,raw,r)
    return bytes(out)
