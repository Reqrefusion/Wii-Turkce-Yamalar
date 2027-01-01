"""Editable Turkish glyphs only; original PTEX/atlas/metadata never copied."""
import hashlib,json
from PIL import Image
from dirt_codec import ROOT,SOURCE,chunks
F=ROOT/'varliklar/fontlar'
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def load():return json.loads((F/'glyph_plan.json').read_text(encoding='utf8'))
def source_meta(font,tex):
    from font_native import MISSING
    off,r,gl,k=font;by={chr(v[1]):v for v in gl};h=next(iter({v[0] for v in gl if v[4] and v[5]}))
    _,t,col,alpha=tex[h]
    data={'font_descriptor':list(r),'glyph_table_sha':sha(b''.join(__import__('struct').pack('>I10H',*q) for q in gl)),
        'kerning_sha':sha(k),'texture_descriptor':list(t),'color_sha':sha(col),'alpha_sha':sha(alpha),
        'donors':{c:list(by[b]) for c,b in MISSING.items()}}
    return sha(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()),data
def record(font,tex,new):
    from font_native import i4_decode,cmpr_decode,align
    key,meta=source_meta(font,tex)
    h=meta['texture_descriptor'][0];_,r,col,alpha=tex[h];pw,ph=r[4:6]
    ai=i4_decode(alpha,pw,ph);ci=cmpr_decode(col,pw,ph)
    # The strip only stores newly drawn cells, not source atlas or padding.
    width=sum(v.width for q,v,c in new);height=max(v.height for q,v,c in new)
    im=Image.new('LA',(width,height));x=0;native_x=0;entries={}
    for q,v,cc in new:
        ch=chr(q[1]);d=meta['donors'][ch];box=(d[2],d[3],d[2]+d[4],d[3]+d[5])
        im.paste(Image.merge('LA',(cc,v)),(x,0))
        native=list(q);native[2:4]=[native_x,ph]
        entries[ch]={'roi':[x,0,x+v.width,v.height],'native_record':native,'donor_record':d,
            'donor_alpha_sha':sha(ai.crop(box).tobytes()),'donor_color_sha':sha(ci.crop(box).tobytes())}
        x+=v.width;native_x+=align(v.width+2)
    data={'source':meta,'png':key[:20]+'.png','size':list(im.size),'glyphs':entries,'render_sha':sha(im.tobytes())}
    return key,data,im
def editable(font,tex,new):
    key,data,_=record(font,tex,new);p=load()['sources'][key]
    assert p['source']==data['source'] and p['glyphs']==data['glyphs'] and p['size']==data['size']
    im=Image.open(F/p['png']);assert im.mode=='LA' and list(im.size)==p['size']
    out=[]
    for q,v,cc in new:
        e=p['glyphs'][chr(q[1])];color,alpha=im.crop(e['roi']).split()
        assert alpha.getbbox() and color.getbbox() and alpha.size==v.size
        out.append((q,alpha,color))
    return out
def export():
    from font_native import ptex,fonts,glyphs
    out=ROOT/'yama/riivolution/R69P36/files/UI'
    F.mkdir(parents=True,exist_ok=True);groups={};bindings=[]
    for path in sorted(SOURCE.glob('*.dat')):
        if not path.name.endswith(('_EN.dat','_US.dat')) or not (out/path.name).is_file():continue
        src={t:b for t,b,p in chunks(path.read_bytes())}
        if b'FONT' not in src:continue
        act={t:b for t,b,p in chunks((out/path.name).read_bytes())};tex=ptex(src[b'PTEX']);dst=ptex(act[b'PTEX'])
        for font,newfont in zip(fonts(src[b'FONT']),fonts(act[b'FONT'])):
            def capture(font,tex,new):
                key,data,im=record(font,tex,new)
                if key in groups:assert groups[key]==data
                else:groups[key]=data;im.save(F/data['png'])
                bindings.append({'path':path.name,'source_key':key,'font_offset':font[0]})
                return new
            h,(col,alpha,ph),gl=glyphs(font,tex,hook=capture);_,r,c,a=dst[h]
            assert col==c and alpha==a and ph==r[5] and sorted(gl,key=lambda q:q[1])==newfont[2]
    assert len(bindings)==12
    save(F/'glyph_plan.json',{'format':1,'sources':groups,'bindings':bindings})
    print('EDITABLE EXPORT',len(groups),'unique source fonts,',len(bindings),'physical fonts,',len(bindings)*6,'glyphs')
def verify(font,tex,newfont,newtex):
    # The independent outer native verifier certifies source prefix, untouched textures and metrics.
    # Re-encode only new cells using the actual editable PNG and check exact output planes/records.
    from font_native import glyphs
    h,(col,alpha,ph),gl=glyphs(font,tex)
    _,r,c,a=newtex[h];assert (col,alpha,ph)==(c,a,r[5])
    assert sorted(gl,key=lambda q:q[1])==newfont[2]
if __name__=='__main__':export()
