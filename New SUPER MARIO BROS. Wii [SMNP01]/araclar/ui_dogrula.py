"""Independent HOME/strap validation, all source and non-target bytes guarded."""
import csv,io,struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SMNP01/ui-audit/files'
HOME='EU/HomeButton2/homeBtn_ENG.arc'
STRAP='EU/EngEU/Layout/wiiStrap/wiiStrap.arc'
CSV_PATHS=('HomeButton2/home.csv','HomeButton2/home_nosave.csv')
def sha(x):return hashlib.sha256(x).hexdigest()
def u32(b,p):return int.from_bytes(b[p:p+4],'big')
def specs(n):
    with (ROOT/'ceviri'/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(b):
    assert b[:2]==b'\xfe\xff'
    return list(csv.reader(io.StringIO(b[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def archive(raw):
    assert raw[:4]==bytes.fromhex('55aa382d')
    root=u32(raw,4);count=u32(raw,root+8);names=root+12*count
    stack=[(count,'')];out={}
    for i in range(1,count):
        p=root+12*i;tag,o,n=struct.unpack_from('>III',raw,p)
        a=names+(tag&0xffffff);name=raw[a:raw.index(0,a)].decode('ascii');path=stack[-1][1]+'/'+name
        while i>=stack[-1][0]:stack.pop()
        path=stack[-1][1]+'/'+name
        if tag>>24:stack.append((n,path));continue
        assert o+n<=len(raw) and path not in out;out[path]=(p,o,n)
    return out
def tpl(b):
    assert b[:4]==bytes.fromhex('0020af30') and u32(b,4)==1
    table=u32(b,8);p=u32(b,table)
    h,w,fmt,off=struct.unpack_from('>HHII',b,p)
    return w,h,fmt,off
def i4pixel(b,w,o,x,y):
    p=o+32*((y//8)*(w//8)+x//8)+(y%8)*4+x%8//2
    return (b[p]>>(0 if x%2 else 4))&15
def i4_bounds(b):
    w,h,f,o=tpl(b);assert f==0
    coords=[(x,y) for y in range(h) for x in range(w) if i4pixel(b,w,o,x,y)>2]
    assert coords
    return min(x for x,y in coords),min(y for x,y in coords),1+max(x for x,y in coords),1+max(y for x,y in coords)

def home_font(a,b,needed):
    # Independent plain RFNT structures; no builder/font helper imported.
    from dogrula import Font
    x,y=Font(a),Font(b)
    assert x.fmt==y.fmt==0
    for f in ('cw','ch','baseline','maxcw','sheet_size','fmt','cols','rows','w','h','first','ptr'):
        assert getattr(x,f)==getattr(y,f),f
    assert len(x.cmap)==108 and x.sheets==14 and y.sheets>=x.sheets
    assert all(y.cmap[c]==g and x.metric(g)==y.metric(g) and x.pixels(g)==y.pixels(g) for c,g in x.cmap.items())
    assert all(x.metric(g)==y.metric(g) for g in range(x.first,x.last+1))
    missing=needed-set(x.cmap);assert set(y.cmap)-set(x.cmap)==missing and len(missing)==13
    added=set(y.cmap[c] for c in missing);assert min(added)>max(x.cmap.values()) and len(added)==len(missing)
    permitted=set()
    for c in missing:
        g=y.cmap[c];assert any(y.pixels(g)) and y.metric(g)[1] and y.metric(g)[2]
        permitted.update(y.nibble_offsets(g))
    for i,(old,new) in enumerate(zip(x.tex,y.tex)):
        if old>>4!=new>>4:assert i*2 in permitted
        if old&15!=new&15:assert i*2+1 in permitted
    assert needed<=set(y.cmap)
    return len(x.cmap),len(missing)
def validate_home(patch):
    ps=specs('home_prompts.csv');ls=specs('home_labels.csv')
    assert len(ps)==8 and len(ls)==18
    for path in CSV_PATHS:
        a=(SOURCE/path).read_bytes();b=(patch/path).read_bytes();before,after=table(a),table(b)
        spec=[r for r in ps if r['path']==path];assert len(before)==len(after)==len(spec)==4
        restored=b[2:].decode('utf-16be')
        for row in spec:
            i=int(row['row']);en,tr=row['EN'],row['TR']
            assert sha(a)==row['source_sha256'] and before[i][1]==en and after[i]==before[i][:1]+[tr]+before[i][2:]
            assert en.count('\r\n')==tr.count('\r\n') and [c for c in en if c in '①②']==[c for c in tr if c in '①②']
            quote='"'+tr.replace('"','""')+'"'
            assert restored.count(quote)==1
            restored=restored.replace(quote,'"'+en.replace('"','""')+'"',1)
        assert b'\xfe\xff'+restored.encode('utf-16be')==a
    a=(SOURCE/HOME).read_bytes();b=(patch/HOME).read_bytes();aa,bb=archive(a),archive(b)
    assert sha(a)=='9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2'
    assert aa.keys()==bb.keys()
    restored=bytearray(b[:len(a)]);spec={r['member']:r for r in ls}
    changed=unchanged=0;old_glyphs=new_glyphs=0
    for path,(p,o,n) in aa.items():
        q,z,m=bb[path];assert q==p
        v=a[o:o+n];w=b[z:z+m];name=path.rsplit('/',1)[-1]
        if name in spec:
            row=spec[name];assert sha(v)==row['source_sha256'] and (o,n)==(z,m) and tpl(v)==tpl(w)
            _,_,fmt,start=tpl(v);assert fmt==0 and v[:start]==w[:start]
            if row['EN']==row['TR']:
                assert v==w;unchanged+=1
            else:
                assert v!=w
                x0,y0,x1,y1=i4_bounds(w);wi,he,_,_=tpl(w)
                assert 0<=x0<x1<=wi and 0<=y0<y1<=he
                restored[o+start:o+n]=v[start:];changed+=1
        elif v[:4]==b'RFNT':
            assert z>=len(a) and z%32==0 and not any(b[len(a):z])
            assert b[o:o+n]==v and not any(b[z+m:])
            needed={ord(c) for r in ps for c in r['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
            old_glyphs,new_glyphs=home_font(v,w,needed)
            restored[p+4:p+12]=a[p+4:p+12]
        else:
            assert (o,n)==(z,m) and v==w,(path,o,z)
    assert (changed,unchanged)==(14,4) and bytes(restored)==a
    print('HOME HATA 0 | 8 English prompt cells, 14 I4 masks, 4 invariant labels,',old_glyphs,'original glyphs,',new_glyphs,'new glyphs; all other bytes exact')
    return old_glyphs,new_glyphs

def color565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def cmpr_colors(a,b):
    x,y=color565(a),color565(b)
    if a>b:return (x,y,tuple((2*i+j)//3 for i,j in zip(x,y)),tuple((i+2*j)//3 for i,j in zip(x,y)))
    return x,y,tuple((i+j)//2 for i,j in zip(x,y)),None

def validate_strap(patch):
    a=(SOURCE/STRAP).read_bytes();b=(patch/STRAP).read_bytes()
    assert sha(a)=='412bfbb348555db37e38fd703c0becfe4d4a673bd16c21be58c6f37cb4d770a2'
    aa,bb=archive(a),archive(b);assert aa==bb and len(a)==len(b)
    specs_by={r['member']:r for r in specs('strap.csv')};assert len(specs_by)==3
    restored=bytearray(b);changed_pixels=changed_blocks=0;found=set()
    for path,(p,o,n) in aa.items():
        name=path.rsplit('/',1)[-1];v=a[o:o+n];w=b[o:o+n]
        if name not in specs_by:
            assert v==w;continue
        r=specs_by[name];found.add(name)
        assert sha(v)==r['source_sha256'] and tpl(v)==tpl(w)
        wi,he,fmt,start=tpl(v);x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert 0<=x0<x1<=wi and 0<=y0<y1<=he and v[:start]==w[:start]
        changed=ink=0
        if fmt==5:
            assert r['style']=='cyan'
            for ty in range(he//4):
                for tx in range(wi//4):
                    q=start+32*(ty*(wi//4)+tx)
                    for k in range(16):
                        x,y=tx*4+k%4,ty*4+k//4;pos=q+2*k
                        old=int.from_bytes(v[pos:pos+2],'big');new=int.from_bytes(w[pos:pos+2],'big')
                        if not (x0<=x<x1 and y0<=y<y1):continue
                        for c in (old,new):
                            rr,gg,bb=(c>>10)&31,(c>>5)&31,c&31
                            assert c&0x8000 and rr<=gg<=bb
                        changed+=old!=new;ink+=new!=65535
                        restored[o+pos:o+pos+2]=v[pos:pos+2]
            changed_pixels+=changed
        elif fmt==14:
            assert r['style']=='gray' and not any(q%4 for q in (x0,y0,x1,y1))
            for ty in range(he//8):
                for tx in range(wi//8):
                    q=start+32*(ty*(wi//8)+tx)
                    for k in range(4):
                        x,y=tx*8+(k%2)*4,ty*8+(k//2)*4;pos=q+8*k
                        if not (x0<=x<x1 and y0<=y<y1):continue
                        for raw in (v,w):
                            p1,p2,idx=struct.unpack_from('>HHI',raw,pos);cs=cmpr_colors(p1,p2)
                            for i in range(16):
                                color=cs[(idx>>(30-2*i))&3]
                                assert color is not None and max(color)-min(color)<=9
                                if raw is w:ink+=min(color)<230
                        changed+=v[pos:pos+8]!=w[pos:pos+8]
                        restored[o+pos:o+pos+8]=v[pos:pos+8]
            changed_blocks+=changed
        else:raise ValueError(fmt)
        assert changed>50 and ink>150,(name,changed,ink)
    assert found==set(specs_by) and bytes(restored)==a
    print('STRAP HATA 0 | 3 native text regions;',changed_pixels,'RGB5A3 pixels,',changed_blocks,'CMPR 4x4 blocks; all outside byte-exact')
    return changed_pixels,changed_blocks
def validate_ui(patch):
    a,b=validate_home(patch);validate_strap(patch)
    return {HOME,STRAP,*CSV_PATHS}
