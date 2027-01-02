"""Native RM2E69 GFN 16B text font, additive Turkish glyphs; 12B icon font untouched."""
from pathlib import Path
import struct, collections
import numpy as np

TARGET=dict(zip("ğĞıİşŞ","gGiIsS"))
# Bu oyunda bazı küçük fontlarda Ã ã yuvası yok; ğ Ğ için ñ Ñ kullanılır.
ESLEME=dict(zip("ĞğİıŞş","ÑñÌìÒò"))
def parse(b):
    assert b[:4]==b'FntG' and int.from_bytes(b[4:8],'little')==len(b)
    n=struct.unpack_from('>H',b,10)[0]
    g,k,ip=struct.unpack_from('>III',b,20)
    i=struct.unpack_from('>I',b,48)[0]
    assert g==0x80 and ip==i+32
    stride=16 if k else 12
    assert (k==g+n*16 if k else g+n*12<=i)
    R={struct.unpack_from('>H',b,g+stride*j)[0]:b[g+stride*j:g+stride*(j+1)] for j in range(n)}
    assert len(R)==n and list(R)==sorted(R)
    if k:
        kc=struct.unpack_from('>I',b,k)[0]
        assert k+4+4*kc<=i
        for c,r in R.items():
            count=r[11];idx=int.from_bytes(r[12:14],'big')
            if count:
                assert idx+count<=kc and all(b[k+4+4*j+3]==c%256 for j in range(idx,idx+count))
    w,h=struct.unpack_from('>II',b,i+24)
    assert w%8==h%8==0 and i+48+w*h//2<=len(b)
    return n,g,k,i,w,h,R,stride

