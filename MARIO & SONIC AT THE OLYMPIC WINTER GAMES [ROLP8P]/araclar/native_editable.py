"""Editable translated TLS ROI images only; no original atlases."""
from pathlib import Path
import os,hashlib,json,struct,functools
from PIL import Image
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_editable'
MODE=os.environ.get('ROLP8P_MASK_MODE','saved');DOC={}
def sha(b):return hashlib.sha256(b).hexdigest()
@functools.lru_cache(None)
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def get(raw,r,roi,make):
    i=int(r['texture']);roi=list(roi);assert r.get('source_sha256',r.get('source_sha'))==sha(raw)
    magic,n,table=struct.unpack_from('>III',raw);assert magic==0x0020af30
    th,ph=struct.unpack_from('>II',raw,table+i*8);h,w,f,o=struct.unpack_from('>HHII',raw,th)
    x0,y0,x1,y1=roi;assert 0<=x0<x1<=w and 0<=y0<y1<=h
    meta={'row':r,'native_texture':[w,h,f,o],'roi':roi,'tile':[8,4] if f in (2,9) else [4,4]}
    if ph:
        n,_,_,pf,po=struct.unpack_from('>HBBII',raw,ph);meta['palette']={'entries':n,'format':pf,'offset':po,'sha256':sha(raw[po:po+n*2]),'quantization':'existing native RGB5A3 nearest premultiplied RGBA'}
    k=Path(r['path']).stem+'_'+str(i)+'_'+str(y0)+'_'+str(x0)
    if MODE=='generated':return make()
    if MODE=='export':
        im=make();assert im.mode=='RGBA' and im.size==(x1-x0,y1-y0)
        name=k+'.png';im.save(BASE/name)
        entry={'meta':meta,'file':name,'sha256':sha((BASE/name).read_bytes())}
        assert k not in DOC or DOC[k]==entry;DOC[k]=entry;return im
    e=manifest()[k];assert e['meta']==meta
    im=Image.open(BASE/e['file']);assert im.mode=='RGBA' and im.size==(x1-x0,y1-y0);return im
def finish():
    assert MODE=='export' and not (BASE/'manifest.json').exists() and len(DOC)==104
    (BASE/'manifest.json').write_text(json.dumps(DOC,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
