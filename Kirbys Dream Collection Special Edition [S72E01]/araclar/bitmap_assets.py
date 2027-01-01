"""Actual accepted HOME I4 and strap CMPR/IA4 source-backed masks."""
import csv,json,struct,hashlib
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/bitmap';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/S72E01'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def u8(b):
 root=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,root+8)[0];names=root+n*12;rr={}
 for i in range(1,n):
  t,o,l=struct.unpack_from('>III',b,root+i*12)
  if t>>24:continue
  pos=names+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii');assert name not in rr;rr[name]=b[o:o+l]
 return rr
def save(im):
 fn=sha(im.tobytes()+struct.pack('>HH',*im.size))+'.png'
 if not (BASE/fn).exists():im.save(BASE/fn)
 return fn
def key(b,text):return sha(b)+sha(text.encode())
def cmpr_positions(w,box):
 x,y,X,Y=box
 for a in range(y,Y,4):
  for b in range(x,X,4):
   if b%4 or a%4 or b+4>X or a+4>Y:continue
   off=((a//8)*(w//8)+b//8)*32+((a%8)//4*2+(b%8)//4)*8
   yield b,a,off
def export():
 import yama_uret as Y,native_home as H,home_codec as C,native_strap as S
 BASE.mkdir(parents=True,exist_ok=True);p=dict(home={},physical_home=[],strap={})
 for path,digest in H.inventory().items():
  if path.endswith('.csv'):continue
  a=(H.SOURCE/'files'/path).read_bytes();b=(OUT/'files'/path).read_bytes();assert sha(a)==digest
  if 'LZ77_' in path:a,b=H.decode10(a),H.decode10(b)
  aa,bb=u8(a),u8(b)
  for r in H.tables('home_grafik.csv'):
   if r['path']!=path:continue
   old=aa[r['member']];new=bb[r['member']];assert sha(old)==r['sha'];im=C.decode(new);k=key(old,r['TR']);rec=dict(source_sha=sha(old),target_sha=sha(new),translation=r['TR'],dimensions=list(im.size),native_sha=sha(im.tobytes()),png=save(im))
   if k in p['home']:assert p['home'][k]==rec
   p['home'][k]=rec;p['physical_home'].append([path,r['member'],k])
 src=(S.SOURCE/S.PATH).read_bytes();dst=(OUT/S.PATH).read_bytes();aa,bb=u8(S.lz77.ac(src)),u8(S.lz77.ac(dst))
 for name in dict.fromkeys(r['member'] for r in S.rows()):
  a,b=aa[name],bb[name];h,w,fmt,off=struct.unpack_from('>HHII',a,20);assert a[:off]==b[:off]
  rr=[];old=S.cmpr_decode(a[off:],w,h) if fmt==14 else S.ia4decode(a[off:],w,h);new=S.cmpr_decode(b[off:],w,h) if fmt==14 else S.ia4decode(b[off:],w,h)
  for r in S.rows():
   if r['member']!=name:continue
   box=S.geometries(r);im=new.crop(box);source=old.crop(box);q=dict(roi=list(box),translation=r['TR'],source_pixel_sha=sha(source.tobytes()),pixel_sha=sha(im.tobytes()),png=save(im))
   if fmt==14:
    native=b''.join(b[off+o:off+o+8] for _,_,o in cmpr_positions(w,box));orig=b''.join(a[off+o:off+o+8] for _,_,o in cmpr_positions(w,box));fn=sha(native)+'.cmpr';(BASE/fn).write_bytes(native)
    q.update(block_file=fn,source_native_sha=sha(orig),native_sha=sha(native))
   rr.append(q)
  p['strap'][sha(a)]=dict(member=name,source_sha=sha(a),target_sha=sha(b),format=fmt,dimensions=[w,h],regions=rr)
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def home(tpl,tr,check=False):
 import home_codec as C
 r=read()['home'][key(tpl,tr)];im=Image.open(BASE/r['png']);old=C.decode(tpl);assert im.mode=='L' and im.size==old.size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=struct.unpack_from('>I',tpl,28)[0];out=bytearray(tpl[:off])
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 if check:assert sha(out)==r['target_sha'] and sha(im.tobytes())==r['native_sha']
 return bytes(out)
def strap(raw,spec,check=False):
 import native_strap as S
 r=read()['strap'][sha(raw)];h,w,fmt,off=struct.unpack_from('>HHII',raw,20);assert r['dimensions']==[w,h] and r['format']==fmt
 old=S.cmpr_decode(raw[off:],w,h) if fmt==14 else S.ia4decode(raw[off:],w,h);out=bytearray(raw)
 for row,q in zip(spec,r['regions']):
  x,y,X,Y=q['roi'];assert list(S.geometries(row))==q['roi'] and row['TR']==q['translation'] and sha(old.crop((x,y,X,Y)).tobytes())==q['source_pixel_sha']
  im=Image.open(BASE/q['png']);assert im.mode=='RGBA' and im.size==(X-x,Y-y)
  if check:assert sha(im.tobytes())==q['pixel_sha']
  if fmt==14:
   pos=list(cmpr_positions(w,q['roi']));blocks=(BASE/q['block_file']).read_bytes();assert sha(blocks)==q['native_sha'] and len(blocks)==len(pos)*8 and sha(b''.join(raw[off+o:off+o+8] for _,_,o in pos))==q['source_native_sha']
   changed=sha(im.tobytes())!=q['pixel_sha']
   for k,(a,b,o) in enumerate(pos):
    block=blocks[k*8:(k+1)*8]
    if changed:
     tile=im.crop((a-x,b-y,a-x+4,b-y+4));canvas=Image.new('RGBA',(8,8));canvas.paste(tile,(0,0));block=S.cmpr_encode(canvas)[:8]
    out[off+o:off+o+8]=block
  else:
   assert fmt==2 and (x,y,X,Y)==(0,0,w,h)
   out[off:]=S.ia4encode(im)
 if check:assert sha(out)==r['target_sha']
 return bytes(out)
def verify():
 import yama_uret as Y,native_home as H,native_strap as S
 p=read();cache={}
 for path,name,k in p['physical_home']:
  if path not in cache:
   a=(H.SOURCE/'files'/path).read_bytes();b=(OUT/'files'/path).read_bytes()
   if 'LZ77_' in path:a,b=H.decode10(a),H.decode10(b)
   cache[path]=u8(a),u8(b)
  a,b=cache[path];assert home(a[name],p['home'][k]['translation'],True)==b[name]
 aa=u8(S.lz77.ac((S.SOURCE/S.PATH).read_bytes()));bb=u8(S.lz77.ac((OUT/S.PATH).read_bytes()))
 for r in p['strap'].values():
  n=r['member'];assert strap(aa[n],[q for q in S.rows() if q['member']==n],True)==bb[n]
 print('BITMAP ASSET HATA 0',len(p['physical_home']),'physical HOME labels',len(p['home']),'unique',sum(len(r['regions']) for r in p['strap'].values()),'strap ROI')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
