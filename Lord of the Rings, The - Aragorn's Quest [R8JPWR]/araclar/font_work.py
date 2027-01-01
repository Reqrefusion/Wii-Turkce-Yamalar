"""Editable new-glyph cells only; existing native atlas pages never copied."""
import hashlib,json,struct
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parent.parent
F=ROOT/'varliklar/fontlar'
from font_geometri_denetim import BASE
from rgba8_dogrula import fnc
DST=ROOT/'yama/riivolution/R8JPWR/files/Data/font'
TR='\u011e\u011f\u0130\u0131\u015e\u015f'
LATIN='\u00c7\u00e7\u00d6\u00f6\u00dc\u00fc'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads((F/'glyph_plan.json').read_text(encoding='utf8'))
def key(f,a):return sha(f)+':'+sha(a)
def chunks(a):
    import re
    wide=a[:4]==b'FTBG';assert wide or a[:4]==b'FTBX'
    ns=32 if wide else 16;off=12;result={}
    for _ in range(struct.unpack_from('<I',a,8)[0]):
        n=struct.unpack_from('<I',a,off+4)[0]+8;c=a[off:off+n]
        name=c[8:8+ns].split(b'\0')[0].decode();m=re.search(r'(\d+)(_alpha)?$',name);assert m
        p,alpha=(int(name[-1]) if name.startswith('nottke2') else int(m[1])),bool(m[2]);w,h=struct.unpack_from(('>' if wide else '<')+'II',c,8+ns)
        if alpha:fmt='I8' if c[62:64]==b'8I' else 'I4'
        elif c[40:44]==b'P8\0\0':fmt='P8'
        elif (wide and c[60:64]==b'1TXD') or c[40:44]==b'DXT1':fmt='CMPR'
        elif wide and c[62:64]==b'8I':fmt='I8'
        else:fmt='RGBA8'
        z=w*h*(4 if fmt=='RGBA8' else 1) if fmt not in ('I4','CMPR') else w*h//2
        q=off+n-z;assert q>=off
        palette=None
        if fmt=='P8':palette=list(struct.unpack_from('>256H',a,q-520))
        result[p,alpha]={'offset':q,'w':w,'h':h,'format':fmt,'header_sha':sha(a[off:q]),'palette':palette}
        off+=n
    assert off==len(a);return result
