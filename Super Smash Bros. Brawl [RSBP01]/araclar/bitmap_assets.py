"""Actual accepted HOME I4 and TEX0 CMPR/I4 native text coverage masks."""
import json,hashlib,struct,csv
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/bitmap';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RSBP01/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def tee_mask(q,row):
 w,h,fmt=map(int,(row['width'],row['height'],row['format']));assert struct.unpack_from('>HHI',q,28)==(w,h,fmt)
 im=Image.new('L',(w,h));px=im.load()
 for y in range((h+7)//8*8):
  for x in range((w+7)//8*8):
   block=64+((y//8)*((w+7)//8)+(x//8))*32
   if fmt==14:
    p=block+((y%8)//4*2+(x%8)//4)*8
    c0,c1,word=struct.unpack_from('>HHI',q,p);assert c0==65535 and c1==int(row['ink565'],16)
    sel=(word>>(30-2*((y%4)*4+x%4)))&3;v={0:0,2:85,3:170,1:255}[sel]
   else:
    assert fmt==0;s=q[block+(y%8)*4+(x%8)//2];v=(s&15 if x%2 else s>>4)*17
   if x<w and y<h:px[x,y]=v
   else:assert v==0
 return im
def export():
 import home_menu as H,strap_grafik as S,native_arc as A,yama_uret as Y
 BASE.mkdir(parents=True,exist_ok=True);p=dict(home={},tex0={})
 a=dict(A.leaves(H.source_home(Y.KAYNAK)))[(0,)];b=dict(A.leaves((OUT/H.REL).read_bytes()))[(0,)];aa=H.u8_entries(a);bb=H.u8_entries(b)
 for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf8')):
  if r['EN']==r['TR']:continue
  k=r['member'];_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];assert sha(old)==r['source_sha256'];im,_=H.tpl_mask(new);fn=f'home_{len(p["home"]):02}.png';im.save(BASE/fn)
  p['home'][sha(old)]=dict(member=k,source_sha=sha(old),translation=r['TR'],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=fn)
 a=dict(A.leaves(A.dec((Y.KAYNAK/S.REL).read_bytes())));b=dict(A.leaves(A.dec((OUT/S.REL).read_bytes())))
 for r in S.rows():
  j=int(r['member']);o=int(r['offset']);old=a[(j,)];new=b[(j,)];z=int.from_bytes(old[o+4:o+8],'big');q=old[o:o+z];nq=new[o:o+z]
  assert sha(old)==r['member_sha256'] and sha(q)==r['source_sha256'] and q[:64]==nq[:64]
  im=tee_mask(nq,r);fn=r['name']+'.png';im.save(BASE/fn)
  p['tex0'][r['name']]=dict(member=j,offset=o,source_member_sha=sha(old),source_sha=sha(q),target_sha=sha(nq),format=int(r['format']),dimensions=list(im.size),translation=r['TR'],native_sha=sha(im.tobytes()),png=fn)
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def home(q,text):
 import home_menu as H
 r=read()['home'][sha(q)];assert text==r['translation'];im=Image.open(BASE/r['png']);src,off=H.tpl_mask(q);assert im.mode=='L' and im.size==src.size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();out=bytearray(q[:off])
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 return bytes(out)
def tex0(old,row,check=False):
 r=read()['tex0'][row['name']];assert r['source_sha']==sha(old) and r['translation']==row['TR'] and r['format']==int(row['format'])
 im=Image.open(BASE/r['png']);assert im.mode=='L' and list(im.size)==r['dimensions']
 quantum=85 if r['format']==14 else 17;assert all(v%quantum==0 for v in im.tobytes())
 if check:assert sha(im.tobytes())==r['native_sha']
 return im
def verify():
 import home_menu as H,strap_grafik as S,native_arc as A,yama_uret as Y
 a=dict(A.leaves(H.source_home(Y.KAYNAK)))[(0,)];b=dict(A.leaves((OUT/H.REL).read_bytes()))[(0,)];aa=H.u8_entries(a);bb=H.u8_entries(b)
 for key,r in read()['home'].items():
  _,o,n=aa[r['member']];_,q,z=bb[r['member']];assert sha(a[o:o+n])==key and home(a[o:o+n],r['translation'])==b[q:q+z]
 a=dict(A.leaves(A.dec((Y.KAYNAK/S.REL).read_bytes())));b=dict(A.leaves(A.dec((OUT/S.REL).read_bytes())))
 for row in S.rows():
  r=read()['tex0'][row['name']];j=r['member'];o=r['offset'];old=a[(j,)];new=b[(j,)];z=int.from_bytes(old[o+4:o+8],'big');q=old[o:o+z];nq=new[o:o+z]
  tex0(q,row,True);assert S.texture(q,row)==nq and sha(nq)==r['target_sha']
 print('BITMAP ASSET HATA 0',len(read()['home']),'HOME I4',len(read()['tex0']),'TEX0 actual mask')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
