"""Clubhouse native sound-option typography (CMPR) and SOLD ink (CI4)."""
from pathlib import Path
import csv,struct,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from painted_menu import find_texture,decode_texture,off,decode_block
from yama_uret import native_resources,u32,be,u16
ROOT=Path(__file__).resolve().parents[1]
CHUNK=21
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(root=ROOT):
    r=list(csv.DictReader((root/'ceviri/clubhouse_graphics.csv').open(encoding='utf-8-sig',newline='')))
    assert len(r)==7 and all(int(x['chunk'])==CHUNK and x['TR'] and x['EN']!=x['TR'] for x in r)
    return r
def glyph(text,w,h,fontname):
    f=ImageFont.truetype('C:/Windows/Fonts/'+fontname,160)
    l,t,R,B=f.getbbox(text);im=Image.new('L',(R-l+8,B-t+8));ImageDraw.Draw(im).text((4-l,4-t),text,font=f,fill=255)
    im=im.crop(im.getbbox());ww=min(w,max(1,round(h*im.width/im.height)))
    hh=min(h,max(1,round(ww*im.height/im.width)))
    if hh<h:hh=min(h,max(hh,round(h*.80)))
    return im.resize((ww,hh),Image.Resampling.LANCZOS)
def roi(r):
    return tuple(int(r[k]) for k in ('x','y','X','Y'))
