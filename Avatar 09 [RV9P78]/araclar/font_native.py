"""Native g4rc font with RGB5A3 tiled texture; preserve all old glyph coordinates/pixels."""
import struct as s
import numpy as np
from PIL import Image,ImageDraw
FONT_NAMES={'data/formal.rcb','data/formal_big.rcb','data/polo.rcb','data/formal_big_large.rcb'}
MISSING='ĞğİıŞş'
def parse(b):
    assert b[:4]==b'g4rc' and s.unpack_from('>I',b,4)[0]==13
    e=16+s.unpack_from('>I',b,12)[0]
    assert b[e:e+4]==b'g4rc' and s.unpack_from('>I',b,e+4)[0]==18 and e+16+s.unpack_from('>I',b,e+12)[0]==len(b)
    i=b.index(b'glyh')+4;n=s.unpack_from('>I',b,32)[0]
    assert i+44*n==e
    glyph={s.unpack_from('>I',b,i+44*j)[0]:(i+44*j,s.unpack_from('>I8f2I',b,i+44*j)) for j in range(n)}
    assert len(glyph)==n
    # Second texture reference is the glyph atlas used by every Latin letter.
    texrefs=[];p=48
    while p<i-4:
        magic,typ,ident,size=s.unpack_from('>4s3I',b,p);assert magic==b'g4rc' and typ==7
        texrefs.append((p,ident,s.unpack_from('>I',b,p+16)[0]));p+=16+size
    assert p==i-4
    ref,ident,flags=texrefs[1];w=(flags&1023)+1;h=((flags>>10)&1023)+1;assert flags>>20==5
    ng,nt=s.unpack_from('>II',b,e+16)
    groups=[s.unpack_from('>III',b,e+24+12*j) for j in range(ng)]
    assert sum(x[1] for x in groups)==nt
    t=e+24+12*ng;desc=[s.unpack_from('>4I',b,t+16*j) for j in range(nt)]
    assert desc[0]==(ident,0,0,w*h*2)
    start=t+16*nt;assert start+sum(x[2] for x in groups)==len(b)
    _,id0,flag0=texrefs[0];w0=(flag0&1023)+1;h0=((flag0>>10)&1023)+1
    assert flag0>>20==5 and w0==w and h0<=h
    d0=next(x for x in desc if x[0]==id0 and x[1]==0);assert d0[3]==w0*h0*2
    atlas0=b[start+d0[2]:start+d0[2]+d0[3]]
    for grp,(_,count,sz) in enumerate(groups):
        q=sorted((off,ln) for _,gi,off,ln in desc if gi==grp)
        assert len(q)==count and q[0][0]==0 and q[-1][0]+q[-1][1]==sz
        assert all(a[0]+a[1]==c[0] for a,c in zip(q,q[1:]))
    return dict(e=e,i=i,n=n,glyph=glyph,ref=ref,flags=flags,w=w,h=h,ng=ng,nt=nt,groups=groups,t=t,desc=desc,start=start,atlas=b[start:start+w*h*2],atlas0=atlas0,w0=w0,h0=h0)
