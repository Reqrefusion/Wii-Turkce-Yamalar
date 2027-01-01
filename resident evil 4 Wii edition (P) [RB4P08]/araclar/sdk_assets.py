"""Actual existing HOME I4/RFNT, RGB565 strap and CMPR reminder text masks."""
import json,hashlib,struct,csv
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/sdk_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RB4P08/files/DATA/files/Wii'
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
 x,y,X,Y=box;return b''.join(struct.pack('<H',struct.unpack_from('>H',raw,strap.pixel_pos(a,b))[0]) for b in range(y,Y) for a in range(x,X))
def cmpr_crop(raw):
 import wpad
 im=Image.new('RGB',(512,24));blocks=bytearray()
 for y in range(284,308,4):
  for x in range(0,512,4):
   pos=wpad.blockpos(x,y);block=raw[pos:pos+8];blocks+=block
   tile=Image.new('RGB',(4,4));tile.putdata(wpad.decode(block));im.paste(tile,(x,y-284))
 return im,bytes(blocks)
def export():
 import home_menu as h,strap,wpad
 BASE.mkdir(parents=True,exist_ok=True);p=dict(labels={},glyphs={},strap=[])
 a=(h.source_dir()/'HomeButton2/homeBtn_ENG.arc').read_bytes();b=(OUT/'HomeButton2/homeBtn_ENG.arc').read_bytes();aa=h.u8_entries(a);bb=h.u8_entries(b)
 for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig')):
  if r['EN']==r['TR']:continue
  k=r['member'];_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];assert sha(old)==r['source_sha256'];im,_=h.tpl_mask(new);fn=f'home_{len(p["labels"])}.png';im.save(BASE/fn)
  p['labels'][sha(old)]=dict(member=k,translation=r['TR'],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=fn)
 k=next(k for k in aa if k.endswith('.brfnt'));_,o,n=aa[k];_,q,z=bb[k];old=a[o:o+n];new=b[q:q+z];_,am,metrics,info=h.parse_font(old);_,bm,nmetrics,ninfo=h.parse_font(new)
 p['source_font_sha']=sha(old);p['target_font_sha']=sha(new)
 for c,g in bm.items():
  if c in am:continue
  raw=cell(new,ninfo,g);fn=f'glyph_{c:04x}.png';Image.frombytes('L',ninfo[:2],raw).save(BASE/fn);p['glyphs'][str(c)]=dict(gid=g,metric=list(nmetrics[g]),native_sha=sha(raw),png=fn,dimensions=list(ninfo[:2]))
 a=strap.locate().read_bytes();b=(OUT/'strap_eng.tpl').read_bytes()
 for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig')):
  box=tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1'])));x,y,X,Y=box;raw=strap_crop(b,box);fn=f'strap_{r["style"]}.png';Image.frombytes('I;16',(X-x,Y-y),raw).save(BASE/fn)
  p['strap'].append(dict(source_sha=sha(a),target_sha=sha(b),roi=list(box),source_roi_sha=sha(strap_crop(a,box)),native_sha=sha(raw),translation=r['TR'],png=fn))
 a=(h.source_dir()/'wpad_eng.tpl').read_bytes();b=(OUT/'wpad_eng.tpl').read_bytes();im,blocks=cmpr_crop(b);im.save(BASE/'wpad.png');(BASE/'wpad.cmpr').write_bytes(blocks)
 p['wpad']=dict(source_sha=sha(a),target_sha=sha(b),source_roi_sha=sha(cmpr_crop(a)[1]),native_sha=sha(blocks),pixel_sha=sha(im.tobytes()),translation=wpad.text_row()['TR'],roi=[0,284,512,308])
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
 out=bytearray(raw)
 for row,q in zip(rows,read()['strap']):
  x,y,X,Y=q['roi'];assert sha(raw)==q['source_sha'] and row['TR']==q['translation'] and sha(strap_crop(raw,(x,y,X,Y)))==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.size==(X-x,Y-y)
  for b in range(y,Y):
   for a in range(x,X):struct.pack_into('>H',out,strap.pixel_pos(a,b),im.getpixel((a-x,b-y)))
 return bytes(out)
def wpad_apply(raw):
 import wpad
 r=read()['wpad'];assert sha(raw)==r['source_sha'] and r['translation']==wpad.text_row()['TR'] and sha(cmpr_crop(raw)[1])==r['source_roi_sha']
 im=Image.open(BASE/'wpad.png');assert im.mode=='RGB' and im.size==(512,24);blocks=(BASE/'wpad.cmpr').read_bytes();assert sha(blocks)==r['native_sha'];out=bytearray(raw)
 changed=sha(im.tobytes())!=r['pixel_sha'];k=0
 for y in range(284,308,4):
  for x in range(0,512,4):
   pos=wpad.blockpos(x,y)
   if changed:
    old=list(wpad.decode(blocks[k:k+8]));new=list(im.crop((x,y-284,x+4,y-280)).getdata());block=blocks[k:k+8] if old==new else wpad.encode(new)
   else:block=blocks[k:k+8]
   out[pos:pos+8]=block;k+=8
 assert k==len(blocks);return bytes(out)
def verify():
 import home_menu as h,strap,wpad
 a=(h.source_dir()/'HomeButton2/homeBtn_ENG.arc').read_bytes();b=(OUT/'HomeButton2/homeBtn_ENG.arc').read_bytes()
 for k,(_,o,n) in h.u8_entries(a).items():
  q=a[o:o+n]
  if sha(q) in read()['labels']:
   _,p,z=h.u8_entries(b)[k];r=read()['labels'][sha(q)];assert label(q,r['translation'])==b[p:p+z]
 k=next(k for k in h.u8_entries(a) if k.endswith('.brfnt'));_,o,n=h.u8_entries(a)[k];_,p,z=h.u8_entries(b)[k];old=a[o:o+n];new=b[p:p+z]
 _,cm,_,_=h.parse_font(new);assert h.expand_font(old,set(cm))==new
 assert strap.build(ROOT)==(OUT/'strap_eng.tpl').read_bytes() and wpad.build((h.source_dir()/'wpad_eng.tpl').read_bytes())==(OUT/'wpad_eng.tpl').read_bytes()
 print('SDK ASSET HATA 0',len(read()['labels']),'I4',len(read()['glyphs']),'RFNT',len(read()['strap']),'RGB565 and 1 CMPR text ROI')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
