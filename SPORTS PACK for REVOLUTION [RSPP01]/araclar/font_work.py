"""Editable native intensity/alpha cells from the three layout BRFNT archives."""
from pathlib import Path
from PIL import Image
import json,hashlib,sys,csv
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
BASE=ROOT/'varliklar'/'font_cells'
def sha(x):return hashlib.sha256(x).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def native(f,gid):
    sheet,x0,y0=f.hucre(gid);pixels=[]
    for y in range(f.ch):
        for x in range(f.cw):
            a,n=f._adres(x0+x,y0+y,sheet);v=f.tex[a]
            if f.fmt==0:pixels.append((v&15 if n else v>>4)*17)
            elif f.fmt==1:pixels.append(v)
            elif f.fmt==2:pixels.append(((v>>4)*17,(v&15)*17))
            else:assert f.fmt==3;pixels.append((v,f.tex[a+1]))
    return pixels
def image_hash(values):return sha(bytes(c for p in values for c in (p if isinstance(p,tuple) else (p,))))
def paint(f,gid,vals):
    sheet,x0,y0=f.hucre(gid)
    for y in range(f.ch):
        for x in range(f.cw):
            a,n=f._adres(x0+x,y0+y,sheet);v=vals[y*f.cw+x]
            if f.fmt==0:
                assert v%17==0
                old=f.tex[a];q=v//17;f.tex[a]=(old&240)|q if n else (old&15)|(q<<4)
            elif f.fmt==1:f.tex[a]=v
            elif f.fmt==2:
                assert v[0]%17==v[1]%17==0;f.tex[a]=((v[0]//17)<<4)|(v[1]//17)
            else:assert f.fmt==3;f.tex[a:a+2]=bytes(v)

def members():
    import yama_uret as y
    source=y.font_yama.members(y.yaz0_ac((y.KAYNAK/'files/EN'/y.ARSIV_REL).read_bytes()))
    target=[y.font_yama.members(y.yaz0_ac((y.YAMA/'riivolution/RSPP01/files'/l/y.ARSIV_REL).read_bytes())) for l in y.DILLER]
    for name in y.FONT_SHA:
        assert len({t[name] for t in target})==1
        yield name,source[name],target[0][name]
def capture():
    BASE.mkdir(parents=True,exist_ok=True);plan={}
    for i,(name,raw,target) in enumerate(members()):
        f,q=gfx.Font(raw),gfx.Font(target);rows=[];added=set(q.cmap)-set(f.cmap);assert added
        for c in sorted(added):
            ch=chr(c);base=gfx.TAM_KAYNAK[ch];g=q.cmap[c];d=f.gid(base);v=native(q,g);mode='LA' if q.fmt in (2,3) else 'L';im=Image.new(mode,(q.cw,q.ch));im.putdata(v)
            fn=f'f{i}_{c:04x}.png';im.save(BASE/fn)
            rows.append({'text':ch,'png':fn,'gid':g,'donor_gid':d,'cell':list(q.hucre(g)),'donor_cell':list(f.hucre(d)),'metrics':list(q.metrik(g)),'donor_sha256':image_hash(native(f,d)),'target_pixel_sha256':image_hash(v)})
        plan[name]={'source_sha256':sha(raw),'target_sha256':sha(target),'size':[q.cw,q.ch],'format':q.fmt,'removed_codes':{str(c):f.cmap[c] for c in set(f.cmap)-set(q.cmap)},'glyphs':rows}
    (BASE/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(len(plan),'fonts',sum(len(p['glyphs']) for p in plan.values()),'native editable cells')
def load(row,p):
    with Image.open(BASE/row['png']) as im:
        assert im.mode==('LA' if p['format'] in (2,3) else 'L') and list(im.size)==p['size']
        return list(im.getdata())
def validate(name,raw,new):
    p=info()[name];assert sha(raw)==p['source_sha256'];f,q=gfx.Font(raw),gfx.Font(new)
    assert {str(c):f.cmap[c] for c in set(f.cmap)-set(q.cmap)}==p['removed_codes']
    for r in p['glyphs']:
        g=q.gid(r['text']);d=r['donor_gid'];assert g==r['gid'] and list(q.hucre(g))==r['cell'] and list(f.hucre(d))==r['donor_cell']
        assert list(q.metrik(g))==list(f.metrik(d))==r['metrics'] and image_hash(native(f,d))==r['donor_sha256'] and native(q,g)==load(r,p)
def apply(name,raw,new):
    p=info()[name];assert sha(raw)==p['source_sha256'];q=gfx.Font(new)
    for r in p['glyphs']:assert q.gid(r['text'])==r['gid'];paint(q,r['gid'],load(r,p))
    q.f[q.ptr:q.ptr+len(q.tex)]=q.tex;q.arc[q.off:q.off+q.font_boyutu]=q.f
    out=bytes(q.arc);validate(name,raw,out);return out
def verify():
    import yama_uret as y
    rows=[]
    for n in ['RSPP01.csv','locale_overrides.csv']:
        with (y.CEVIRI/n).open(encoding='utf-8-sig',newline='') as f:rows+=list(csv.DictReader(f))
    used=set(''.join(r['TR'] for r in rows))-set('\n\r\t')
    for name,raw,target in members():
        b,_=gfx.font_isle(raw,used);assert apply(name,raw,b)==target,name
    print('RSPP01 5 fonts x5 locale copies byte exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
