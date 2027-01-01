"""Editable actual HOME I4 and RFNT glyphs, RGB5A3 strap text regions."""
import json,hashlib,struct
from pathlib import Path
from PIL import Image
import numpy as np
from ssf_codec import ROOT
BASE=ROOT/'varliklar/sdk_native'
PLAN=BASE/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def members(d):
 import home
 root=home.u32(d,4);cnt=home.u32(d,root+8);names=root+12*cnt
 for i in range(1,cnt):
  t,o,n=struct.unpack_from('>III',d,root+i*12)
  if not t>>24:
   pos=names+(t&0xffffff);yield d[pos:d.index(0,pos)].decode(),d[o:o+n]
def export():
 import home,mk_home,strap
 BASE.mkdir(parents=True,exist_ok=True)
 path=ROOT/'yama/riivolution/RKMP5D/files/HomeButton2'
 old=dict(members(mk_home.source('homeBtn_ENG.arc')));new=dict(members((path/'homeBtn_ENG.arc').read_bytes()))
 plan=dict(labels={},glyphs={},strap={})
 labels={r['dosya']:r['TR'] for r in __import__('csv').DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
 for name,a in old.items():
  b=new[name]
  if a==b:continue
  if a[:4]==b'RFNT':
   aa,_=home.cmap_correct(a);bb,_=home.cmap_correct(b);f=home.gfx.Font(b);f.cmap=bb
   source=home.gfx.Font(a);source.cmap=aa
   for c,g in bb.items():
    if c in aa:continue
    mat=f.matris(g);raw=bytes(v*17 for row in mat for v in row);w,h=len(mat[0]),len(mat)
    fn=f'glyph_{c:04x}.png';Image.frombytes('L',(w,h),raw).save(BASE/fn)
    donor={'\u00f6':ord('o'),'\u011f':ord('g'),'\u0131':ord('i'),'\u015f':ord('s')}[chr(c)]
    plan['glyphs'][str(c)]=dict(source_sha=sha(a),target_sha=sha(b),gid=g,donor=donor,donor_gid=aa[donor],metric=list(f.metrik(g)),donor_metric=list(source.metrik(aa[donor])),blank_sha=sha(bytes(v for row in source.matris(g) for v in row)),dimensions=[w,h],png=fn,native_sha=sha(raw))
  else:
   im=home.decode(b);fn=f'label_{len(plan["labels"]):02}.png';im.save(BASE/fn)
   plan['labels'][sha(a)]=dict(name=name,translation=labels[name],source_sha=sha(a),target_sha=sha(b),dimensions=list(im.size),png=fn,native_sha=sha(im.tobytes()))
 a=strap.SOURCE.read_bytes();b=(path/'wii-strap.tpl').read_bytes();old=strap.words(a);new=strap.words(b)
 for kind,(x,y,X,Y) in strap.REGIONS.items():
  fn=kind+'.png';raw=new[y:Y,x:X].astype('<u2').tobytes();Image.frombytes('I;16',(X-x,Y-y),raw).save(BASE/fn)
  plan['strap'][kind]=dict(translation=next(r['TR'] for r in strap.rows() if r['kind']==kind),source_sha=sha(a),target_sha=sha(b),roi=[x,y,X,Y],old_crop_sha=sha(old[y:Y,x:X].astype('<u2').tobytes()),native_sha=sha(raw),png=fn)
 PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=1),encoding='utf8')
def label(tpl,tr,check=False):
 import home
 r=read()['labels'][sha(tpl)];assert tr is None or tr==r['translation'];im=Image.open(BASE/r['png'])
 assert im.mode=='L' and list(im.size)==r['dimensions'] and im.size==home.decode(tpl).size
 assert all(v%17==0 for v in im.tobytes())
 w,h=im.size;px=im.load();off=struct.unpack_from('>I',tpl,28)[0];out=bytearray(tpl[:off])
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 if check:assert sha(im.tobytes())==r['native_sha'] and sha(out)==r['target_sha']
 return bytes(out)
def glyph(data,f,ch,gid,ng):
 r=read()['glyphs'][str(ord(ch))];assert sha(data)==r['source_sha'] and gid==r['donor_gid'] and ng==r['gid'] and list(f.metrik(gid))==r['donor_metric']==r['metric']
 assert sha(bytes(v for row in f.matris(ng) for v in row))==r['blank_sha']
 im=Image.open(BASE/r['png']);assert im.mode=='L' and list(im.size)==r['dimensions'] and all(v%17==0 for v in im.tobytes())
 w,h=im.size;raw=im.tobytes();return [[v//17 for v in raw[y*w:(y+1)*w]] for y in range(h)]
def strap_apply(data,check=False):
 import strap
 h,w,pw,off=strap.dimensions(data);a=strap.words(data)
 for kind,r in read()['strap'].items():
  assert r['translation']==next(x['TR'] for x in strap.rows() if x['kind']==kind)
  x,y,X,Y=r['roi'];assert sha(data)==r['source_sha'] and sha(a[y:Y,x:X].astype('<u2').tobytes())==r['old_crop_sha']
  im=Image.open(BASE/r['png']);assert im.size==(X-x,Y-y)
  q=np.asarray(im,dtype=np.uint16);assert (q&0x8000!=0).all()
  raw=q.astype('<u2').tobytes()
  if check:assert sha(raw)==r['native_sha']
  a[y:Y,x:X]=q
 out=data[:off]+a.reshape(h//4,4,pw//4,4).transpose(0,2,1,3).astype('>u2').tobytes()
 if check:assert sha(out)==r['target_sha']
 return out
def verify():
 import home,mk_home,strap
 path=ROOT/'yama/riivolution/RKMP5D/files/HomeButton2'
 a=mk_home.source('homeBtn_ENG.arc');b=(path/'homeBtn_ENG.arc').read_bytes()
 assert home.archive(a)==b
 for name,t in members(a):
  if sha(t) in read()['labels']:label(t,None,True)
 assert strap_apply(strap.SOURCE.read_bytes(),True)==(path/'wii-strap.tpl').read_bytes()
 print('SDK ASSET HATA 0',len(read()['labels']),'I4',len(read()['glyphs']),'RFNT',len(read()['strap']),'RGB5A3 text regions')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
