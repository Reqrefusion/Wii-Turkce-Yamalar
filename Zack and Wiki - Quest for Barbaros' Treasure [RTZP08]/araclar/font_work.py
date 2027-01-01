"""Four actual UNBlew I4 glyph masks; native source/metric/pixel proof."""
from pathlib import Path
from PIL import Image
import hashlib,json,sys,os,csv
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
BASE=ROOT/'varliklar'/'font'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def capture():
    import yama_uret as y
    raw=(y.K/y.FONT).read_bytes();dst=(y.YAMA/'riivolution'/y.ID6/'files'/y.FONT).read_bytes()
    a,b=gfx.Font(raw),gfx.Font(dst);assert a.fmt==b.fmt==0
    plan={}
    BASE.mkdir(parents=True,exist_ok=True)
    for ch,base in zip('ğĞıİ','gGiI'):
        c,g=ord(ch),b.cmap[ord(ch)];donor=a.cmap[ord(base)]
        assert c not in a.cmap and a.metrik(donor)==b.metrik(g)
        mat=b.matris(g);im=Image.new('L',(b.cw,b.ch));im.putdata([v*17 for r in mat for v in r])
        name=f'{c:04x}.png';im.save(BASE/name)
        plan[ch]={'png':name,'gid':g,'cell':list(b.hucre(g)),'donor_gid':donor,'donor_cell':list(a.hucre(donor)),'metrics':list(b.metrik(g)),'donor_sha256':sha(bytes(v for row in a.matris(donor) for v in row)),'size':[b.cw,b.ch]}
    (BASE/'plan.json').write_text(json.dumps({'source_sha256':sha(raw),'target_sha256':sha(dst),'native_format':'RFNT GX I4','glyphs':plan},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def mask(ch):
    row=manifest()['glyphs'][ch]
    with Image.open(BASE/row['png']) as im:
        assert im.mode=='L' and list(im.size)==row['size'] and im.getbbox()
        v=list(im.getdata());assert all(x%17==0 for x in v)
    w,h=row['size']; return bytes(x//17 for x in v)
def apply(raw,new):
    data=manifest();assert sha(raw)==data['source_sha256']
    a,b=gfx.Font(raw),gfx.Font(new);assert a.fmt==b.fmt==0
    for ch,row in data['glyphs'].items():
        g=b.cmap[ord(ch)];donor=row['donor_gid']
        assert g==row['gid'] and list(b.hucre(g))==row['cell'] and list(a.hucre(donor))==row['donor_cell']
        assert list(b.metrik(g))==list(a.metrik(donor))==row['metrics']
        assert sha(bytes(v for rr in a.matris(donor) for v in rr))==row['donor_sha256']
        v=mask(ch);w,h=row['size'];b.matris_yaz(g,[list(v[i:i+w]) for i in range(0,w*h,w)])
    b.f[b.ptr:b.ptr+len(b.tex)]=b.tex
    return bytes(b.f)
def verify():
    import yama_uret as y
    raw=(y.K/y.FONT).read_bytes();dst=(y.YAMA/'riivolution'/y.ID6/'files'/y.FONT).read_bytes()
    with y.CEVIRI.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    g=y.tres.oku((y.K/y.TRES).read_bytes());trs=y.metinleri_hazirla(g,rows)
    kul=set(''.join(trs))|set(map(chr,range(32,127)))|set(map(chr,gfx.Font(raw).cmap))
    baseline,r=gfx.font_isle(raw,kul)
    import zalias
    assert zalias.pack(raw,apply(raw,baseline))==dst and y.tres.kur(g,zalias.encode(trs))==(y.YAMA/'riivolution'/y.ID6/'files'/y.TRES).read_bytes()
    import font_dogrula
    font_dogrula.check_fonts()
    print('RTZP08 font, text byte-exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
