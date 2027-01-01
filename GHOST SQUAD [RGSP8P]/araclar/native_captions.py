"""Editable translated GVR IA4 caption line alpha crops only; no original texture/atlas."""
import hashlib,json,os,struct,functools,csv
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_captions'
def sha(b):return hashlib.sha256(b).hexdigest()
def saved():return os.environ.get('RGSP8P_CAPTION_MODE','saved')!='generated'
@functools.lru_cache(None)
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def entry(index,r,q=None):
    m=manifest()['records'][str(index)]
    assert m['source_sha256']==r['source_sha256'] and m['translation_sha256']==sha(r['TR'].encode('utf8'))
    assert m['source_bbox']==r['bbox'] and m['native_size']==[int(r['width']),int(r['height'])]
    if q is not None:assert sha(q)==m['source_sha256']
    return m
def image(index,j,r,detail,q=None):
    m=entry(index,r,q);e=m['lines'][j];assert e['detail']==detail
    with Image.open(BASE/e['file']) as im:
        x,y,X,Y=detail['box'];assert im.mode=='L' and im.size==(X-x,Y-y)
        assert im.getbbox() and all(v%17==0 for v in im.tobytes())
        return im.copy()
def alpha_crop(q,w,h,box):
    # Independent coordinate mapping; original IA4 low nibble untouched by this asset.
    x,y,X,Y=box
    return bytes((q[32+((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8]>>4)*17 for yy in range(y,Y) for xx in range(x,X))
def export():
    import yama_uret as Y
    old=(Y.SOURCE/'files'/Y.CAPTION).read_bytes();new=(G/'yama/riivolution'/Y.ID/'files'/Y.CAPTION).read_bytes()
    prior=json.loads((G/'raporlar/caption_manifest.json').read_text(encoding='utf8'))
    assert sha(old)==prior['source_sha256'] and sha(new)==prior['patched_sha256']
    doc={'native_format':'GX IA4 8x4; target PNG L alpha quantized 0..255 in steps 17; no indexed palette. Original intensity bits and logical region preserved.','source_bank_sha256':sha(old),'existing_bank_sha256':sha(new),'records':{}}
    for r,m,(i,off,tag,size,w,h,q) in zip(Y.load_rows(),prior['captions'],Y.read_bank(old)):
        assert i==m['index'] and sha(q)==m['source_sha256']==r['source_sha256']
        p=new[off:off+size];assert sha(p)==m['patched_sha256'] and p[:32]==q[:32]
        rec={'source_sha256':sha(q),'translation_sha256':m['translation_sha256'],'source_bbox':r['bbox'],'native_size':[w,h],'offset':off,'tag':tag,'preserved_right':Y.PRESERVE_RIGHT.get(i,[None])[0],'lines':[]}
        for j,detail in enumerate(m['lines']):
            x,y,X,Z=detail['box'];assert X<=(rec['preserved_right'] or w)
            im=Image.frombytes('L',(X-x,Z-y),alpha_crop(p,w,h,detail['box']))
            name=f'caption_{i:03}_line_{j}.png';im.save(BASE/name)
            rec['lines'].append({'detail':detail,'file':name,'initial_png_sha256':sha((BASE/name).read_bytes())})
        doc['records'][str(i)]=rec
    assert len(doc['records'])==499 and not (BASE/'manifest.json').exists()
    (BASE/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('EXPORTED',len(doc['records']),sum(len(e['lines']) for e in doc['records'].values()))
def check():
    import yama_uret as Y
    old=(Y.SOURCE/'files'/Y.CAPTION).read_bytes();new=(G/'yama/riivolution'/Y.ID/'files'/Y.CAPTION).read_bytes()
    assert sha(old)==manifest()['source_bank_sha256']
    n=0
    for r,(i,off,tag,size,w,h,q) in zip(Y.load_rows(),Y.read_bank(old)):
        m=entry(i,r,q);assert (m['offset'],m['tag'])==(off,tag)
        p=new[off:off+size];assert p[:32]==q[:32]
        for j,e in enumerate(m['lines']):
            detail=e['detail'];im=image(i,j,r,detail,q);assert im.tobytes()==alpha_crop(p,w,h,detail['box']);n+=1
    print('CAPTION EDITABLE HATA 0:',n,'native ROI PNG masks')
if __name__=='__main__':check()
