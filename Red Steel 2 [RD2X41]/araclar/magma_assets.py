"""Editable source-proven MAGMA native CMPR generated glyph regions/mips."""
import json,hashlib,struct
from functools import lru_cache
from PIL import Image
from native_abe import ROOT,read_entry,decode,Entry
BASE=ROOT/'varliklar/magma_font';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RD2X41/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def patched(i):
 d=(OUT/'abe_dir.bin').read_bytes();tail=(OUT/'abe_tail.bin').read_bytes();size,_,_,key,_,o,flags,ds=struct.unpack_from('<8I',d,200*i+100)
 from native_abe import SOURCE_SIZE
 base=SOURCE_SIZE//2048*2048
 return decode(tail,Entry(i,size,key,o-base,flags,ds))
def textures(d,k):
 import font_native as f
 o=f.findtex(d,k);w,h=struct.unpack_from('<HH',d,o+24);p=o+28
 for l in range(11 if k==f.HD else 1):
  ww=max(1,w>>l);hh=max(1,h>>l);n=f.texsize(ww,hh);yield l,ww,hh,d[p:p+n];p+=n
def export():
 import font_native as f
 BASE.mkdir(parents=True,exist_ok=True);p={}
 for k in (f.REG,f.HD):
  source=read_entry(8);new=patched(8);st=list(textures(source,k));nt=list(textures(new,k));table=read_entry(6 if k==f.HD else 2110);newtable=patched(6 if k==f.HD else 2110)
  oldrows=f.fontinfo(table)[0][-1];rows=f.fontinfo(newtable)[0][-1];by={r[0]:r for r in oldrows};nr={r[0]:r for r in rows}
  bg=(0,0,255) if k==f.HD else (0,0,0);r=dict(source_entry_sha=sha(source),target_entry_sha=sha(new),table_source_sha=sha(table),table_target_sha=sha(newtable),key=k,bg=list(bg),glyphs=[],levels=[])
  im=f.cmpr_decode(nt[0][3],1024,1024)
  for c,base in f.ADD.items():
   q=nr[ord(c)];donor=by[ord(base)];x=int(q[6]*1024);y=1024-int(q[9]*1024)-1;box=(x,y,x+q[1]+2,y+q[2]+2)
   crop=im.crop(box);fn=f'{k:08x}_{ord(c):04x}.png';crop.save(BASE/fn)
   assert box[1]>=512
   r['glyphs'].append(dict(code=ord(c),donor=ord(base),donor_metric=struct.pack('>H5h4fH',*donor).hex(),metric=struct.pack('>H5h4fH',*q).hex(),roi=list(box),png=fn,pixel_sha=sha(crop.tobytes())))
  for (l,w,h,o),(_,W,H,n) in zip(st,nt):
   assert W==w
   if H==h:assert n==o;continue
   if h%8==0:
    assert n[:len(o)]==o;target=n[len(o):];blank=f.cmpr_encode(Image.new('RGB',(w,H-h),bg),bg);mode='append'
   else:
    # Only tiny mip tiles cross the old/new boundary; use source-proven exact native patch.
    target=n;blank=bytes(len(n));mode='replace'
   assert len(target)==len(blank) and len(target)%8==0
   diff=[[i,target[i:i+8].hex()] for i in range(0,len(target),8) if target[i:i+8]!=blank[i:i+8]]
   r['levels'].append(dict(level=l,source_sha=sha(o),target_sha=sha(n),mode=mode,baseline_sha=sha(blank),patch=diff))
  p[str(k)]=r
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def plan(k):
 import font_native as f
 r=read()[str(k)];source=read_entry(8);table=read_entry(6 if k==f.HD else 2110)
 assert sha(source)==r['source_entry_sha'] and sha(table)==r['table_source_sha']
 rows={q[0]:q for q in f.fontinfo(table)[0][-1]};bg=tuple(r['bg']);im=Image.new('RGB',(1024,512),bg);mapping={}
 for q in r['glyphs']:
  assert struct.pack('>H5h4fH',*rows[q['donor']]).hex()==q['donor_metric'];v=struct.unpack('>H5h4fH',bytes.fromhex(q['metric']));assert v[0]==q['code']
  x,y,X,Y=q['roi'];mask=Image.open(BASE/q['png']);assert mask.mode=='RGB' and mask.size==(X-x,Y-y)
  im.paste(mask,(x,y-512));mapping[chr(q['code'])]=v
 return im,mapping,bg
@lru_cache(None)
def blank_native(w,h,bg):
 import font_native as f
 return f.cmpr_encode(Image.new('RGB',(w,h),bg),bg)
def level(k,l,orig,ww,hh,nh,added,bg):
 import font_native as f
 r=read()[str(k)];edited=any(sha(Image.open(BASE/q['png']).tobytes())!=q['pixel_sha'] for q in r['glyphs'])
 if nh==hh:return orig
 if edited:
  bottom=added.resize((ww,nh-hh),Image.Resampling.BOX)
  if hh%8==0:return orig+f.cmpr_encode(bottom,bg)
  combined=Image.new('RGB',(ww,nh),bg);combined.paste(f.cmpr_decode(orig,ww,hh),(0,0));combined.paste(bottom,(0,hh));return f.cmpr_encode(combined,bg)
 q=next(q for q in r['levels'] if q['level']==l)
 assert sha(orig)==q['source_sha']
 blank=blank_native(ww,nh-hh,bg) if q['mode']=='append' else bytes(f.texsize(ww,nh))
 assert sha(blank)==q['baseline_sha'];out=bytearray(blank)
 for pos,val in q['patch']:
  assert pos%8==0 and 0<=pos<=len(out)-8;out[pos:pos+8]=bytes.fromhex(val)
 result=(orig+bytes(out)) if q['mode']=='append' else bytes(out)
 assert sha(result)==q['target_sha']
 return result
def verify():
 import font_native as f
 for i in f.FONT_DATA:
  old=read_entry(i);new=patched(i);assert f.patch_data(i,old)==new;f.validate_font(i,old,new)
 for i in f.FONT_TABLES|f.FONT_META:
  old=read_entry(i);new=patched(i)
  if i==2110:continue # separate UI content changes validated by full checker
  assert f.patch_font(i,old)==new
 print('MAGMA ASSET HATA 0',len(read()),'native faces',sum(len(q['glyphs']) for q in read().values()),'editable glyph masks')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