def sound_image(old,rs,use_assets=True):
    assert old.shape==(128,256,4) and (old[:,:,3]==255).all()
    dst=old.copy()
    for r in rs:
        x,y,X,Y=roi(r);assert x%4==y%4==X%4==Y%4==0 and 0<=x<X<=256 and 0<=y<Y<=128
        src=old[y:Y,x:X];mask=src[:,:,:3].max(2)>20
        if use_assets:
            from grafik_varliklari import sound_mask
            dst[y:Y,x:X,:3]=sound_mask(r,src)[:,:,None]
            continue
        yi,xi=np.where(mask);assert len(yi)>0
        ix0,ix1=int(xi.min()),int(xi.max()+1);iy0,iy1=int(yi.min()),int(yi.max()+1)
        w,h=ix1-ix0,iy1-iy0
        im=glyph(r['TR'],w,h,'courbd.ttf')
        a=Image.new('L',(X-x,Y-y));a.paste(im,((ix0+ix1-im.width)//2,(iy0+iy1-im.height)//2))
        v=np.asarray(a);dst[y:Y,x:X,:3]=v[:,:,None]
    return dst
def enc_gray(block):
    v=block[:,:,:3].mean(2)
    assert (block[:,:,3]==255).all()
    def q(c):
        c=int(round(float(c)))
        return ((c*31+127)//255<<11)|((c*63+127)//255<<5)|((c*31+127)//255)
    a,b=q(v.max()),q(v.min())
    if a==b:return struct.pack('>HHI',a,b,0)
    assert a>b
    # Choose nearest native palette sample.
    from painted_menu import pal
    p=pal(a,b)[:,:3].mean(1);idx=np.argmin(abs(v[:,:,None]-p[None,None,:]),axis=2)
    z=0
    for i in idx.flat:z=(z<<2)|int(i)
    return struct.pack('>HHI',a,b,z)
def sound_patch(raw,rs,use_assets=True):
    assert len(raw)==21824 and all(sha(raw)==r['source_sha256'] for r in rs)
    source=decode_texture(raw[:16384],256,128);target=sound_image(source,rs,use_assets=use_assets)
    mask=np.zeros((128,256),bool)
    for r in rs:
        x,y,X,Y=roi(r);assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
    out=bytearray(raw);start=0
    for lv in range(5):
        W,H=256>>lv,128>>lv;n=W*H//2
        old=decode_texture(raw[start:start+n],W,H)
        t=target if lv==0 else np.asarray(Image.fromarray(target).resize((W,H),Image.Resampling.BOX))
        for y in range(0,H,4):
            for x in range(0,W,4):
                if lv==0 and not mask[y:y+4,x:x+4].any():continue
                a=old[y:y+4,x:x+4];b=t[y:y+4,x:x+4]
                if np.array_equal(a,b):continue
                if lv and a[:,:,:3].max()<5 and b[:,:,:3].max()<5:continue
                p=start+off(W,x,y);out[p:p+8]=enc_gray(b)
        start+=n
    assert start==len(raw)
    return bytes(out)
SOLD_BOXES=((6,16,120,50),(3,8,60,25),(1,4,30,13),(1,2,15,7))
def ci4(raw,w,h):
    q=np.frombuffer(raw,dtype='uint8');assert len(q)==w*h//2
    return np.stack((q>>4,q&15),axis=-1).reshape(h//8,w//8,8,8).transpose(0,2,1,3).reshape(h,w).copy()
def ci4_encode(v):
    h,w=v.shape;q=v.reshape(h//8,8,w//8,8).transpose(0,2,1,3).reshape(-1);return ((q[::2]<<4)|q[1::2]).tobytes()
def sold_image(row,use_assets=False,raw=None,pal=None):
    if use_assets:
        from grafik_varliklari import sold_alpha
        return sold_alpha(raw,pal,row)
    x,y,X,Y=SOLD_BOXES[0];im=glyph(row['TR'],X-x-4,Y-y-4,'arialbd.ttf')
    image=Image.new('L',(128,64));image.paste(im,((x+X-im.width)//2,(y+Y-im.height)//2))
    return image

def sold_patch(raw,pal,row,use_assets=True):
    assert len(raw)==5440 and sha(raw)==row['source_sha256']
    assert sha(pal)==row['palette_sha256']
    assert roi(row)==SOLD_BOXES[0]
    ap=np.array([(v>>12&7)*255//7 for v in struct.unpack('>16H',pal)])
    # The source stamp includes a delicate distressed red border. Leave all border pixels
    # and isolated low-opacity dust outside the actual old glyph neighborhood unchanged.
    image=sold_image(row,use_assets,raw,pal)
    out=bytearray(raw);start=0
    for lv,box in enumerate(SOLD_BOXES):
        W,H=128>>lv,64>>lv;n=W*H//2;v=ci4(raw[start:start+n],W,H);x,y,X,Y=box
        old=v[y:Y,x:X].copy()
        near=np.asarray(Image.fromarray((ap[old]>=72).astype('uint8')*255).filter(ImageFilter.MaxFilter(3)))>0
        # Replace ink/antialias around old stamp text, retain separated grunge dots.
        q=old.copy();q[near]=0
        newalpha=np.asarray(image.resize((W,H),Image.Resampling.BOX))[y:Y,x:X]
        inds=np.argmin(np.abs(newalpha[:,:,None].astype('int32')-ap[None,None,:]),axis=2).astype(np.uint8)
        q=np.where(ap[inds]>ap[q],inds,q)
        v[y:Y,x:X]=q;out[start:start+n]=ci4_encode(v);start+=n
    assert start==len(raw)
    return bytes(out)
def targets(b):
    r=next(p for (t,n),p in native_resources(b) if t==b'RenderTextureSet' and n==b'clubhouse')
    m=r[1][1];p=r[2][1];base=u32(m,8);ts={t[1]:t for t in find_texture(b,CHUNK)}
    sold=ts[b'CH_CostumeBookPageSOLD'];snd=ts[b'CH_SoundOptionLabels_d']
    assert sold[2:5]==(8,128,64) and snd[2:5]==(14,256,128)
    off0=be(m,base+sold[0]*92+76);palette=p[off0:off0+32]
    return sold,snd,palette
def apply_clubhouse(root,b):
    rr=rows(root);s,t,p=targets(b);out=bytearray(b)
    r=[x for x in rr if x['texture']=='CH_CostumeBookPageSOLD'];assert len(r)==1
    q=[x for x in rr if x['texture']=='CH_SoundOptionLabels_d'];assert len(q)==6
    a,n=s[-2:];out[a:a+n]=sold_patch(b[a:a+n],p,r[0])
    a,n=t[-2:];out[a:a+n]=sound_patch(b[a:a+n],q)
    return bytes(out)
def rebuild_one():
    # Generate exactly the same chunk as the full builder, without regenerating untouched prior outputs.
    import xml.etree.ElementTree as ET
    from yama_uret import SOURCE,header,unpack,pack_chunk,patch_text,read_csv,font_patch
    o=ROOT/'yama/riivolution';folder=o/'RQNPWR/files/packfile';idxpath=folder/'packfile.index'
    with SOURCE.open('rb') as f:
        _,entries=header(f);k,pos,limit=entries[CHUNK];_,src,compressed=unpack(f,k,pos,limit)
    old=patch_text(src,read_csv())  # Açılış için UI fontunu koru.
    target=folder/'packfile.0021.bin';idx=bytearray(idxpath.read_bytes())
    _,p,n=struct.unpack_from('>III',idx,8+12*CHUNK)
    assert p==pos and target.stat().st_size==n<=limit
    from yama_uret import zlib
    previous=zlib.decompress(target.read_bytes()[8:])
    # Also supports regeneration after CSV edits: the graph validator restores only known textures.
    if previous!=old:
        a,t,_=targets(previous);s0,t0,_=targets(old);restored=bytearray(previous)
        for u,v in ((a,s0),(t,t0)):
            x,z=u[-2:];y,L=v[-2:];assert z==L;restored[x:x+z]=old[y:y+L]
        assert bytes(restored)==old
    final=apply_clubhouse(ROOT,old);packed=pack_chunk(final,compressed)
    assert len(packed)<=limit
    struct.pack_into('>III',idx,8+12*CHUNK,k,pos,len(packed))
    xp=o/'RQNPWR.xml';tree=ET.parse(xp)
    r=next(x for x in tree.findall('.//patch/file') if x.get('external')=='RQNPWR/files/packfile/packfile.0021.bin')
    assert int(r.get('offset'),0)==pos;r.set('length',hex(len(packed)))
    for dst,data in ((target,packed),(idxpath,idx)):
        tmp=dst.with_suffix('.tmp');tmp.write_bytes(data);tmp.replace(dst)
    tmp=xp.with_suffix('.tmp');tree.write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);tmp.replace(xp)
    print('Clubhouse',len(packed),'bytes; previous',n,'bytes; original capacity',limit)
if __name__=='__main__':rebuild_one()
