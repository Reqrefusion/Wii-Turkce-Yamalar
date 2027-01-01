"""Approved translated native UI label masks; no backing source assets."""
import json,hashlib,functools,os
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_editable'
MODE=os.environ.get('SNCP8P_MASK_MODE','saved');DOC={}
def sha(b):return hashlib.sha256(b).hexdigest()
@functools.lru_cache(None)
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def get(r,w,h,fmt,off,make):
    assert fmt in (2,5)
    meta={'row':r,'texture':[w,h,fmt,off],'tile':[4,4] if fmt==5 else [8,4],'native_encoding':'RGB5A3 direct RGBA' if fmt==5 else 'IA4 direct intensity/alpha','source_sha256':r['source_sha'],'palette':'none (direct pixel encoding)'}
    k=Path(r['archive']).stem+'_'+Path(r['member']).stem+'_'+str(r['index'])+'_'+str(r['x'])+'_'+str(r['y'])
    mode='RGBA' if fmt==5 else 'LA';size=(r['w'],r['h'])
    if MODE=='generated':return make()
    if MODE=='export':
        im=make();assert im.mode==mode and im.size==size
        filename=k+'.png';im.save(BASE/filename)
        e={'meta':meta,'file':filename,'sha256':sha((BASE/filename).read_bytes())};assert k not in DOC or DOC[k]==e;DOC[k]=e;return im
    e=manifest()[k];assert e['meta']==meta
    im=Image.open(BASE/e['file']);assert im.mode==mode and im.size==size;return im
def finish():
    assert MODE=='export' and not (BASE/'manifest.json').exists()
    (BASE/'manifest.json').write_text(json.dumps(DOC,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('EXPORTED',len(DOC))