def decode(tex,w,h):
    a=np.frombuffer(tex,dtype='>u2').reshape(h//4,w//4,4,4).transpose(0,2,1,3).reshape(h,w)
    return a.copy()
def encode(a):
    h,w=a.shape
    return a.reshape(h//4,4,w//4,4).transpose(0,2,1,3).astype('>u2').tobytes()
def alpha(a):
    return np.where(a&0x8000,255,((a>>12)&7)*255//7).astype(np.uint8)
def crop(a,rec):
    x,y,w,h=map(int,rec[5:9]);assert rec[-2]==1
    if isinstance(a,tuple):a=a[s.unpack('>I',s.pack('>f',rec[4]))[0]]
    return a[a.shape[0]-y-h:a.shape[0]-y,x:x+w].copy()
def blank(w,h):return np.full((h,w),0x0fff,dtype=np.uint16)
def mark(a):
    ys,xs=np.nonzero(alpha(a)>0)
    assert len(ys)
    return a[ys.min():ys.max()+1,xs.min():xs.max()+1].copy()
def topdot(a):
    mask=alpha(a)>0;active=np.flatnonzero(mask.any(axis=1));assert len(active)>0
    runs=np.split(active,np.where(np.diff(active)>1)[0]+1);assert len(runs)>=2,(a.shape,active)
    r=runs[0];return mark(a[r[0]:r[-1]+1]),int(r[-1]+1)
def breve(w,h):
    w=max(5,w);h=max(3,h);im=Image.new('L',(w*4,h*4));dr=ImageDraw.Draw(im)
    dr.arc((-1,-h*4,w*4,h*4-1),0,180,fill=255,width=max(4,h*2))
    a=np.asarray(im.resize((w,h),Image.Resampling.LANCZOS),dtype=np.uint16)
    return ((np.rint(a*7/255).astype(np.uint16)<<12)|0xfff)
def attach(base,accent,top):
    H,W=base.shape;ah,aw=accent.shape;w=max(W,aw);gap=1
    out=blank(w,H+ah+gap)
    bx=(w-W)//2;ax=(w-aw)//2
    if top:out[:ah,ax:ax+aw]=accent;out[ah+gap:,bx:bx+W]=base
    else:out[:H,bx:bx+W]=base;out[H+gap:,ax:ax+aw]=accent
    return out,ah+gap if top else 0,bx
def cedilla(a,recbase,recaccent):
    plain=crop(a,recbase);accent=crop(a,recaccent)
    H=plain.shape[0];return mark(accent[H:]) # baseline is identical native C/Ç

def atlas_pages(b,p):
    """Resolve every consecutive native RGB5A3 Latin glyph page by resource ID.
    The large flying HUD font has 3/4 pages, not the older two-page layout.
    """
    q=48;pages=[]
    while q<p['i']-4:
        magic,typ,ident,size=s.unpack_from('>4s3I',b,q);assert magic==b'g4rc' and typ==7
        flags=s.unpack_from('>I',b,q+16)[0];w=(flags&1023)+1;h=((flags>>10)&1023)+1
        if flags>>20!=5:break
        d=next(x for x in p['desc'] if x[0]==ident and x[1]==0)
        assert d[3]==w*h*2 and w%4==h%4==0
        at=p['start']+d[2];pages.append(decode(b[at:at+d[3]],w,h));q+=16+size
    assert len(pages)>=2
    return tuple(pages)

def font_patch(b,use_assets=True):
    p=parse(b);m={chr(k):v for k,(pos,v) in p['glyph'].items()};assert all(c not in m for c in MISSING)
    w,h=p['w'],p['h'];a1=decode(p['atlas'],w,h);a0=decode(p['atlas0'],p['w0'],p['h0']);a=atlas_pages(b,p);new=blank(w,h*2);new[h:]=a1
    dot,cut=topdot(crop(a,m['i']))
    additions=[];x=0;y=0
    for c,base in zip(MISSING,'GgIiSs'):
        v=list(m[base]);bm=crop(a,v);top=0;bx=0
        if c in 'Ğğ':
            bm,top,bx=attach(bm,breve(round(bm.shape[1]*.6),max(3,round(bm.shape[0]*.15))),True)
        elif c=='İ':bm,top,bx=attach(bm,dot,True)
        elif c=='ı':
            bm[:cut]=0x0fff # same metrics and native i body, without dot
        else:bm,top,bx=attach(bm,cedilla(a,m['C' if c=='Ş' else 'c'],m['Ç' if c=='Ş' else 'ç']),False)
        gh,gw=bm.shape
        if x+gw>w:y+=32;x=0
        assert y+gh<=h and alpha(bm).max()>0
        new[y:y+gh,x:x+gw]=bm
        v[0]=ord(c);v[4]=s.unpack('>f',s.pack('>I',1))[0];v[2]-=bx;v[3]+=top;v[5:9]=x,h*2-y-gh,gw,gh
        additions.append(s.pack('>I8f2I',*v));x+=gw+1
    # Preserve exact original texture indices and glyph metadata bytes.
    head=bytearray(b[:p['e']])
    s.pack_into('>I',head,12,s.unpack_from('>I',head,12)[0]+44*len(additions))
    s.pack_into('>I',head,32,p['n']+len(additions))
    flags=(p['flags']&~(1023<<10))|((h*2-1)<<10)
    s.pack_into('>I',head,p['ref']+16,flags)
    head+=b''.join(additions)
    second=bytearray(b[p['e']:p['start']]);delta=w*h*2
    s.pack_into('>I',second,12,s.unpack_from('>I',second,12)[0]+delta)
    s.pack_into('>I',second,32,p['groups'][0][2]+delta)
    for j,(ident,grp,off,ln) in enumerate(p['desc']):
        at=p['t']-p['e']+16*j
        if j==0:s.pack_into('>I',second,at+12,ln+delta)
        elif grp==0:s.pack_into('>I',second,at+8,off+delta)
    out=bytes(head)+bytes(second)+encode(new)+b[p['start']+len(p['atlas']):]
    validate_font(b,out)
    if use_assets:
        from glif_varliklari import apply_mask
        out=apply_mask(b,out)
    return out
def validate_font(old,new):
    a,p=parse(old),parse(new)
    assert p['n']==a['n']+6 and p['w']==a['w'] and p['h']==2*a['h']
    assert all(p['glyph'][k][1]==v[1] for k,v in a['glyph'].items())
    assert set(p['glyph'])-set(a['glyph'])==set(map(ord,MISSING))
    assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=set(p['glyph'])
    assert p['atlas'][-len(a['atlas']):]==a['atlas']
    assert new[p['start']+len(p['atlas']):]==old[a['start']+len(a['atlas']):]
    aa=decode(p['atlas'],p['w'],p['h']);used=np.zeros(aa.shape,bool)
    for c in MISSING:
        v=p['glyph'][ord(c)][1];x,y,w,h=map(int,v[5:9]);assert y>=a['h'] and x+w<=p['w'] and y+h<=p['h']
        yy=p['h']-y-h
        assert not used[yy:yy+h,x:x+w].any() and alpha(aa[yy:yy+h,x:x+w]).max()>0
        used[yy:yy+h,x:x+w]=True
    assert all(p['desc'][j]==(ident,grp,off+(len(a['atlas']) if grp==0 and j else 0),ln+(len(a['atlas']) if j==0 else 0)) for j,(ident,grp,off,ln) in enumerate(a['desc']))
    return 12
