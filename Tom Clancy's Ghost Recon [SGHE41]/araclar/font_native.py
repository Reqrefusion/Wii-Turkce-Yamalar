"""SGHE41 native NLG font resources: directory, glyph cells, GX IA8 pages/mips."""
from pathlib import Path
import struct,re,hashlib,collections
import numpy as np

TARGET=dict(zip('ğĞıİşŞçÇüÜöÖ','gGiIsScCuUoO'))
FONTS=('Impact18.res','TANGO_CHARLIE_BOLD20.res','TANGO_CHARLIE_REG14.res','TANGO_CHARLIE_REG20.res','waukegan20.res')
PATCH_FONTS=('Impact18.res','TANGO_CHARLIE_REG20.res','waukegan20.res')
GLYPH=re.compile(r'Glyph (\S+) Width (\d+) (\d+) (-?\d+)$')
def sha(b):return hashlib.sha256(b).hexdigest()
def unswizzle(raw,n):
    return np.frombuffer(raw,dtype=np.uint8).reshape(n//4,n//4,4,4,2).transpose(0,2,1,3,4).reshape(n,n,2).copy()
def swizzle(a):
    n=a.shape[0];assert a.shape==(n,n,2) and n%4==0 and a.dtype==np.uint8
    return a.reshape(n//4,4,n//4,4,2).transpose(0,2,1,3,4).reshape(-1).tobytes()
def layout(records,ps,pc,rh):
    cells={};p=row=x=0
    for c,adv,w,f3,line in records:
        assert c not in cells and 0<w<=ps
        if x+w>ps:row+=1;x=0
        if (row+1)*rh>ps:p+=1;row=0;x=0
        assert p<pc
        cells[c]=(p,x,row*rh,w,rh)
        x+=w
    return cells

def parse(b):
    table,n=struct.unpack_from('>II',b)
    assert table==32 and n>=2 and 16+table+12*n<=len(b)
    entries=[struct.unpack_from('>III',b,table+12*j) for j in range(n)]
    offsets=[32*o for _,o,z in entries]
    assert offsets==sorted(set(offsets))
    for j,(h,o,z) in enumerate(entries):
        pos=32*o
        assert pos+z<=len(b)
        stop=offsets[j+1] if j+1<n else len(b)
        assert stop==(pos+z+31)&~31 and b[pos+z:stop]==bytes(stop-pos-z)
    assert b[table+12*n:offsets[0]]==bytes(offsets[0]-table-12*n)
    fp=offsets[-1];footer=b[fp:fp+entries[-1][2]]
    assert footer.startswith(b'NLG Font')
    txt=footer.decode('latin1');ps,pc=map(int,re.search(r'PageSize (\d+) PageCount (\d+)',txt).groups())
    rh=int(re.search(r'Height (\d+) RenderHeight (\d+)',txt).group(2))
    assert pc==n-1 and ps%4==0
    lines=txt.split('\r\n');records=[];lineids=[]
    for j,line in enumerate(lines):
        m=GLYPH.fullmatch(line)
        if m:
            token=m[1];c=ord(token) if len(token)==1 else int(token)
            records.append((c,int(m[2]),int(m[3]),int(m[4]),line))
            lineids.append(j)
    assert lineids==list(range(lineids[0],lineids[-1]+1))
    assert lines[lineids[-1]+1].startswith('Kern ')
    insert=len(('\r\n'.join(lines[:lineids[-1]+1])+'\r\n').encode('latin1'))
    cells=layout(records,ps,pc,rh)
    pages=[];locations=[]
    for h,o,z in entries[:-1]:
        pos=32*o;d=b[pos:pos+z];assert d[8:12]==b'WII\0' and d[20:24]==b'USH\x02'
        assert struct.unpack_from('>HH',d,14)==(ps,ps)
        mip=d[24];assert mip==d[25] and mip>=1
        sizes=[ps>>j for j in range(mip)];assert min(sizes)>=4
        assert z==0x70+sum(2*sz*sz for sz in sizes)
        loc=[];pg=[];q=pos+0x70
        for sz in sizes:
            loc.append((q,sz));pg.append(unswizzle(b[q:q+2*sz*sz],sz));q+=2*sz*sz
        assert q==pos+z
        pages.append(pg);locations.append(loc)
    occ=np.zeros((pc,ps,ps),bool)
    for p,x,y,w,rh in cells.values():occ[p,y:y+rh,x:x+w]=True
    for p,pg in enumerate(pages):assert not np.any(pg[0][~occ[p]]),'source outside glyph cells not blank'
    return dict(entries=entries,fp=fp,footer=footer,insert=insert,ps=ps,pc=pc,rh=rh,records=records,
                cells=cells,pages=pages,locations=locations,occ=occ)

def cell(p,c):
    page,x,y,w,h=p['cells'][c];return p['pages'][page][0][y:y+h,x:x+w].copy()
def bbox(m):
    ys,xs=np.nonzero(m[:,:,0]>40)
    assert len(xs)>0
    return int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())

def dots(m):
    mask=(m[:,:,0]>40).any(axis=1);r=np.nonzero(mask)[0];assert len(r)
    start=int(r[0]);j=start
    while j<len(mask) and mask[j]:j+=1
    end=j
    while j<len(mask) and not mask[j]:j+=1
    assert j<len(mask),'native lowercase i lacks separated dot'
    dot=m[start:end].copy()
    xs=np.nonzero(np.any(dot!=0,axis=(0,2)))[0];assert len(xs)
    return start,j,dot[:,int(xs[0]):int(xs[-1])+1]
def newglyph(src,t,c):
    m=cell(src,ord(c));out=m.copy();x0,y0,x1,y1=bbox(m)
    visible=m[(m[:,:,0]>40)]
    ink=np.array(collections.Counter(map(tuple,visible)).most_common(1)[0][0],dtype=np.uint8)
    if t in 'ğĞ':
        w=min(m.shape[1],max(4,round((x1-x0+1)*.68)));hb=3
        cx=(x0+x1)/2;top=y0-hb-1;assert top>=0
        for j in range(w):
            u=j/max(1,w-1)
            yy=top+round(4*u*(1-u)*(hb-2));xx=int(round(cx-(w-1)/2))+j
            for dy in (0,1):
                if 0<=xx<m.shape[1]:
                    assert not np.any(m[yy+dy,xx])
                    out[yy+dy,xx]=ink
    elif t=='ı':
        start,end,dot=dots(m)
        out[:end]=0
    elif t in 'İöÖüÜ':
        _,_,dot=dots(cell(src,ord('i')))
        dh,dw=dot.shape[:2]
        count=1 if t=='İ' else 2
        span=count*dw+(count-1)
        assert span<=m.shape[1]
        x=max(0,min(m.shape[1]-span,int(round((x0+x1-span+1)/2))));y=y0-dh-1
        assert y>=0 and not np.any(m[y:y+dh,x:x+span])
        for j in range(count):out[y:y+dh,x+j*(dw+1):x+j*(dw+1)+dw]=dot
    else:
        cx=(x0+x1+1)//2;y=int(np.nonzero(np.any(m!=0,axis=2))[0].max())+1;h=4
        assert y+h<=m.shape[0]
        for dy in range(h):
            for xx in (cx,cx+1):
                if xx<m.shape[1]:
                    assert not np.any(m[y+dy,xx])
                    out[y+dy,xx]=ink
        if cx>0:
            assert not np.any(m[y+h-1,cx-1]);out[y+h-1,cx-1]=ink
    assert np.any(out[:,:,0]) and np.any(out!=m),t
    return out

def scope(parsed):
    f=parsed['footer']
    if b'Font "Impact" 18' in f:return dict(list(TARGET.items())[:10])
    if b'Font "TANGO_CHARLIE_REG" 20' in f:return dict(list(TARGET.items())[:6])
    if b'Font "waukegan" 20' in f:return TARGET
    return TARGET

def make_plan(b):
    parsed=parse(b);R={r[0]:r for r in parsed['records']};targets=scope(parsed);targetcodes=set(map(ord,targets))
    if targetcodes<=set(R):
        assert all(cell(parsed,c).any() for c in targetcodes)
        return None,None
    assert not targetcodes&set(R)
    mats={t:newglyph(parsed,t,c) for t,c in targets.items()}
    # Normally retain donor widths. REG20 has no extra row: trim *only* zero right margin.
    widths={t:m.shape[1] for t,m in mats.items()}
    def records():
        return [(ord(t),R[ord(c)][1],widths[t],R[ord(c)][3],f'Glyph {ord(t)} Width {R[ord(c)][1]} {widths[t]} {R[ord(c)][3]}') for t,c in targets.items()]
    try:full=layout(parsed['records']+records(),parsed['ps'],parsed['pc'],parsed['rh'])
    except AssertionError:
        # Source page capacity can be recovered without squeezing any actual ink.
        fit=False
        while not fit:
            progress=False
            for t in targets:
                m=mats[t];c=TARGET[t];adv=R[ord(c)][1]
                # Retain at least one original zero column between neighbors.
                if widths[t]>max(adv,2) and not np.any(m[:,widths[t]-2:widths[t],:]):
                    widths[t]-=1;progress=True
                    try:
                        full=layout(parsed['records']+records(),parsed['ps'],parsed['pc'],parsed['rh'])
                        fit=True;break
                    except AssertionError:pass
            assert progress or fit,'source-bound zero-padding trim cannot fit'
        full=layout(parsed['records']+records(),parsed['ps'],parsed['pc'],parsed['rh'])
    rec=records();strip=np.zeros((parsed['rh'],sum(widths.values()),2),dtype=np.uint8);entries=[];sx=0
    for t,c in targets.items():
        m=mats[t];w=widths[t];assert not np.any(m[:,w:,:])
        strip[:,sx:sx+w]=m[:,:w]
        donor=R[ord(c)];r=next(r for r in rec if r[0]==ord(t))
        entries.append(dict(target=t,donor=c,source_line=donor[4],target_line=r[4],
                            source_rect=list(parsed['cells'][ord(c)]),target_rect=list(full[ord(t)]),
                            strip_x=sx,width=w))
        sx+=w
    return entries,strip

def rebuild(b,entries,strip):
    p=parse(b);R={r[0]:r for r in p['records']};targets=scope(p)
    if entries is None:
        assert strip is None and set(map(ord,TARGET))<=set(R)
        return b
    assert strip.shape[0]==p['rh'] and strip.ndim==3 and strip.shape[2]==2 and strip.dtype==np.uint8
    rs=[]
    for e in entries:
        t=e['target'];c=e['donor'];assert targets[t]==c and e['source_line']==R[ord(c)][4]
        m=GLYPH.fullmatch(e['target_line']);assert m and int(m[1])==ord(t)
        adv,w,f3=map(int,m.groups()[1:]);assert adv==R[ord(c)][1] and f3==R[ord(c)][3] and 0<w<=R[ord(c)][2] and w==e['width']
        rs.append((ord(t),adv,w,f3,e['target_line']))
    assert [r[0] for r in rs]==list(map(ord,targets))
    cells=layout(p['records']+rs,p['ps'],p['pc'],p['rh'])
    assert all(cells[c]==r for c,r in p['cells'].items())
    pages=[[a.copy() for a in ls] for ls in p['pages']]
    added=np.zeros_like(p['occ']);seen=np.zeros(strip.shape[:2],bool)
    for e,r in zip(entries,rs):
        t=e['target'];c=e['donor'];assert list(p['cells'][ord(c)])==e['source_rect']
        pg,x,y,w,h=cells[ord(t)];assert list((pg,x,y,w,h))==e['target_rect']
        sx=e['strip_x'];assert 0<=sx<=strip.shape[1]-w
        a=strip[:,sx:sx+w];assert not seen[:,sx:sx+w].any() and np.any(a[:,:,0])
        seen[:,sx:sx+w]=True
        assert not p['occ'][pg,y:y+h,x:x+w].any() and not np.any(pages[pg][0][y:y+h,x:x+w]) and not added[pg,y:y+h,x:x+w].any()
        pages[pg][0][y:y+h,x:x+w]=a;added[pg,y:y+h,x:x+w]=True
    assert not np.any(strip[~seen])
    # Update lower mip texels only where the entire base footprint belongs to a new glyph
    # and the source texel was blank; all original mip pixels survive exactly.
    for pg,ls in enumerate(pages):
        for j,a in enumerate(ls[1:],1):
            side=a.shape[0];factor=1<<j
            eligible=added[pg].reshape(side,factor,side,factor).all(axis=(1,3))
            source_blank=(p['pages'][pg][j]==0).all(axis=2)
            color=(ls[0].astype(np.uint32).reshape(side,factor,side,factor,2).sum(axis=(1,3))+(factor*factor//2))//(factor*factor)
            mask=eligible&source_blank
            a[mask]=color.astype(np.uint8)[mask]
    out=bytearray(b[:p['fp']])
    for pg,ls in enumerate(pages):
        for j,a in enumerate(ls):
            off,side=p['locations'][pg][j];out[off:off+2*side*side]=swizzle(a)
    footer=p['footer'];insert=p['insert'];new_lines=('\r\n'.join(r[4] for r in rs)+'\r\n').encode('latin1')
    footer=footer[:insert]+new_lines+footer[insert:]
    struct.pack_into('>I',out,0x20+12*(len(p['entries'])-1)+8,len(footer))
    out+=footer;out+=bytes((-len(out))%32)
    parse(bytes(out))
    return bytes(out)
