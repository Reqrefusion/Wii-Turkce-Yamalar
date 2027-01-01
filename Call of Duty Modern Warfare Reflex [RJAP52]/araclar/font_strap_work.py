"""Ordinary font and standalone system-safety asset inputs only."""
from pathlib import Path
import struct,hashlib,json
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/font_strap'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/RJAP52/files'
from functools import lru_cache
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(maxsize=1)
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def image(r,mode):
 with Image.open(DIR/r['file']) as im:
  assert im.mode==mode and list(im.size)==r['size'];return im.copy()
def key(atlas,rawrow,name):
 return sha(atlas)+':'+name+':'+sha(rawrow)
def font_mask(atlas,name,g,base):
 r=plan()['physical'][key(atlas,struct.pack('>H6B4f',*g),name)];assert r['donor_record_hex']==struct.pack('>H6B4f',*base).hex()
 mask=image(plan()['masks'][r['mask']],'L');assert mask.getextrema()[1]<=15
 return mask.point(lambda v:v*17),r['dy'],r
def strap_mask(name,data,row):
 r=plan()['strap'][sha(data)+':'+row['kind']];assert name in r['copies'] and r['text']==row['TR'] and r['source_header_sha256']==sha(data[:28]) and r['box']==[int(row[k]) for k in ('x0','y0','x1','y1')]
 return image(r,'RGB')
def export():
 import font_native as F,strap as S
 from ff_codec import SRC,unpack
 DIR.mkdir(parents=True,exist_ok=True)
 data={k:{} for k in ('physical','masks','strap')}
 def save(k,idx,im,**meta):
  fn=f'{k}_{len(data[k]):03d}.png';im.save(DIR/fn);data[k][idx]={'file':fn,'size':list(im.size),'pixels_sha256':sha(im.tobytes()),**meta}
 for filename in ('code_post_gfx.ff','code_post_gfx_mp.ff'):
  orig=(SRC/filename).read_bytes();prev=(OUT/'english'/filename).read_bytes();a,b=unpack(orig),unpack(prev)
  # Read only the explicitly named font alpha/color textures and glyph tables.
  p,src=F.getatlas(a);q,dst=F.getatlas(b);assert p==q;rgbp,rgbr,_=F.rgb_original(a);assert F.rgb_original(b)[:2]==(rgbp,rgbr)
  at=a[p:p+F.ATLAS_BYTES];old,new=F.tables(a),F.tables(b)
  for name,(off,rows) in old.items():
   noff,rr=new[name];assert off==noff;gs={g[0]:g for g in rows}
   for i,(g,z) in enumerate(zip(rows,rr)):
    if g[0] not in F.OLD:continue
    c=F.BASE[F.OLD.index(g[0])];base=gs[ord(c)];r=F.rect(g);R=F.rect(z);raw=dst.crop(R);candidate,dy=F.make(c,src.crop(F.rect(base)));assert raw.tobytes()==candidate.tobytes()
    mask=Image.fromarray(np.array(raw,dtype=np.uint8)//17,'L');k=sha(mask.tobytes())+':'+str(mask.size)
    if k not in data['masks']:save('masks',k,mask,max=15)
    idx=key(at,struct.pack('>H6B4f',*g),name)
    rec={'mask':k,'source_alpha_sha256':sha(at),'source_rgb_sha256':sha(rgbr),'font_name':name,'codepoint_alias':g[0],'donor_codepoint':ord(c),'donor_record_hex':struct.pack('>H6B4f',*base).hex(),'donor_roi':list(F.rect(base)),'donor_mask_sha256':sha(src.crop(F.rect(base)).tobytes()),'destination_old_roi':list(r),'destination_roi':list(R),'new_record_hex':struct.pack('>H6B4f',*z).hex(),'dy':dy,'physical':[{'file':filename,'source_ff_sha256':sha(orig),'table_offset':off+i*24}]}
    if idx in data['physical']:
     before=data['physical'][idx];assert all(before[k]==v for k,v in rec.items() if k!='physical');before['physical']+=rec['physical']
    else:data['physical'][idx]=rec
 for n in S.SHA:
  raw=(S.SOURCE/n).read_bytes();prev=(OUT/S.PREFIX/n).read_bytes();assert sha(raw)==S.SHA[n];out=bytearray(raw)
  for row in (r for r in S.rows() if r['file']==n):
   kind=row['kind'];x,y,X,Y=S.regions(n)[kind];im=S.render_generated(row,X-x,Y-y)
   idx=sha(raw)+':'+kind;fg=(90,90,90) if kind=='grey' else (0,167,215)
   if idx in data['strap']:
    r=data['strap'][idx];assert r['pixels_sha256']==sha(im.tobytes()) and r['text']==row['TR'];r['copies'].append(n)
   else:save('strap',idx,im,copies=[n],source_sha256=sha(raw),source_header_sha256=sha(raw[:28]),box=[x,y,X,Y],text=row['TR'],endpoint=word_for(S,fg))
   for yy in range(y,Y,8):
    for xx in range(x,X,8):
     off=28+((yy//8)*80+xx//8)*32;out[off:off+32]=S.tileencode(im.crop((xx-x,yy-y,xx-x+8,yy-y+8)),fg)
  assert out==prev
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:len(v) for k,v in data.items()},'physical glyph rows',sum(len(x['physical']) for x in data['physical'].values()))
def word_for(S,fg):return [65535,S.word(fg)]
def check():
 import font_native as F,strap as S,strap_dogrula as D
 from ff_codec import SRC,unpack,pack
 data=plan();assert len(data['masks'])==18 and len(data['physical'])==36 and sum(len(r['physical']) for r in data['physical'].values())==72 and len(data['strap'])==4
 for filename in ('code_post_gfx.ff','code_post_gfx_mp.ff'):
  source=(SRC/filename).read_bytes();previous=(OUT/'english'/filename).read_bytes();a,b=unpack(source),unpack(previous)
  p,src=F.getatlas(a);P,dst=F.getatlas(b);assert p==P
  old,new=F.tables(a),F.tables(b);f=bytearray(b);at=a[p:p+F.ATLAS_BYTES];f[p:p+F.ATLAS_BYTES]=at
  for name,(off,rows) in old.items():
   noff,rr=new[name];assert off==noff;gs={r[0]:r for r in rows}
   for i,(g,z) in enumerate(zip(rows,rr)):
    if g[0] not in F.OLD:assert g==z;continue
    r=data['physical'][key(at,struct.pack('>H6B4f',*g),name)];ref=next(x for x in r['physical'] if x['file']==filename)
    assert ref['source_ff_sha256']==sha(source) and ref['table_offset']==off+i*24
    assert r['new_record_hex']==struct.pack('>H6B4f',*z).hex() and r['destination_roi']==list(F.rect(z))
    f[off+i*24:off+(i+1)*24]=a[off+i*24:off+(i+1)*24]
  # Existing non-font opaque bytes stay exactly as in previous FF; do not parse gameplay or localize members.
  assert F.patch(bytes(f))==b and pack(b)==previous
  assert F.validate(a,b)==36*2
  print(filename,'ordinary font HATA 0',len(previous),'previous packed bytes exact')
 total=0
 for n in S.SHA:
  a=(S.SOURCE/n).read_bytes();b=(OUT/S.PREFIX/n).read_bytes();assert S.patch(n,a)==b
  total+=D.verify(n,a,b)
 print('SAFETY HATA 0 4 IWI / 8 physical text ROI',total,'changed native CMPR tiles')
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites masks).')
