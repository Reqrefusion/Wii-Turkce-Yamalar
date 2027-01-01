"""Actual HOME RFNT cell and I4 label inputs, source hash linked."""
import json,struct,csv,hashlib
from PIL import Image
from rcf_codec import G
BASE=G/'varliklar/home_native';PLAN=BASE/'plan.json';OUT=G/'yama/riivolution/RC8E7D/files/homebutton'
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
 import home,crash_home
 BASE.mkdir(parents=True,exist_ok=True);old=dict(members(crash_home.source('homeBtn_ENG.arc')));new=dict(members((OUT/'homeBtn_ENG.arc').read_bytes()));rr={r['dosya']:r['TR'] for r in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))};p=dict(labels={},glyphs={})
 for name,a in old.items():
  b=new[name]
  if a==b:continue
  if a[:4]==b'RFNT':
   aa,_=home.cmap_correct(a);bb,_=home.cmap_correct(b);f=home.gfx.Font(b);f.cmap=bb;src=home.gfx.Font(a);src.cmap=aa
   for c,g in bb.items():
    if c in aa:continue
    mat=f.matris(g);raw=bytes(v*17 for row in mat for v in row);w,h=len(mat[0]),len(mat);fn=f'glyph_{c:04x}.png';Image.frombytes('L',(w,h),raw).save(BASE/fn)
    donor={'\u00f6':ord('o'),'\u011f':ord('g'),'\u0131':ord('i'),'\u015f':ord('s')}[chr(c)]
    p['glyphs'][str(c)]=dict(source_sha=sha(a),target_sha=sha(b),gid=g,donor=donor,donor_gid=aa[donor],metric=list(f.metrik(g)),donor_metric=list(src.metrik(aa[donor])),blank_sha=sha(bytes(v for row in src.matris(g) for v in row)),dimensions=[w,h],png=fn,native_sha=sha(raw))
  else:
   im=home.decode(b);fn=f'label_{len(p["labels"]):02}.png';im.save(BASE/fn);p['labels'][sha(a)]=dict(name=name,translation=rr[name],target_sha=sha(b),dimensions=list(im.size),png=fn,native_sha=sha(im.tobytes()))
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def label(tpl,tr,check=False):
 import home
 r=read()['labels'][sha(tpl)];assert tr==r['translation'];im=Image.open(BASE/r['png'])
 assert im.mode=='L' and list(im.size)==r['dimensions'] and im.size==home.decode(tpl).size and all(v%17==0 for v in im.tobytes())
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
def verify():
 import home,crash_home
 a=crash_home.source('homeBtn_ENG.arc');b=(OUT/'homeBtn_ENG.arc').read_bytes();assert home.archive(a)==b
 r=read()
 for name,t in members(a):
  if sha(t) in r['labels']:label(t,r['labels'][sha(t)]['translation'],True)
 print('HOME ASSET HATA 0',len(r['labels']),'I4',len(r['glyphs']),'RFNT')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