def address(t,x,y):
    w=t['w'];q=t['offset'];fmt=t['format']
    if fmt=='RGBA8':
        k=q+64*((y//4)*(w//4)+x//4)+2*((y%4)*4+x%4);return (k+1,k+32,k+33,k)
    if fmt in ('P8','I8'):return q+((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8
    if fmt=='I4':return q+((y//8)*(w//8)+x//8)*32+(y%8)*4+x%8//2,4 if x%2==0 else 0
    assert fmt=='CMPR';return q+((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8+4+y%4,6-2*(x%4)
def pixel(a,t,x,y):
    ad=address(t,x,y);fmt=t['format']
    if fmt=='RGBA8':return tuple(a[k] for k in ad)
    if fmt in ('P8','I8'):return a[ad]
    k,shift=ad;return ((a[k]>>shift)&(15 if fmt=='I4' else 3))*(17 if fmt=='I4' else 85)
def put(a,t,x,y,v):
    ad=address(t,x,y);fmt=t['format']
    if fmt=='RGBA8':
        for k,b in zip(ad,v):a[k]=b
    elif fmt in ('P8','I8'):a[ad]=v
    else:
        k,shift=ad;m=15 if fmt=='I4' else 3;unit=17 if fmt=='I4' else 85
        assert v%unit==0
        a[k]=(a[k]&~(m<<shift))|((v//unit)<<shift)
def layout(f,a,fn,an):
    n,old,_,lo=fnc(f);nn,new,ss,ln=fnc(fn);pages=chunks(an);sourcepages=chunks(a)
    chars=TR+(LATIN if len(new)==227 else '')
    assert len(new)==len(old)+len(chars) and all(old[k]==new[k] for k in old)
    assert all(ln(ord(c))!=lo(ord(c)) if ord(c)<256 else ln(ord(c))>=247 for c in chars)
    assert ss[1]==2
    meta={'source_fnc_sha':sha(f),'source_btf_sha':sha(a),'output_fnc_sha':sha(fn),'source_pages':n,'output_pages':nn,
        'source_lookup_sha':sha(f[-512:]),'output_lookup_sha':sha(fn[-1024:]),'glyphs':[]}
    used=set()
    for c in chars:
        gid=ln(ord(c));adv,l,k,raw=new[gid];assert k==0
        for i,(p,x,y,bx,by,w,h) in enumerate(struct.iter_unpack('<H6B',raw)):
            assert (p,False) not in sourcepages and p<nn
            alpha=(p,True) in pages;t=pages[p,alpha]
            assert x+w<=t['w'] and y+h<=t['h']
            coords={(p,alpha,xx,yy) for yy in range(y,y+h) for xx in range(x,x+w)}
            assert not used&coords;used|=coords
            fmt=t['format'];mode='RGBA' if fmt=='RGBA8' else 'L'
            im=Image.new(mode,(w,h));im.putdata([pixel(an,t,xx,yy) for yy in range(y,y+h) for xx in range(x,x+w)])
            info={'char':c,'gid':gid,'layer':i,'advance':adv,'record':[p,x,y,bx,by,w,h],
                  'plane':'alpha' if alpha else 'main','format':fmt,'page_width':t['w'],'page_height':t['h'],
                  'header_sha':t['header_sha'],'palette':t['palette'],'mode':mode,'size':[w,h]}
            meta['glyphs'].append(info)
            yield meta,info,im,t
def write_plan():
    F.mkdir(parents=True,exist_ok=True);groups={};bindings=[]
    for fp in sorted(DST.rglob('*.fnc')):
        rel=fp.relative_to(DST);srcf=BASE/rel
        ap=next(p for p in fp.parent.glob('*.btf') if p.stem.lower()==fp.stem[:-1].lower());srca=BASE/ap.relative_to(DST)
        f,a,fn,an=[p.read_bytes() for p in (srcf,srca,fp,ap)]
        k=key(f,a);bindings.append({'fnc':rel.as_posix(),'btf':ap.relative_to(DST).as_posix(),'key':k})
        if k in groups:
            assert groups[k]['output_fnc_sha']==sha(fn) and groups[k]['baseline_btf_sha']==sha(an);continue
        allrows=list(layout(f,a,fn,an));meta=allrows[0][0];meta['baseline_btf_sha']=sha(an)
        # Separate strip per format/plane, so native palette indexes and alpha/selectors remain lossless.
        for fmt in sorted({row[1]['format'] for row in allrows}):
            rs=[r for _,r,im,t in allrows if r['format']==fmt];ims=[im for _,r,im,t in allrows if r['format']==fmt]
            strip=Image.new(ims[0].mode,(sum(i.width for i in ims),max(i.height for i in ims)));x=0
            name=f'{len(groups):02d}_{fp.stem}_{fmt}.png'
            for r,im in zip(rs,ims):
                strip.paste(im,(x,0));r['png']=name;r['crop']=[x,0,x+im.width,im.height];r['strip_size']=list(strip.size);r['baseline_pixel_sha']=sha(im.tobytes());x+=im.width
            strip.save(F/name)
        groups[k]=meta
    assert len(bindings)==25 and sum(len(x['glyphs']) for x in groups.values())>138
    (F/'glyph_plan.json').write_text(json.dumps({'version':1,'sources':groups,'bindings':bindings},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('EXPORT',len(groups),'unique',len(bindings),'physical fonts',sum(len(x['glyphs']) for x in groups.values()),'unique fragments')
def apply(f,a,fn,an):
    p=load()['sources'][key(f,a)];out=bytearray(an);rows=list(layout(f,a,fn,an));assert len(rows)==len(p['glyphs'])
    for (_,r,_,t),want in zip(rows,p['glyphs']):
        assert all(want[k]==v for k,v in r.items())
        assert want['mode'] in ('L','RGBA')
        im=Image.open(F/want['png']);assert im.mode==want['mode'] and list(im.size)==want['strip_size']
        im=im.crop(want['crop']);assert list(im.size)==want['size']
        _,x,y,bx,by,w,h=r['record']
        for yy in range(h):
            for xx in range(w):put(out,t,x+xx,y+yy,im.getpixel((xx,yy)))
    assert sha(fn)==p['output_fnc_sha']
    return fn,bytes(out)
def verify_assets():
    plan=load();seen=set();glyphs=0
    for r in plan['bindings']:
        fp=Path(r['fnc']);ap=Path(r['btf']);f,a,fn,an=[p.read_bytes() for p in (BASE/fp,BASE/ap,DST/fp,DST/ap)]
        assert key(f,a)==r['key'];assert apply(f,a,fn,an)==(fn,an)
        glyphs+=len({z['gid'] for z in plan['sources'][r['key']]['glyphs']})
        seen.add(fp)
    assert len(seen)==25 and glyphs==156
    print('EDITABLE FNC/BTF HATA 0',len(seen),'physical fonts',glyphs,'native glyphs')
if __name__=='__main__':write_plan();verify_assets()
