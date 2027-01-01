"""Native CI4/CI8 GVR graphic text patch; only approved pixel rectangles are replaced."""
import csv,hashlib,struct
from collections import defaultdict
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from sonic_one import B,DEFAULT,lz11dec,lz11enc
import native_visual_inputs as NI
ROOT=B/'yama/riivolution'
TABLE=B/'ceviri'/'gvr_grafik.csv'
STYLES={
 'blue':((76,153,255,255),(0,25,108,255)),
 'light':((255,255,255,255),(91,165,255,255)),
 'white':((255,255,255,255),None),
 'whitebold':((255,255,255,255),None),
 'violet':((147,147,205,255),(24,8,123,255)),
 'violet_focus':((8,8,24,255),(255,255,255,145)),
 'red':((255,0,0,255),(255,255,255,255)),
}
def sha(b):return hashlib.sha256(b).hexdigest()
def catalog():
    by=defaultdict(lambda:defaultdict(list));keys=set()
    for r in csv.DictReader(TABLE.open(encoding='utf-8-sig',newline='')):
        k=(r['archive'],r['member'],r['x'],r['y'])
        assert k not in keys and r['EN'] and r['TR']!=r['EN'] and r['TR']
        assert r['archive'].endswith('.onz') and r['member'].endswith('.gvr') and r['style'] in STYLES
        keys.add(k);by[r['archive']][r['member']].append(r)
    return by
def one_ranges(d):
    assert d[:4]==b'one.'
    n=struct.unpack_from('<I',d,4)[0]
    rows=[]
    for i in range(n):
        a=8+64*i; name=d[a:a+56].split(b'\0',1)[0].decode('ascii')
        o,l=struct.unpack_from('<II',d,a+56);assert 8+64*n<=o<=o+l<=len(d)
        rows.append((name,o,l))
    intervals=sorted((o,o+l) for _,o,l in rows)
    assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
    return rows
def layout(b):
    assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[26]==0x28 and b[27] in (8,9)
    assert struct.unpack_from('<I',b,20)[0]+24==len(b)
    w,h=struct.unpack_from('>HH',b,28);fmt=b[27];N=16 if fmt==8 else 256;th=8 if fmt==8 else 4
    at=32+N*2
    assert w%8==h%th==0 and len(b)==at+w*h*(1 if fmt==9 else .5)
    return w,h,fmt,N,th,at
