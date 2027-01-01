"""Source-proven native CI4 game font and CI4/IA4 text mask assets."""
from pathlib import Path
from PIL import Image
import struct,hashlib,json
from functools import lru_cache
import ss_raster as S
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/native_ci';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RB4P08'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def palpad(p):return p+[(0,0,0,0)]*(256-len(p))
def alpha(im):
 a=im.info.get('transparency')
 if a is None:return bytes([255])*256
 if isinstance(a,int):return bytes(0 if j==a else 255 for j in range(256))
 return a+bytes([255])*(256-len(a))
def save(raw,w,h,p):
 key=sha(raw+struct.pack('>HH',w,h)+bytes(v for c in p for v in c));fn=key+'.png'
 if not (BASE/fn).exists():
  im=Image.frombytes('P',(w,h),raw);p=palpad(p);im.putpalette([v for c in p for v in c[:3]]);im.info['transparency']=bytes(c[3] for c in p);im.save(BASE/fn)
 return fn
def load(fn,w,h,p):
 im=Image.open(BASE/fn);assert im.mode=='P' and im.size==(w,h);q=palpad(p)
 assert im.getpalette()==[v for c in q for v in c[:3]] and alpha(im)==bytes(c[3] for c in q)
 raw=im.tobytes();assert max(raw)<len(p);return raw
def fontpal(f):
 # Native TPL palette header points to the exact 16 RGB5A3 words.
 t=f.t;palhdr=struct.unpack_from('>I',f.b,t+16)[0];n,_,__,fmt,ptr=struct.unpack_from('>HBBII',f.b,t+palhdr);assert n==16 and fmt==2
 p=[]
 for v in struct.unpack_from('>16H',f.b,t+ptr):
  p.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&0x8000 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7))
 return p
def cell(f,code):return bytes(v for row in f.cell(code) for v in row)
def font_apply(b,record=None,check=False):
 import yama_uret as Y
 r=record or read()['fonts'][sha(b)];f=Y.Font(b);assert sha(b)==r['source_sha'];p=fontpal(f)
 for q in r['glyphs']:
  code=q['code'];base=q['donor'];assert sha(cell(f,code))==q['old_cell_sha'] and sha(cell(f,base))==q['donor_cell_sha']
  assert list(f.spacing(code))==q['old_metric'] and list(f.spacing(base))==q['metric']
  raw=load(q['png'],32,32,p)
  if check:assert sha(raw)==q['native_sha']
  f.set_cell(code,[list(raw[y*32:y*32+32]) for y in range(32)]);f.set_spacing(code,q['metric'])
 if check:assert sha(f.b)==r['target_sha']
 return bytes(f.b)
def raster_key(t,text,style):return sha(t['header'])+sha(t['payload'])+sha((text+'\0'+style).encode())
def raster_apply(t,text,style,record=None,check=False):
 r=record or read()['rasters'][raster_key(t,text,style)]
 assert r['source_sha']==sha(t['payload']) and r['header_sha']==sha(t['header']) and r['translation']==text and r['style']==style
 w,h=t['w'],t['h'];ix=S.indices(t);raw=load(r['png'],w,h,t['palette'])
 for y in range(h):ix[y*t['pw']:y*t['pw']+w]=raw[y*w:(y+1)*w]
 out=S.encode(t,ix)
 if check:assert sha(raw)==r['native_sha'] and sha(out)==r['target_sha']
 return out
def inventory():
 import yama_uret as Y,ss_inventory as I
 kay=Y.kaynak_bul();ss=kay/'files/SS/eng';dest=Y.HEDEF_FILES;cache={}
 for r in S.rows(ROOT)+I.rows(ROOT):
  name=r['file'];key=(name,r['member'],r['tpl_offset'])
  if name not in cache:cache[name]=(ss/name).read_bytes()
  b=cache[name];t=S.parse(b,int(r['member']),int(r['tpl_offset'],16))
  overlay=OUT/'overlays'/S.filename(r)
  if overlay.exists():n=overlay.read_bytes()
  else:
   q=S.parse((dest/'SS/eng'/name).read_bytes(),int(r['member']),int(r['tpl_offset'],16));assert q['header']==t['header'];n=q['payload']
  assert sha(b)==r['source_sha256'] and sha(t['payload'])==r['payload_sha256'] and sha(t['header'])==r['header_sha256']
  yield key,t,r,n
def export():
 import yama_uret as Y
 BASE.mkdir(parents=True,exist_ok=True);p={'fonts':{},'physical_fonts':{},'rasters':{},'physical_rasters':[]}
 for a in sorted((Y.kaynak_bul()/'files/Font').glob('*_p.fnt')):
  old=a.read_bytes();new=(Y.HEDEF_FILES/'Font'/a.name).read_bytes();f=Y.Font(old);nf=Y.Font(new);pal=fontpal(f);rr=[]
  for code,ch,base,_ in Y.YENI_KODLAR:
   raw=cell(nf,code);idx=code-0x80;box=[(idx%32)*32,(idx//32)*32,(idx%32)*32+32,(idx//32)*32+32]
   rr.append(dict(code=code,character=ch,donor=base,roi=box,old_metric=list(f.spacing(code)),metric=list(nf.spacing(code)),old_cell_sha=sha(cell(f,code)),donor_cell_sha=sha(cell(f,base)),native_sha=sha(raw),png=save(raw,32,32,pal)))
  rec=dict(source_sha=sha(old),target_sha=sha(new),glyphs=rr);p['fonts'][sha(old)]=rec;p['physical_fonts'][a.name]=sha(old)
  assert font_apply(old,rec,True)==new
 for key,t,r,n in inventory():
  k=raster_key(t,r['TR'],r['style']);p['physical_rasters'].append([*key,k])
  if k not in p['rasters']:
   q=dict(t,payload=n);ix=S.indices(q);w,h=t['w'],t['h'];raw=bytes(ix[y*t['pw']+x] for y in range(h) for x in range(w))
   rec=dict(source_sha=sha(t['payload']),header_sha=sha(t['header']),target_sha=sha(n),translation=r['TR'],style=r['style'],dimensions=[w,h],native_sha=sha(raw),png=save(raw,w,h,t['palette']))
   p['rasters'][k]=rec;assert raster_apply(t,r['TR'],r['style'],rec,True)==n
  else:assert sha(n)==p['rasters'][k]['target_sha']
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def verify():
 import yama_uret as Y
 p=read()
 for name,k in p['physical_fonts'].items():
  a=(Y.kaynak_bul()/'files/Font'/name).read_bytes();assert sha(a)==k and font_apply(a,check=True)==(Y.HEDEF_FILES/'Font'/name).read_bytes()
 for key,t,r,n in inventory():assert raster_apply(t,r['TR'],r['style'],check=True)==n
 print('CI ASSET HATA 0',len(p['physical_fonts']),'faces',sum(len(r['glyphs']) for r in p['fonts'].values()),'glyphs',len(p['physical_rasters']),'physical labels',len(p['rasters']),'unique')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
