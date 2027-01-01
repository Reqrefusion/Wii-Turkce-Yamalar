"""Editable story subtitle IA4 ROI masks, exact native source coordinates and provenance."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,os,csv
from PIL import Image
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/subtitle_editable'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def plan():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def use_saved():return os.environ.get('R2VP01_RENDER_GENERATED')!='1'
def key(row):return row['member']+':'+row['box']
def metadata(kind,row,box,w,h,source_roi):
 assert row['EN']!=row['TR'] and not row['member'].startswith('SONG')
 p=plan();e=p['frames'][key(row)];a=p['atlases'][row['member']];assert a['group']==kind and a['source_member_sha256']==row['source_sha256'] and a['native_geometry']==[w,h,2] and a['native_data_offset']==192
 assert e['roi']==list(box) and e['native_geometry']==[w,h,2] and e['member']==row['member'] and row in e['references'] and sha(source_roi)==e['source_native_roi_sha256']
 return e

def native_roi(raw,w,box):
 x,y,X,Y=box
 return b''.join(raw[((yy//4)*(w//8)+xx//8)*32:((yy//4)*(w//8)+xx//8+1)*32] for yy in range(y,Y,4) for xx in range(x,X,8))

def pixels(e,box):
 x,y,X,Y=box;im=Image.open(BASE/e['file']);assert im.mode=='LA' and im.size==(X-x,Y-y);raw=im.tobytes();out=bytearray(len(raw)//2)
 for i in range(0,len(raw),2):
  lum,alpha=raw[i:i+2];assert lum%17==alpha%17==0;out[i//2]=(alpha//17<<4)|(lum//17)
 return bytes(out)

def load(kind,row,box,w,h,raw):
 e=metadata(kind,row,box,w,h,native_roi(raw,w,box));return pixels(e,box)

def check(kind,row,box,w,h,source_roi,output_roi):
 if not use_saved():return
 e=metadata(kind,row,box,w,h,source_roi);x,y,X,Y=box;W=X-x;H=Y-y;pix=pixels(e,box)
 # Independent native tile decoder: compare every actual output byte with editable pixels.
 assert len(output_roi)==W*H
 for yy in range(H):
  for xx in range(W):
   pos=((yy//4)*(W//8)+xx//8)*32+(yy%4)*8+xx%8;assert output_roi[pos]==pix[yy*W+xx]

def check_scope(kind):
 if not use_saved():return
 p=plan();fn='opening_subtitles.csv' if kind=='opening' else 'stage_subtitles.csv';rows=list(csv.DictReader((G/'ceviri'/fn).open(encoding='utf-8-sig',newline='')));expected={}
 for r in rows:
  if r['EN']!=r['TR']:expected.setdefault(key(r),[]).append(r)
 entries={k:v for k,v in p['frames'].items() if p['atlases'][v['member']]['group']==kind};assert set(entries)==set(expected) and all(v['references']==expected[k] for k,v in entries.items());assert {r['member'] for r in rows}=={n for n,a in p['atlases'].items() if a['group']==kind};assert p['groups'][kind]=={'physical_frames':len(rows),'physical_translated':sum(r['EN']!=r['TR'] for r in rows)}
 print('SUBTITLE ASSET HATA 0',kind,len(entries),'unique editable IA4 ROI masks')


def check_atlas(kind,name,member,offset,w,h):
 if not use_saved():return
 a=plan()['atlases'][name];assert a['group']==kind and a['source_member_sha256']==sha(member) and a['source_member_bytes']==len(member)
 assert a['native_geometry']==[w,h,2] and a['native_data_offset']==192 and a['disc_sparse_offset']==offset and a['source_pixel_data_sha256']==sha(member[192:192+w*h])
