"""Editable, source-proven native font masks and ordinary safety-screen text ROIs."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/native_work'
EXPORT=False;RECORDS={};FONTS={}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def key(group,proof):return group+'_'+sha(json.dumps(proof,ensure_ascii=False,sort_keys=True).encode())[:24]
def image(group,proof,make=None):
 k=key(group,proof)
 if EXPORT and make:
  im,meta=make()
  if k not in RECORDS:
   DIR.mkdir(parents=True,exist_ok=True);im.save(DIR/(k+'.png'))
   RECORDS[k]={'group':group,'proof':proof,'metadata':meta,'png':k+'.png','mode':im.mode,'size':list(im.size),'initial_pixels_sha256':sha(im.tobytes())}
  else:assert sha(im.tobytes())==RECORDS[k]['initial_pixels_sha256']
  return im,meta
 p=json.loads((DIR/'plan.json').read_text('utf-8'));r=p['records'][k];assert r['proof']==proof
 im=Image.open(DIR/r['png']);assert im.mode==r['mode'] and list(im.size)==r['size'];return im,r['metadata']
def font_key(z):
 import font_native as f
 q,a=f.getatlas(z);ts=f.tables(z)
 # Hash only the ordinary native font atlas + six complete original table records.
 return sha(z[q:q+f.W*f.H]+b''.join(z[o:o+24*len(gs)] for o,gs in ts.values()))
def fontproof(z,old,newcode,c):
 import font_native as f
 q,a=f.getatlas(z);ts=f.tables(z);gs={g[0]:g for g in next(iter(ts.values()))[1]}
 g=gs[old];ag=gs[ord(c)]
 return {'native_font_sha256':font_key(z),'atlas_sha256':sha(z[q:q+f.W*f.H]),'old':old,'new':newcode,'base':c,'source_slot':list(f.rect(g)),'source_metric':list(g),'donor_metric':list(ag),'donor_roi':list(f.rect(ag)),'donor_pixel_sha256':sha(a.crop(f.rect(ag)).tobytes())}
def run(check=False):
 global EXPORT
 import font_native as f,strap
 from ff_codec import SRC,unpack,pack
 dest=ROOT/'yama/riivolution/SC7E52/files';EXPORT=not check;proofs={}
 for n in ('code_post_gfx.ff','code_post_gfx_mp.ff','code_post_gfx_zombie.ff'):
  a=(SRC/n).read_bytes();b=(dest/n).read_bytes();z,N=unpack(a),unpack(b)
  q,src=f.getatlas(z);Q,target=f.getatlas(N);ts=f.tables(z);nt=f.tables(N);assert q==Q
  gs={g[0]:g for g in next(iter(ts.values()))[1]};ng={g[0]:g for g in next(iter(nt.values()))[1]}
  if not check:
   for old,newcode,c in zip(f.OLD,f.TARGET,f.BASE):
    proof=fontproof(z,old,newcode,c);g=ng[newcode];im=target.crop(f.rect(g))
    record=struct.pack('>H6B4f',*g).hex();assert f.rect(g)[:2]==f.rect(gs[old])[:2]
    image('font',proof,lambda:(im,{'record_hex':record,'target_roi':list(f.rect(g))}))
  # Start from original native font + current other bytes, so proving exact compressed output doesn't need any text inspection.
  virgin=bytearray(N);virgin[q:q+f.W*f.H]=z[q:q+f.W*f.H]
  for name,(o,rows) in ts.items():
   assert nt[name][0]==o
   virgin[o:o+24*len(rows)]=z[o:o+24*len(rows)]
  proofs[n]={'source_sha256':sha(a),'patch_sha256':sha(b),'native_font_key':font_key(z),'atlas_offset':q,'table_offsets':{name:o for name,(o,_) in ts.items()}}
  if check:
   rebuilt=f.patch(bytes(virgin));assert rebuilt==N and pack(rebuilt)==b;assert f.validate(z,rebuilt)==72
 for n in sorted(strap.SHA):
  a=(strap.SOURCE/n).read_bytes();b=(dest/'images'/n).read_bytes();assert strap.patch(n,a)==b
  if check:
   from strap_dogrula import verify
   verify(n,a,b)
  proofs['images/'+n]={'source_sha256':sha(a),'patch_sha256':sha(b)}
 if check:
  p=json.loads((DIR/'plan.json').read_text('utf-8'));assert p['files']==proofs
  print('NATIVE WORK HATA 0',len(p['records']),'masks, 3 exact FF and 4 IWI payloads')
 else:
  (DIR/'plan.json').write_text(json.dumps({'records':RECORDS,'files':proofs},ensure_ascii=False,indent=2)+'\n','utf-8')
  print('export',len(RECORDS),'masks')
if __name__=='__main__':
 import native_work
 native_work.run('--check' in __import__('sys').argv)
