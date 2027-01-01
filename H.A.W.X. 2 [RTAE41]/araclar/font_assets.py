"""RTAE41 existing native Tango glyph asset preservation; indexed PNG native palette.
Default producer consumes the seven editable cells per font. Bootstrap is one-time.
"""
from pathlib import Path
import struct,json,hashlib
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'varliklar/tango_glyphs'
PLAN=ASSETS/'font_plan.json'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RTAE41/kaynak/DATA/files/data/textures/fonts'
PATCH=ROOT/'yama/riivolution/RTAE41/files/data/textures/fonts'
NAMES=('tango_charlie_360','tango_charlie_menu48px')
DONORS={0x69:'i',0x81:'g',0x8d:'G',0x8f:'i',0x90:'I',0x9d:'scç',0x9e:'SCÇ'}
NEW=(0x81,0x8d,0x8f,0x90,0x9d,0x9e)
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(b):
    n=struct.unpack_from('<I',b)[0];assert len(b)==12+17*n
    return [(b[12+17*i],struct.unpack_from('<4I',b,13+17*i)) for i in range(n)]
def geom(b):
    assert struct.unpack_from('>I',b,0)[0]==0x20af30
    h,w=struct.unpack_from('>HH',b,0x14);fmt,off=struct.unpack_from('>II',b,0x18)
    assert fmt in (2,5) and w%8==h%4==0
    assert len(b)==off+(h//4)*(w//(8 if fmt==2 else 4))*32
    return (w,h,fmt,off)
def native_offsets(g,rect):
    w,h,fmt,off=g;x,y,gw,gh=rect
    assert gw>0 and gh>0 and x+gw<=w and y+gh<=h
    for yy in range(y,y+gh):
        for xx in range(x,x+gw):
            if fmt==2:yield off+((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8
            else:yield off+((yy//4)*(w//4)+xx//4)*32+(yy%4)*8+(xx%4)*2
def native_values(b,rect):
    g=geom(b);fmt=g[2]
    return [b[p] if fmt==2 else struct.unpack_from('>H',b,p)[0]for p in native_offsets(g,rect)]
def as_bytes(values,fmt):
    return bytes(values) if fmt==2 else struct.pack('>'+str(len(values))+'H',*values)
def rgba(value,fmt):
    if fmt==2:
        i=value>>4;a=value&15;return (i*17,i*17,i*17,a*17)
    if value&0x8000:
        return tuple(round(((value>>s)&31)*255/31)for s in (10,5,0))+(255,)
    return tuple(((value>>s)&15)*17 for s in (8,4,0))+(round(((value>>12)&7)*255/7),)
def palette_bytes(vals,fmt):
    colors=[rgba(v,fmt)for v in vals]
    return [v for color in colors for v in color[:3]]+[0]*(768-3*len(colors)),bytes([c[3]for c in colors]+[255]*(256-len(colors)))
def masked_sha(b,rects):
    g=geom(b);fmt=g[2];a=bytearray(b)
    for rect in rects:
        for p in native_offsets(g,rect):
            a[p]=0
            if fmt==5:a[p+1]=0
    return sha(a)
def load_plan():
    plan=json.loads(PLAN.read_text(encoding='utf-8'));assert set(plan)==set(NAMES)
    return plan
def source_check(p,so,st):
    assert sha(so)==p['source_off_sha256'] and sha(st)==p['source_tpl_sha256']
    assert list(geom(st))==p['source_geometry']
    old=rows(so);assert len(old)==p['old_records']
    # Native '-' and '#' have two source slots each; preserve ordered offsets.
    assert sha(so[12:])==p['source_ordered_off_records_sha256']
    aliases={f'{c:02x}':[list(r)for k,r in old if k==c]for c in {k for k,r in old}if sum(k==c for k,r in old)>1}
    assert aliases==p['source_alias_slots'],'native source alias slots changed'
    lookup=dict(old)
    for c in p['cells']:
        for donor in c['donors']:
            code=donor['code'];rect=lookup[code];assert list(rect)==donor['rect']
            assert sha(as_bytes(native_values(st,rect),geom(st)[2]))==donor['native_sha256']
    return old
def mask_values(p,cell,im=None):
    if im is None:
        with Image.open(ASSETS/cell['png']) as q:
            q.load();im=q.copy()
    assert im.mode=='P' and im.size==tuple(cell['rect'][2:]),'native indexed mask geometry'
    pal,alpha=palette_bytes(p['palette_native_values'],p['source_geometry'][2])
    assert im.getpalette()==pal,'native mask palette changed'
    assert im.info.get('transparency',b'')==alpha,'native mask alpha palette changed'
    ix=list(im.tobytes());vals=p['palette_native_values'];assert all(0<=i<len(vals) for i in ix),'native mask index outside palette'
    return [vals[i]for i in ix]
def cell_expectations(name,so,st,images=None):
    name=name.lower();p=load_plan()[name];old=source_check(p,so,st)
    expected={}
    for c in p['cells']:
        code=c['code'];rect=tuple(c['rect']);vals=mask_values(p,c,None if images is None else images.get(code))
        expected[code]=(rect,as_bytes(vals,p['source_geometry'][2]),c['baseline_cell_sha256'])
    assert set(expected)=={0x69,*NEW}
    assert expected[0x69][0]==dict(old)[0x69]
    assert [(c,expected[c][0])for c in NEW]==[(x[0],tuple(x[1]))for x in p['appended_records']]
    return p,old,expected
def build(name,so,st,images=None):
    name=name.lower();p,old,expected=cell_expectations(name,so,st,images);w,oldh,fmt,off=geom(st);newh=p['output_geometry'][1]
    assert p['output_geometry']==[w,newh,fmt,off] and newh>oldh and newh%4==0
    # Original source bytes plus zero-initialized native tile rows as prior builder.
    tpl=bytearray(st)+bytearray((newh-oldh)//4*(w//(8 if fmt==2 else 4))*32)
    struct.pack_into('>H',tpl,0x14,newh)
    offnew=bytearray(so);struct.pack_into('<I',offnew,0,len(old)+len(NEW))
    for code in NEW:offnew+=bytes([code])+struct.pack('<4I',*expected[code][0])
    for code,(rect,raw,baseline) in expected.items():
        for j,at in enumerate(native_offsets(geom(tpl),rect)):
            if fmt==2:tpl[at]=raw[j]
            else:tpl[at:at+2]=raw[j*2:j*2+2]
    tpl=bytes(tpl);offnew=bytes(offnew)
    assert sha(offnew)==p['baseline_off_sha256'],'native OFF ordered aliases/metrics changed'
    assert masked_sha(tpl,[v[0]for v in expected.values()])==p['noneditable_tpl_sha256'],'noneditable source atlas bytes changed'
    if all(sha(raw)==baseline for rect,raw,baseline in expected.values()):assert sha(tpl)==p['baseline_tpl_sha256'],'unchanged mask output differs'
    report={'ad':name,'fmt':fmt,'boyut':(len(st),len(tpl)),'h':(oldh,newh),'glyphs':6,'kodlar':[hex(c)for c in NEW]}
    return offnew,tpl,report
def bootstrap():
    assert not PLAN.exists() and not ASSETS.exists(),'never overwrite editable existing masks'
    import yama_uret as y
    # Establish full original producer equality before emitting any asset.
    prepared=[]
    for n in NAMES:
        so=(SOURCE/(n+'.off')).read_bytes();st=(SOURCE/(n+'.tpl')).read_bytes()
        bo=(PATCH/(n+'.off')).read_bytes();bt=(PATCH/(n+'.tpl')).read_bytes()
        old=y.font_isle_procedural(n,so,st);assert old[0]==bo and old[1]==bt
        oldr=rows(so);newr=rows(bo);assert newr[:len(oldr)]==oldr
        add=newr[len(oldr):];assert [c for c,r in add]==list(NEW)
        orig=dict(oldr);current=dict(newr);fmt=geom(st)[2]
        values={c:native_values(bt,current[c])for c in (0x69,*NEW)}
        pal=sorted({v for vv in values.values()for v in vv});assert len(pal)<=256
        p={'source_off_sha256':sha(so),'source_tpl_sha256':sha(st),'source_geometry':list(geom(st)),'old_records':len(oldr),'source_ordered_off_records_sha256':sha(so[12:]),'source_alias_slots':{f'{c:02x}':[list(r)for k,r in oldr if k==c]for c in {k for k,r in oldr}if sum(k==c for k,r in oldr)>1},'baseline_off_sha256':sha(bo),'baseline_tpl_sha256':sha(bt),'output_geometry':list(geom(bt)),'appended_records':[(c,list(r))for c,r in add],'palette_native_values':pal,'noneditable_tpl_sha256':masked_sha(bt,[current[c]for c in values]),'cells':[]}
        pics=[]
        for c in (0x69,*NEW):
            rect=current[c];donors=[{'code':ord(d),'rect':list(orig[ord(d)]),'native_sha256':sha(as_bytes(native_values(st,orig[ord(d)]),fmt))}for d in DONORS[c]]
            filename=f'{n}/0x{c:02x}.png'
            p['cells'].append({'code':c,'rect':list(rect),'png':filename,'baseline_cell_sha256':sha(as_bytes(values[c],fmt)),'donors':donors})
            im=Image.new('P',rect[2:]);colors,alpha=palette_bytes(pal,fmt);im.putpalette(colors);im.putdata([pal.index(v)for v in values[c]])
            im.info['transparency']=alpha;pics.append((filename,im))
        prepared.append((n,p,pics))
        print(n,'full procedural source output exact',len(pal),'native palette values, seven cells')
    ASSETS.mkdir(parents=True,exist_ok=False)
    for n,p,pics in prepared:
        for fn,im in pics:
            path=ASSETS/fn;path.parent.mkdir(exist_ok=True);im.save(path)
    PLAN.write_text(json.dumps({n:p for n,p,pics in prepared},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def check():
    for n in NAMES:
        so=(SOURCE/(n+'.off')).read_bytes();st=(SOURCE/(n+'.tpl')).read_bytes()
        a,b,_=build(n,so,st)
        assert a==(PATCH/(n+'.off')).read_bytes() and b==(PATCH/(n+'.tpl')).read_bytes()
    print('FONT ASSET HATA 0: both current OFF/TPL outputs byte exact, 14 editable indexed PNG cells')
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--bootstrap']:bootstrap()
    else:assert not sys.argv[1:];check()

