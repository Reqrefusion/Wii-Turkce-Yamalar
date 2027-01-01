"""Editable native intensity/alpha cells from the three layout BRFNT archives."""
from pathlib import Path
from PIL import Image
import json,hashlib,sys,csv,struct
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
BASE=ROOT/'varliklar'/'native_font_home'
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

def get_members():
    import dogrula as d
    import xml.etree.ElementTree as ET
    root=ROOT/'yama/riivolution';xml=ET.parse(root/'SIIP8P.xml')
    parts=[(int(p.get('offset'),0),(root/p.get('external')).read_bytes()) for p in xml.findall('./patch/file')]
    with d.SOURCE.open('rb') as f:
        h,rs=d.cpk(f);overlay=d.Patched(f,parts);nh,nrs=d.cpk(overlay)
        for a,b in zip(rs,nrs):
            k=a['DirName']+'/'+a['FileName']
            if k in ('Font/font.brfnt','hbm/homeBtn_ENG.arc'):yield k,d.read(f,a),d.read(overlay,b)
def extract_u8(raw):
    import london_codec as l
    return {x:raw[o:o+n] for x,o,n,_ in l.u8(raw)}
def export_font(raw,new,source_name):
    import home
    f,q=gfx.Font(raw),gfx.Font(new)
    if source_name=='home':
        f.cmap=home.cmap_correct(raw)[0];q.cmap=home.cmap_correct(new)[0]
    rows=[]
    for c in sorted(set(q.cmap)-set(f.cmap)):
        ch=chr(c);base=gfx.TAM_KAYNAK[ch];d=f.gid(base);g=q.gid(ch);v=native(q,g)
        im=Image.new('LA' if q.fmt in (2,3) else 'L',(q.cw,q.ch));im.putdata(v)
        fn=f'{source_name}_{c:04x}.png';im.save(BASE/fn)
        rows.append({'text':ch,'png':fn,'gid':g,'donor_gid':d,'cell':list(q.hucre(g)),'donor_cell':list(f.hucre(d)),'metrics':list(q.metrik(g)),'donor_sha256':image_hash(native(f,d)),'target_pixel_sha256':image_hash(v)})
    return {'source_sha256':sha(raw),'target_sha256':sha(new),'size':[q.cw,q.ch],'format':q.fmt,'glyphs':rows}
def capture():
    import home
    BASE.mkdir(parents=True,exist_ok=True)
    label_rows={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    fonts={};labels={}
    for k,a,b in get_members():
        if k.startswith('Font/'):fonts['game']=export_font(a,b,'game');continue
        aa,bb=extract_u8(a),extract_u8(b);assert aa.keys()==bb.keys()
        for n,v in aa.items():
            w=bb[n];name=Path(n).name
            if name in label_rows:
                im=home.decode(w);fn=f'home_label_{len(labels):02d}.png';im.save(BASE/fn)
                labels[sha(v)+'|'+label_rows[name]]={'png':fn,'size':list(im.size),'source_sha256':sha(v),'target_sha256':sha(w),'native_path':n}
            elif v[:4]==b'RFNT':fonts['home']=export_font(v,w,'home')
            else:assert v==w
    assert len(labels)==14 and set(fonts)=={'game','home'}
    (BASE/'plan.json').write_text(json.dumps({'fonts':fonts,'home_labels':labels},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('SIIP8P actual',sum(len(g['glyphs']) for g in fonts.values()),'glyphs',len(labels),'labels')
def load(row,p):
    with Image.open(BASE/row['png']) as im:
        assert im.mode==('LA' if p['format'] in (2,3) else 'L') and list(im.size)==p['size']
        return list(im.getdata())
def validate(raw,new,name):
    import home
    p=info()['fonts'][name];assert sha(raw)==p['source_sha256'];f,q=gfx.Font(raw),gfx.Font(new)
    if name=='home':f.cmap=home.cmap_correct(raw)[0];q.cmap=home.cmap_correct(new)[0]
    for row in p['glyphs']:
        g=q.gid(row['text']);d=row['donor_gid'];assert g==row['gid'] and list(q.hucre(g))==row['cell'] and list(f.hucre(d))==row['donor_cell']
        assert list(q.metrik(g))==list(f.metrik(d))==row['metrics'] and image_hash(native(f,d))==row['donor_sha256'] and native(q,g)==load(row,p)
def apply(raw,new,name):
    import home
    p=info()['fonts'][name];assert sha(raw)==p['source_sha256'];q=gfx.Font(new)
    if name=='home':q.cmap=home.cmap_correct(new)[0]
    for row in p['glyphs']:assert q.gid(row['text'])==row['gid'];paint(q,row['gid'],load(row,p))
    q.f[q.ptr:q.ptr+len(q.tex)]=q.tex;q.arc[q.off:q.off+q.font_boyutu]=q.f
    out=bytes(q.arc);validate(raw,out,name);return out
def label_mask(raw,tr):
    row=info()['home_labels'][sha(raw)+'|'+tr]
    with Image.open(BASE/row['png']) as im:
        assert im.mode=='L' and list(im.size)==row['size'] and all(v%17==0 for v in im.getdata())
        return im.copy()
def label_patch(raw,tr):
    im=label_mask(raw,tr);w,h=im.size;off=struct.unpack_from('>I',raw,28)[0];out=bytearray(raw[:off])
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy in range(y,y+8):
                for xx in range(x,x+8,2):out.append(im.getpixel((xx,yy))//17*16+im.getpixel((xx+1,yy))//17)
    assert len(out)==len(raw);return bytes(out)
def verify():
    import home
    for k,a,b in get_members():
        if k.startswith('Font/'):
            f=gfx.Font(a);n,_=gfx.font_isle(a,{chr(c) for c in f.cmap});assert apply(a,n,'game')==b
        else:assert home.archive(a)==b
    print('SIIP8P native main font + HOME arc byte exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
