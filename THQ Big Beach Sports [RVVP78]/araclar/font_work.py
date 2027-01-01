"""Actual native 16-bit glyph cells. The word format is preserved, not guessed."""
from pathlib import Path
from PIL import Image
import json,hashlib,struct,sys,numpy as np
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'font_cells'
def sha(b):return hashlib.sha256(b).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def native_frames(blob):
    import yama_uret as y
    p=blob.find(b'font1\0');recstart=blob.rfind((p-0x30).to_bytes(4,'big'),0,p)-4
    frames=[]
    for fi,block in enumerate(y.FONT_BLOCK):
        _,namep,b=struct.unpack_from('>III',blob,recstart+12*fi)
        sb=48+struct.unpack_from('>I',blob,48+b)[0];ptr,ng,*met=struct.unpack_from('>IHHHHH',blob,sb)
        rec=[list(struct.unpack_from('>11H',blob,sb+12+22*i)) for i in range(ng)]
        off=48+block*0x20000;atlas=y.deswizzle(blob[off:off+0x20000]);frames.append((off,sb,rec,atlas,met))
    return frames
def crop(atlas,rec):return atlas[rec[5]:rec[10]+1,rec[4]:rec[4]+rec[6]].copy()
def rawhash(x):return sha(x.astype('>u2').tobytes())
def capture():
    import yama_uret as y
    raw=(y.K/'fontimages/fontimages.asset').read_bytes()
    dst=(y.YAMA/'riivolution/RVVP78/files/locale/en/fontimages/fontimages.asset').read_bytes()
    BASE.mkdir(parents=True,exist_ok=True);rows=[]
    for fi,(a,b) in enumerate(zip(native_frames(raw),native_frames(dst))):
        off,sb,rec,atlas,met=a;_,_,nr,na,_=b
        for (code,base,kind),alias in zip(y.HEDEFLER,y.HIJACK):
            donor=rec[ord(base)-32];r=nr[alias-32];cell=crop(na,r)
            fn=f'f{fi+1}_{code:04x}.png'
            Image.fromarray(cell.astype(np.uint16)).save(BASE/fn)
            rows.append({'font':fi,'native_atlas_offset':off,'metric_offset':sb+12+22*(alias-32),'code':code,'alias':alias,'donor':base,'source_metric':donor,'target_metric':r,'source_pixel_sha256':rawhash(crop(atlas,donor)),'target_pixel_sha256':rawhash(cell),'shape':list(cell.shape),'up':(donor[2]-r[2])&0xffff,'file':fn})
    assert len(rows)==84
    (BASE/'plan.json').write_text(json.dumps({'source_sha256':sha(raw),'target_sha256':sha(dst),'native_format':'16-bit native word, 4x4 GX tiled','glyphs':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def mask(fi,code,source_rec):
    row=next(r for r in info()['glyphs'] if r['font']==fi and r['code']==code)
    assert row['source_metric']==list(source_rec)
    with Image.open(BASE/row['file']) as im:
        a=np.array(im);assert list(a.shape)==row['shape'] and int(a.min())>=0 and int(a.max())<=65535 and int(a.max())>1500
    return row,a.astype(np.uint16)
def validate(raw,patched):
    import yama_uret as y
    p=info();assert sha(raw)==p['source_sha256']
    a=native_frames(raw);b=native_frames(patched)
    for row in p['glyphs']:
        fi=row['font'];src=a[fi];dst=b[fi];g=dst[2][row['alias']-32]
        assert g==row['target_metric'] and rawhash(crop(src[3],row['source_metric']))==row['source_pixel_sha256']
        _,m=mask(fi,row['code'],row['source_metric']);assert np.array_equal(crop(dst[3],g),m)
def verify():
    import yama_uret as y
    raw=(y.K/'fontimages/fontimages.asset').read_bytes()
    target=(y.YAMA/'riivolution/RVVP78/files/locale/en/fontimages/fontimages.asset').read_bytes()
    _,tr,extra=y.stringtable_yaz()
    out=y.fontimages_yaz(tr,extra);assert out==target;validate(raw,out)
    print('RVVP78 84 native 16-bit cells, font byte-exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
