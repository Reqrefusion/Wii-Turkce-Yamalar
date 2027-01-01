"""Actual HOME2/3 I4 labels and new RFNT cells; exact dedup."""
import json,csv,hashlib,struct
from pathlib import Path
from functools import lru_cache
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/home_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RGSP8P/files'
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
def label_key(q,text):return sha(q)+sha(text.encode())
def save(im):
 fn=sha(im.tobytes()+struct.pack('>HH',*im.size))+'.png'
 if not (BASE/fn).exists():im.save(BASE/fn)
 return fn
def export():
 import home_menu as h,yama_uret as Y
 BASE.mkdir(parents=True,exist_ok=True);p=dict(labels={},fonts={},physical_labels=[],physical_fonts=[])
 for d in ('HomeButton2','HomeButton3'):
  path=d+'/homeBtn_ENG.arc';a=(Y.SOURCE/'files'/path).read_bytes();b=(OUT/path).read_bytes();aa=h.u8_entries(a);bb=h.u8_entries(b)
  for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig')):
   if r['archive']!=path or r['EN']==r['TR']:continue
   k=r['member'];_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];assert sha(old)==r['source_sha256'];im,_=h.tpl_mask(new);key=label_key(old,r['TR'])
   p['labels'][key]=dict(source_sha=sha(old),translation=r['TR'],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=save(im));p['physical_labels'].append([path,k,key])
  k=next(k for k in aa if k.endswith('.brfnt'));_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];_,am,metrics,info=h.parse_font(old);_,bm,nmetrics,ninfo=h.parse_font(new)
  r=dict(source_font_sha=sha(old),target_font_sha=sha(new),glyphs={})
  for c,g in bm.items():
   if c in am:continue
   raw=cell(new,ninfo,g);im=Image.frombytes('L',ninfo[:2],raw);r['glyphs'][str(c)]=dict(gid=g,metric=list(nmetrics[g]),native_sha=sha(raw),png=save(im),dimensions=list(ninfo[:2]))
  p['fonts'][sha(old)]=r;p['physical_fonts'].append([path,k,sha(old)])
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def label(q,text):
 import home_menu as h
 r=read()['labels'][label_key(q,text)];assert text==r['translation'];im=Image.open(BASE/r['png']);src,off=h.tpl_mask(q);assert im.mode=='L' and im.size==src.size and all(v%17==0 for v in im.tobytes());w,hh=im.size;px=im.load();out=bytearray(q[:off])
 for yy in range(0,hh,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 return bytes(out)
def glyph(f,code,gid,cw,ch):
 r=read()['fonts'][sha(f)];q=r['glyphs'][str(code)];assert gid==q['gid'] and [cw,ch]==q['dimensions']
 im=Image.open(BASE/q['png']);assert im.mode=='L' and im.size==(cw,ch) and all(v%17==0 for v in im.tobytes());return im,tuple(q['metric'])
def verify():
 import home_menu as h,yama_uret as Y
 p=read()
 for path,k,key in p['physical_labels']:
  a=(Y.SOURCE/'files'/path).read_bytes();b=(OUT/path).read_bytes();_,o,n=h.u8_entries(a)[k];_,q,z=h.u8_entries(b)[k];r=p['labels'][key];assert label(a[o:o+n],r['translation'])==b[q:q+z]
 for path,k,key in p['physical_fonts']:
  a=(Y.SOURCE/'files'/path).read_bytes();b=(OUT/path).read_bytes();_,o,n=h.u8_entries(a)[k];_,q,z=h.u8_entries(b)[k];old=a[o:o+n];new=b[q:q+z];_,c,_,_=h.parse_font(new);assert h.expand_font(old,set(c))==new
 print('HOME ASSET HATA 0',len(p['physical_labels']),'physical labels',len(p['labels']),'unique labels',sum(len(p['fonts'][k]['glyphs']) for _,_,k in p['physical_fonts']),'physical RFNT glyphs',len(list(BASE.glob('*.png'))),'unique PNG')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
