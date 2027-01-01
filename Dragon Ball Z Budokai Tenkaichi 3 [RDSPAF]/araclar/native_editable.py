"""Editable translated raster masks and native glyphs only; no AFS/audio/video."""
from pathlib import Path
from PIL import Image
import csv,hashlib,json,os,functools
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_editable'
MODE=os.environ.get('RDSPAF_MASK_MODE','saved')
DOC={}
def sha(b):return hashlib.sha256(b).hexdigest()
def key(kind,meta):return kind+'_'+sha(json.dumps(meta,sort_keys=True,ensure_ascii=False).encode('utf8'))[:20]
@functools.lru_cache(None)
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def get(kind,meta,make):
    if MODE=='generated':return make()
    k=key(kind,meta)
    if MODE=='export':
        imgs=make()
        if isinstance(imgs,Image.Image):imgs=(imgs,)
        names=[]
        for i,im in enumerate(imgs):
            name=k+'_'+str(i)+'.png';im.save(BASE/name)
            names.append({'file':name,'size':list(im.size),'mode':im.mode,'sha256':sha((BASE/name).read_bytes())})
        record={'kind':kind,'meta':meta,'images':names};assert k not in DOC or DOC[k]==record;DOC[k]=record
    else:
        e=manifest()[k];assert e['kind']==kind and e['meta']==meta
        imgs=[]
        for r in e['images']:
            im=Image.open(BASE/r['file']);assert im.mode==r['mode'] and list(im.size)==r['size'];imgs.append(im.copy());im.close()
        imgs=tuple(imgs)
    return imgs[0] if len(imgs)==1 else imgs
def shadow(meta):
    k=key('menu_shadow',meta);e={'kind':'menu_shadow','meta':meta,'recipe':'primary secondary alpha * 2; MaxFilter(5); GaussianBlur(2.0); native secondary palette quantization'}
    if MODE=='export':DOC[k]=e
    elif MODE=='saved':assert manifest()[k]==e
def boot_meta(r):
    for row in csv.DictReader((G/'ceviri/grafik_boot.csv').open(encoding='utf-8-sig',newline='')):
        keys=('screen','x0','y0','x1','y1','EN','TR','style','pt','step')
        q=tuple(int(row[k]) if k not in ('EN','TR','style') else row[k] for k in keys)
        if q==tuple(r):return row
    raise ValueError('No source boot row')
def finish():
    assert MODE=='export' and not (BASE/'manifest.json').exists()
    (BASE/'manifest.json').write_text(json.dumps(DOC,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    from collections import Counter
    print('EXPORTED',dict(Counter(e['kind'] for e in DOC.values())),sum(len(e.get('images',[])) for e in DOC.values()))
