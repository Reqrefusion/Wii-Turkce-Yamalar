"""Editable native intensity/alpha cells from the three layout BRFNT archives."""
from pathlib import Path
from PIL import Image
import json,hashlib,sys,csv
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
BASE=ROOT/'varliklar'/'launcher_font'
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

def paths():
    import yama_uret as g
    src=g.KAYNAK/'DATA/files/pikmin12/EngEU/font/pikmin12.brfnt'
    dst=g.YAMA/'riivolution/R9IP01/files/pikmin12'
    return src,[dst/d/'font/pikmin12.brfnt' for d in g.DILLER]
def capture():
    src,targets=paths();raw=src.read_bytes();outputs=[p.read_bytes() for p in targets]
    assert len(set(outputs))==1
    dst=outputs[0];f,q=gfx.Font(raw),gfx.Font(dst);BASE.mkdir(parents=True,exist_ok=True)
    plan=[]
    for c in sorted(set(q.cmap)-set(f.cmap)):
        ch=chr(c);g=q.cmap[c];d=f.gid(gfx.KAYNAK[ch])
        v=native(q,g);mode='LA' if q.fmt in (2,3) else 'L';im=Image.new(mode,(q.cw,q.ch));im.putdata(v)
        fn=f'{c:04x}.png';im.save(BASE/fn)
        plan.append({'text':ch,'png':fn,'gid':g,'donor_gid':d,'cell':list(q.hucre(g)),'donor_cell':list(f.hucre(d)),'metric':list(q.metrik(g)),'donor_sha256':image_hash(native(f,d)),'target_pixel_sha256':image_hash(v)})
    assert len(plan)==6
    (BASE/'plan.json').write_text(json.dumps({'source_sha256':sha(raw),'target_sha256':sha(dst),'format':q.fmt,'size':[q.cw,q.ch],'glyphs':plan},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(row,p):
    with Image.open(BASE/row['png']) as im:
        assert im.mode==('LA' if p['format'] in (2,3) else 'L') and list(im.size)==p['size']
        return list(im.getdata())
def validate(raw,new):
    p=info();assert sha(raw)==p['source_sha256'];f,q=gfx.Font(raw),gfx.Font(new)
    for row in p['glyphs']:
        g=q.gid(row['text']);d=row['donor_gid']
        assert g==row['gid'] and list(q.hucre(g))==row['cell'] and list(f.hucre(d))==row['donor_cell']
        assert list(q.metrik(g))==list(f.metrik(d))==row['metric'] and image_hash(native(f,d))==row['donor_sha256']
        assert native(q,g)==load(row,p)
def apply(raw,new):
    p=info();assert sha(raw)==p['source_sha256'];q=gfx.Font(new)
    for row in p['glyphs']:
        assert q.gid(row['text'])==row['gid'];paint(q,row['gid'],load(row,p))
    q.f[q.ptr:q.ptr+len(q.tex)]=q.tex;q.arc[q.off:q.off+q.font_boyutu]=q.f
    out=bytes(q.arc);validate(raw,out);return out
def verify():
    import yama_uret as y,font_dogrula as d
    src,targets=paths();raw=src.read_bytes()
    with (y.CEVIRI/'R9IP01.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    out=y.build_font(raw,y.used_chars(rows))
    assert all(out==p.read_bytes() for p in targets)
    d.verify(raw,out)
    print('R9IP01 5 launcher font files byte exact HATA0, main-game P2DFont excluded')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