def palette(b):
    _,_,_,N,_,_=layout(b)
    return np.array([((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&0x8000 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7) for v in struct.unpack_from('>'+str(N)+'H',b,32)],dtype=np.uint8)
def decode(b):
    w,h,f,N,th,at=layout(b);v=np.frombuffer(b[at:],dtype='uint8')
    if f==8:v=np.stack((v>>4,v&15),axis=-1).reshape(-1)
    return v.reshape(h//th,w//8,th,8).transpose(0,2,1,3).reshape(h,w).copy()
def encode(b,v):
    w,h,f,N,th,at=layout(b);assert v.shape==(h,w) and np.max(v)<N
    q=v.reshape(h//th,th,w//8,8).transpose(0,2,1,3).reshape(-1)
    if f==8:q=(q[::2]<<4)|q[1::2]
    return b[:at]+q.tobytes()
def roi(r):
    x,y,w,h=(int(r[c]) for c in ('x','y','w','h'));return x,y,x+w,y+h
def draw_label(r,w,h):
    fill,outline=STYLES[r['style']]
    font=ImageFont.truetype(str(Path.home().anchor+'Windows/Fonts/'+('arial.ttf' if r['style']=='white' else 'arialbd.ttf')),200)
    lines=r['TR'].split('\n');assert len(lines) in (1,2)
    result=Image.new('RGBA',(w,h));slot=h//len(lines)
    for i,text in enumerate(lines):
        stroke=0 if outline is None else 13
        dummy=ImageDraw.Draw(Image.new('RGBA',(1,1)))
        box=dummy.textbbox((0,0),text,font=font,stroke_width=stroke)
        im=Image.new('RGBA',(box[2]-box[0]+20,box[3]-box[1]+20))
        ImageDraw.Draw(im).text((10-box[0],10-box[1]),text,font=font,fill=fill,stroke_width=stroke,stroke_fill=outline or fill)
        im=im.crop(im.getbbox());a=im.width/im.height
        hh=slot if len(lines)==1 else max(1,slot-1)
        ww=min(w,max(1,round(hh*a)))
        hh=min(hh,max(round(hh*.8),round(ww/a),1))
        im=im.resize((ww,hh),Image.Resampling.LANCZOS)
        x=0 if r['align']=='left' else (w-ww)//2
        y=i*slot+(slot-hh)//2
        result.alpha_composite(im,(x,y))
    assert result.getbbox()
    return np.asarray(result)
def quantize(rgba,P):
    def prep(v):
        v=v.astype(np.float32)
        return np.column_stack((v[:,:3]*v[:,3:4]/255,v[:,3]*1.5))
    u,inv=np.unique(rgba.reshape(-1,4),axis=0,return_inverse=True)
    a,b=prep(u),prep(P)
    return np.argmin(((a[:,None]-b[None])**2).sum(axis=2),axis=1).astype(np.uint8)[inv].reshape(rgba.shape[:2])
def patch_texture(b,rows):
    w,h,fmt,N,th,at=layout(b);assert all(sha(b)==r['sha256'] for r in rows)
    P=palette(b);a=decode(b);v=a.copy();mask=np.zeros(a.shape,bool)
    for r in rows:
        x1,y1,x2,y2=roi(r);assert 0<=x1<x2<=w and 0<=y1<y2<=h
        assert not mask[y1:y2,x1:x2].any()
        mask[y1:y2,x1:x2]=True
        old=a[y1:y2,x1:x2];alpha=P[old][:,:,3]
        assert alpha.any() and alpha[:,0].any() and alpha[:,-1].any() and alpha[0].any() and alpha[-1].any(),r
        q=NI.ci_mask(r,b,old,P,(w,h,fmt,N,th,at,x1,y1,x2,y2))
        if q is None:q=quantize(draw_label(r,x2-x1,y2-y1),P)
        clear=(alpha==0)&(P[q][:,:,3]==0);q[clear]=old[clear]
        assert (q!=old).any() and P[q][:,:,3].any()
        v[y1:y2,x1:x2]=q
    assert np.array_equal(a[~mask],v[~mask])
    out=encode(b,v);assert len(out)==len(b)
    return out
def patch_one(d,members):
    seen=set();new=bytearray(d)
    for n,o,l in one_ranges(d):
        if n not in members:continue
        assert n not in seen;seen.add(n)
        r=patch_texture(d[o:o+l],members[n]);new[o:o+l]=r
    assert seen==set(members)
    return bytes(new)
def append_graphics(root,patch):
    import xml.etree.ElementTree as ET
    cat=catalog()
    # This batch exclusively targets unmodified native standalone ONE archives.
    # All prior core/story/extra targets continue to use their independent validators.
    fst=(B.parent/'raporlar/dosya-listeleri/RSVP8P.txt').read_text(encoding='utf-8-sig')
    known={x.strip() for x in fst.splitlines()}
    for name,members in cat.items():
        path='one_wii_lUS/'+name
        assert 'DATA/files/'+path in known,name
        old=(DEFAULT/name).read_bytes();d=lz11dec(old);new=patch_one(d,members)
        assert d!=new and len(d)==len(new)
        packed=lz11enc(new)
        out=root/'RSVP8P/files'/path;out.parent.mkdir(parents=True,exist_ok=True)
        tmp=out.with_suffix('.tmp');tmp.write_bytes(packed);tmp.replace(out)
        existing=[n for n in patch if n.get('disc')=='/'+path]
        assert len(existing)<=1
        for n in existing:patch.remove(n)
        ET.SubElement(patch,'file',disc='/'+path,external='RSVP8P/files/'+path,resize='true')
        print('GVR',name,sum(len(x) for x in members.values()),len(packed))
def main():
    import xml.etree.ElementTree as ET
    xp=ROOT/'RSVP8P.xml';tree=ET.parse(xp);append_graphics(ROOT,tree.getroot().find('patch'))
    ET.indent(tree);tmp=xp.with_suffix('.tmp');tree.write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);tmp.replace(xp)
if __name__=='__main__':main()
