"""Editable native intensity/alpha cells from the three layout BRFNT archives."""
from pathlib import Path
from PIL import Image
import json,hashlib,sys,csv
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
BASE=ROOT/'varliklar'/'layout_fonts'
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
def entries(path):
    import yama_uret as y
    raw=path.read_bytes();d=y.yaz0_ac(raw)
    return [(nm,d[o:o+n]) for typ,nm,o,n in y.u8_oku(d) if typ==0 and nm.lower().endswith('.brfnt')]
def source_paths():
    import yama_uret as y
    base=y.KAYNAK/'DATA/files/EN/content2/layout';dest=y.YAMA/'riivolution/SOME01/files/EN/content2/layout'
    return [(n,base/n,dest/n) for n in ['layout_common.szs','layout_grading2P.szs','layout_receive.szs']]
def capture():
    BASE.mkdir(parents=True,exist_ok=True);plan={}
    for name,src,dst in source_paths():
        a=entries(src);b=entries(dst);assert [k for k,_ in a]==[k for k,_ in b]
        for (key,raw),(_,target) in zip(a,b):
            f,q=gfx.Font(raw),gfx.Font(target);assert f.fmt==q.fmt
            rows=[]
            for c in sorted(set(q.cmap)-set(f.cmap)):
                ch=chr(c);base=gfx.TAM_KAYNAK[ch];g=q.cmap[c];donor=f.gid(base)
                vals=native(q,g);mode='LA' if q.fmt in (2,3) else 'L'
                m=Image.new(mode,(q.cw,q.ch));m.putdata(vals)
                fn=f'f{len(plan)}_{c:04x}.png';m.save(BASE/fn)
                rows.append({'text':ch,'png':fn,'gid':g,'donor_gid':donor,'cell':list(q.hucre(g)),'donor_cell':list(f.hucre(donor)),'metrics':list(q.metrik(g)),'donor_sha256':image_hash(native(f,donor)),'target_pixel_sha256':image_hash(vals)})
            assert rows
            plan[name+'|'+key]={'source_archive_sha256':sha(src.read_bytes()),'target_archive_sha256':sha(dst.read_bytes()),'source_sha256':sha(raw),'target_sha256':sha(target),'format':f.fmt,'size':[q.cw,q.ch],'glyphs':rows}
    (BASE/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('captured',len(plan),'fonts',sum(len(p['glyphs']) for p in plan.values()),'actual glyphs')
def load(row,p):
    with Image.open(BASE/row['png']) as im:
        assert im.mode==('LA' if p['format'] in (2,3) else 'L') and list(im.size)==p['size']
        return list(im.getdata())
def validate_inputs(name,key,raw,new):
    p=info()[name+'|'+key];assert sha(raw)==p['source_sha256']
    f,q=gfx.Font(raw),gfx.Font(new);assert f.fmt==q.fmt==p['format']
    for row in p['glyphs']:
        ch=row['text'];g=q.gid(ch);d=row['donor_gid']
        assert g==row['gid'] and list(q.hucre(g))==row['cell'] and list(f.hucre(d))==row['donor_cell']
        assert list(q.metrik(g))==list(f.metrik(d))==row['metrics']
        assert image_hash(native(f,d))==row['donor_sha256']
        assert native(q,g)==load(row,p)
def apply(name,key,raw,new):
    p=info()[name+'|'+key];assert sha(raw)==p['source_sha256'];q=gfx.Font(new)
    for row in p['glyphs']:
        assert q.gid(row['text'])==row['gid'];paint(q,row['gid'],load(row,p))
    q.f[q.ptr:q.ptr+len(q.tex)]=q.tex;out=bytes(q.f);validate_inputs(name,key,raw,out);return out
def verify():
    import yama_uret as y
    with (ROOT/'ceviri/msbt/SOME01.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    kul=set(map(chr,range(32,127)))|set(gfx.TAM_HEDEFLER)
    for r in rows:
        for k,v in r.items():
            if k!='anahtar' and v:kul.update(v)
    base=y.KAYNAK/'DATA/files/EN/content2';out=y.YAMA/'riivolution/SOME01'
    for path,d in y.font_uret(base,kul).items():assert d==(out/path).read_bytes(),path
    print('SOME01 3 native font archives byte exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
