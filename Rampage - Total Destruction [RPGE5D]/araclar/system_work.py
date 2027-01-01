"""Actual native HOME I4 glyphs/labels and strap CMPR text-only inputs."""
from pathlib import Path
from PIL import Image
import hashlib,json,struct,csv,sys
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'system_native'
def sha(x):return hashlib.sha256(x).hexdigest()
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def png(name,size,mode='L'):
    with Image.open(BASE/name) as m:
        assert m.mode==mode and m.size==tuple(size)
        if mode=='L':assert m.getbbox() and all(v%17==0 for v in m.getdata())
        return m.copy()
def home_label(raw,text):
    r=plan()['labels'][sha(raw)+'|'+text];return png(r['png'],r['size'])
def label_bytes(raw,text):
    import home_menu as h
    im,off=h.tpl_mask(raw);m=home_label(raw,text);assert im.size==m.size
    w,hh=m.size;out=bytearray(raw[:off])
    for y in range(0,hh,8):
        for x in range(0,w,8):
            for yy in range(y,y+8):
                for xx in range(x,x+8,2):out.append(m.getpixel((xx,yy))//17*16+m.getpixel((xx+1,yy))//17)
    assert len(out)==len(raw);return bytes(out)
def glyph(raw,code,gid):
    r=plan()['glyphs'][str(code)];assert sha(raw)==r['source_sha256'] and gid==r['gid']
    return png(r['png'],r['size']),r['metrics']
def strap_mask(r):
    q=plan()['strap'][str(r['box'])];assert q['TR']==r['TR']
    return png(q['png'],q['size'],'RGB')
def capture():
    import pipeworks as p,home_menu as h,home_dogrula as d,strap_native as s
    BASE.mkdir(parents=True,exist_ok=True)
    home=h.build_home(ROOT,p.SOURCE);out=ROOT/'yama/riivolution/RPGE5D'
    assert all((out/k.lstrip('/')).read_bytes()==v for k,v in home.items())
    path='homebutton/homeBtn_ENG.arc';a=(p.SOURCE/'files'/path).read_bytes();b=home['/files/'+path]
    aa,bb=h.u8_entries(a),h.u8_entries(b);assert aa.keys()==bb.keys()
    spec={r['member']:r for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig'))}
    labels={};glyphs={}
    for k,(_,o,n) in aa.items():
        _,j,z=bb[k];raw,target=a[o:o+n],b[j:j+z]
        if k in spec and spec[k]['EN']!=spec[k]['TR']:
            r=spec[k];key=sha(raw)+'|'+r['TR'];m,_=h.tpl_mask(target)
            if key in labels:assert labels[key]['target_sha256']==sha(target);continue
            fn=f'home_{len(labels):02d}.png';m.save(BASE/fn);labels[key]={'png':fn,'size':list(m.size),'source_sha256':sha(raw),'target_sha256':sha(target),'path':k}
        elif k.endswith('.brfnt'):
            om,omt,oi,og=d.parse_rfnt(raw);nm,nmt,ni,ng=d.parse_rfnt(target)
            cw,ch,*_=oi
            for code in sorted(set(nm)-set(om)):
                gid=nm[code];m=Image.new('L',(cw,ch));m.putdata([v*17 for v in ng(gid)])
                fn=f'font_{code:04x}.png';m.save(BASE/fn)
                glyphs[str(code)]={'png':fn,'size':[cw,ch],'gid':gid,'metrics':list(nmt[gid]),'source_sha256':sha(raw),'target_sha256':sha(target),'origin':'historical Arial raster fallback; no invented native donor'}
    assert len(labels)==14 and len(glyphs)==13
    old=(p.SOURCE/'files/Shell/Shell.bdg').read_bytes();base,tex,rs=p.bdg(old);o,z,to,ts=rs[4]
    raw=old[tex+to:tex+to+ts];desc=old[base+o:base+o+z]
    assert sha(raw)==s.SHA and sha(desc)==s.DESC
    strap={}
    for i,r in enumerate(s.rows()):
        m=s.render(r);fn=f'strap_{i}.png';m.save(BASE/fn)
        strap[str(r['box'])]={'png':fn,'size':list(m.size),'source_texture_sha256':sha(raw),'descriptor_sha256':sha(desc),'TR':r['TR']}
    (BASE/'plan.json').write_text(json.dumps({'labels':labels,'glyphs':glyphs,'strap':strap},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:
        import yama_uret
        yama_uret.produce(check=True)