def to_pixels(d,w,h):
    a=np.frombuffer(d,dtype=np.uint8).reshape(h//8,w//8,8,4)
    o=np.empty((h//8,w//8,8,8),np.uint8)
    o[:,:,:,0::2]=a>>4;o[:,:,:,1::2]=a&15
    return o.transpose(0,2,1,3).reshape(h,w).copy()
def to_native(p):
    h,w=p.shape
    t=p.reshape(h//8,8,w//8,8).transpose(0,2,1,3)
    return ((t[:,:,:,0::2]<<4)|t[:,:,:,1::2]).tobytes()

def rect(r):
    return struct.unpack_from('>BBHH',r,2)

def bitmap(p,r):
    w,h,x,y=rect(r);assert x+w<=p.shape[1] and y+h<=p.shape[0]
    return p[y:y+h,x:x+w].copy()

def trim_mark(m):
    ys,xs=np.nonzero(m)
    assert len(xs)>0
    return m[ys.min():ys.max()+1,xs.min():xs.max()+1]

def fit_mark(m,w,h):
    # Native accents sampled nearest-neighbor only when a source-mark is too large.
    m=trim_mark(m);H,W=m.shape
    if W>w:m=m[:,np.floor(np.arange(w)*W/w).astype(int)]
    if H>h:m=m[np.floor(np.arange(h)*H/h).astype(int),:]
    assert np.any(m)
    return m

def accent_delta(R,lower):
    a,A=('a','á') if lower else ('A','Á')
    r,t=R[ord(a)],R[ord(A)]
    d=t[3]-r[3]
    if d<=0:
        a,A=('a','ä') if lower else ('A','Ä')
        r,t=R[ord(a)],R[ord(A)];d=t[3]-r[3]
    assert 1<=d<=8
    return d

def make_target(p,R,t,c):
    donor=R[ord(c)];base=bitmap(p,donor);h,w=base.shape
    assert np.any(base)
    dy=0
    if t in 'ğĞİ':
        delta=accent_delta(R,t=='ğ')
        result=np.zeros((h+delta,w),np.uint8)
        result[delta:]=base;dy=-delta
        if t=='İ':
            # Native umlaut donor top-left dot; preserve source antialias pixels.
            A=bitmap(p,R[ord('Ä')]);raw=A[:delta,:max(1,A.shape[1]//2)]
            if not np.any(raw):raw=A[:delta]
            mark=fit_mark(raw,w,delta)
        else:
            # Breve at the native accent height; source glyph intensity controls its ink.
            mw=min(w,max(3,round(w*.60)));mh=max(2,delta-1)
            mark=np.zeros((mh,mw),np.uint8);ink=int(base.max())
            for x in range(mw):
                u=x/max(1,mw-1);y=round(4*u*(1-u)*(mh-1))
                mark[y,x]=ink
                if mh>=3 and y+1<mh:mark[y+1,x]=max(1,ink//2)
            assert np.any(mark)
        mh,mw=mark.shape;xx=(w-mw)//2;result[0:mh,xx:xx+mw]=mark
    elif t in 'şŞ':
        C,cc=('c','ç') if t=='ş' else ('C','Ç')
        a=bitmap(p,R[ord(C)]);accent=bitmap(p,R[ord(cc)])
        delta=accent.shape[0]-a.shape[0];assert 1<=delta<=8
        raw=accent[-delta:]
        mark=fit_mark(raw,w,delta)
        result=np.zeros((h+delta,w),np.uint8);result[:h]=base
        mh,mw=mark.shape;result[h:h+mh,(w-mw)//2:(w-mw)//2+mw]=mark
    else:
        cap=bitmap(p,R[ord('I')])
        # Some stylized stencil fonts intentionally draw lower i as uppercase I.
        if base.shape==cap.shape and np.array_equal(base,cap):result=base
        else:
            delta=accent_delta(R,True)
            # Native i dot-to-stem boundary is visible as a low-ink row around the accent height.
            scores=base.sum(axis=1)
            candidates=range(max(1,delta-1),min(h-2,delta+2)+1)
            if not candidates:raise AssertionError('dotless donor too small')
            low=min(candidates,key=lambda j:(int(scores[j]),abs(j-delta)))
            # Keep a dim anti-aliased boundary row with the stem, drop the preceding dot.
            cut=low if scores[low]<max(scores)*.8 else delta
            cut=max(1,min(h-2,cut));result=base[cut:].copy();dy=cut
    assert np.any(result) and result.shape[0]<=255 and result.shape[1]<=255
    # byte 10 is signed vertical bearing: source accent case proves top extension.
    vy=struct.unpack('b',donor[10:11])[0]+dy
    assert -128<=vy<=127
    r=bytearray(donor)
    struct.pack_into('>HBB',r,0,ord(t),result.shape[1],result.shape[0])
    struct.pack_into('b',r,10,vy)
    r[11:14]=b'\0'*3  # source kerning count/index; new glyph uses no pairs
    return result,bytes(r)

def patch(b):
    n,g,k,i,w,h,R,stride=parse(b)
    if stride==12:
        # This table is only icons, ASCII A..O; source byte-exact.
        assert k==0 and list(R)==list(range(ord('A'),ord('O')+1))
        return b,0
    src=to_pixels(b[i+48:i+48+w*h//2],w,h)
    occ=src!=0
    for r in R.values():
        ww,hh,x,y=rect(r);assert x+ww<=w and y+hh<=h;occ[y:y+hh,x:x+ww]=True
    mats={}
    for t,c in TARGET.items():
        if ord(t) in R:
            assert np.any(bitmap(src,R[ord(t)]))
        else:mats[t]=make_target(src,R,t,c)
    if not mats:return b,0
    # Append only complete native tile rows: original atlas bytes remain exact.
    strip_h=(max(m.shape[0] for m,r in mats.values())+7)&~7
    H=h+strip_h
    assert H<=1024 and sum(m.shape[1] for m,r in mats.values())<=w
    pixels=np.zeros((H,w),np.uint8);pixels[:h]=src
    place={};xx=0
    for t,(m,r) in mats.items():
        place[t]=(xx,h);xx+=m.shape[1]
    for t,(m,r) in mats.items():
        x,y=place[t];hh,ww=m.shape
        assert not np.any(pixels[y:y+hh,x:x+ww])
        pixels[y:y+hh,x:x+ww]=m
        r=bytearray(r);struct.pack_into('>HH',r,4,x,y);R[ord(t)]=bytes(r)

    records={ord(t):R[ord(t)] for t in mats}
    return assemble(b,records,pixels[h:]),len(mats)

def assemble(b,records,strip):
    """Repack edited native-index strip without touching the original atlas or glyph records."""
    n,g,k,i,w,h,R,stride=parse(b)
    assert stride==16 and set(records)=={ord(t) for t in TARGET if ord(t) not in R}
    assert strip.ndim==2 and strip.dtype==np.uint8 and strip.shape[1]==w
    strip_h=strip.shape[0];H=h+strip_h
    assert strip_h>0 and strip_h%8==0 and H<=1024 and strip.max()<=15
    for c,r in records.items():
        assert len(r)==16 and int.from_bytes(r[:2],'big')==c
    R.update(records)
    table=b''.join(R[c] for c in sorted(R))
    shift=16*len(records);pad=(-shift)%32
    K=k+shift;I=i+shift+pad
    # Source kerning table and every following byte before the image are preserved.
    # Every duplicated image geometry/size field is source-proven across all 44 GFN files.
    oldsize=w*h//2;size=w*H//2
    image_header=bytearray(b[i:i+48]);v=struct.unpack('>12I',image_header)
    assert v[1]==oldsize+64 and v[2]==48 and v[3]==oldsize and v[6:8]==(w,h) and v[8]&0xffffff==oldsize+64 and v[9]==(w<<16)|h
    assert b[0x40:0x44]==struct.pack('>f',1/w) and b[0x44:0x48]==struct.pack('>f',1/h)
    assert b[i+48+oldsize:i+64+oldsize]==bytes(16)
    struct.pack_into('>I',image_header,4,size+64);struct.pack_into('>I',image_header,12,size)
    struct.pack_into('>I',image_header,28,H);struct.pack_into('>I',image_header,32,(v[8]&0xff000000)|(size+64));struct.pack_into('>I',image_header,36,(w<<16)|H)
    native=b[i+48:i+48+oldsize]+to_native(strip)
    assert len(native)==size
    image=bytes(image_header)+native+b[i+48+oldsize:]
    out=bytearray(b[:g]+table+b[k:i]+bytes(pad)+image)
    assert len(out)==len(b)+shift+pad+(size-oldsize)
    struct.pack_into('<I',out,4,len(out));struct.pack_into('>H',out,10,n+len(records))
    struct.pack_into('>I',out,24,K);struct.pack_into('>I',out,28,I+32);struct.pack_into('>I',out,48,I)
    struct.pack_into('>f',out,0x44,1/H)
    parse(out)
    return bytes(out)
