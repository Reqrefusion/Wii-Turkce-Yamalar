"""Actual HOME I4/RFNT and RGB5A3 strap text masks, source-bound."""
import json,hashlib,struct,csv
from pathlib import Path
from PIL import Image
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/sdk_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/SDNP41/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def cell(f,info,gid):
 cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=info;sh,i=divmod(gid,rows*cols);x0=1+(i%rows)*(cw+1);y0=1+(i//rows)*(ch+1);out=[]
 for y in range(ch):
  for x in range(cw):
   xx=x0+x;yy=y0+y;off=ptr+sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
   out.append((f[off]&15 if xx%2 else f[off]>>4)*17)
 return bytes(out)
def strap_crop(raw,box):
 import strap
 w,h,W,H,o=strap.geom(raw);x,y,X,Y=box
 return b''.join(struct.pack('<H',struct.unpack_from('>H',raw,strap.at(W,o,a,b))[0]) for b in range(y,Y) for a in range(x,X))
def export():
 import home_menu as h,strap,yama_uret as Y
 BASE.mkdir(parents=True,exist_ok=True);p=dict(labels={},glyphs={},strap={})
 a=(Y.SOURCE/'files/HomeButton2/homeBtn_ENG.arc').read_bytes();b=(OUT/'HomeButton2/homeBtn_ENG.arc').read_bytes();aa=h.u8_entries(a);bb=h.u8_entries(b)
 for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig')):
  if r['EN']==r['TR']:continue
  k=r['member'];_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];assert sha(old)==r['source_sha256'];im,_=h.tpl_mask(new);fn=f'home_{len(p["labels"])}.png';im.save(BASE/fn)
  p['labels'][sha(old)]=dict(member=k,translation=r['TR'],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=fn)
 k=next(k for k in aa if k.endswith('.brfnt'));_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];_,am,metrics,info=h.parse_font(old);_,bm,nmetrics,ninfo=h.parse_font(new)
 p['source_font_sha']=sha(old);p['target_font_sha']=sha(new)
 for c,g in bm.items():
  if c in am:continue
  raw=cell(new,ninfo,g);fn=f'glyph_{c:04x}.png';Image.frombytes('L',ninfo[:2],raw).save(BASE/fn);p['glyphs'][str(c)]=dict(gid=g,metric=list(nmetrics[g]),native_sha=sha(raw),png=fn,dimensions=list(ninfo[:2]))
 for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig')):
  n=r['file'];a=(strap.SOURCE/n).read_bytes();b=(OUT/n).read_bytes();box=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));x,y,X,Y=box;raw=strap_crop(b,box);fn=f'strap_{sha(raw)[:16]}.png';Image.frombytes('I;16',(X-x,Y-y),raw).save(BASE/fn)
  t=p['strap'].setdefault(n,dict(source_sha=sha(a),target_sha=sha(b),rows=[]));t['rows'].append(dict(roi=list(box),source_roi_sha=sha(strap_crop(a,box)),native_sha=sha(raw),translation=r['TR'],png=fn))
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def label(q,text):
 import home_menu as h
 r=read()['labels'][sha(q)];assert text==r['translation'];im=Image.open(BASE/r['png']);src,off=h.tpl_mask(q);assert im.mode=='L' and im.size==src.size and all(v%17==0 for v in im.tobytes());w,hh=im.size;px=im.load();out=bytearray(q[:off])
 for yy in range(0,hh,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 return bytes(out)
def glyph(f,code,gid,cw,ch):
 r=read();assert sha(f)==r['source_font_sha'];q=r['glyphs'][str(code)];assert gid==q['gid'] and [cw,ch]==q['dimensions']
 im=Image.open(BASE/q['png']);assert im.mode=='L' and im.size==(cw,ch) and all(v%17==0 for v in im.tobytes())
 return im,tuple(q['metric'])
def strap_apply(raw,rows):
 import strap
 r=read()['strap'][rows[0]['file']];assert sha(raw)==r['source_sha'];w,h,W,H,o=strap.geom(raw);out=bytearray(raw)
 for row,q in zip(rows,r['rows']):
  x,y,X,Y=q['roi'];assert row['TR']==q['translation'] and sha(strap_crop(raw,(x,y,X,Y)))==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.size==(X-x,Y-y)
  for b in range(y,Y):
   for a in range(x,X):struct.pack_into('>H',out,strap.at(W,o,a,b),im.getpixel((a-x,b-y)))
 return bytes(out)
def verify():
 import home_menu as h,strap,yama_uret as Y
 for n,b in h.build_home(ROOT,Y.SOURCE).items():assert b==(ROOT/'yama/riivolution/SDNP41'/n.lstrip('/')).read_bytes()
 for n,b in strap.build_strap().items():assert b==(ROOT/'yama/riivolution/SDNP41'/n.lstrip('/')).read_bytes()
 print('SDK ASSET HATA 0',len(read()['labels']),'I4',len(read()['glyphs']),'RFNT',sum(len(q['rows']) for q in read()['strap'].values()),'RGB5A3 ROIs')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
