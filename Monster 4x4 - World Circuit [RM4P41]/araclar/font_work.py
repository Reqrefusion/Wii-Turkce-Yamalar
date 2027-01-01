"""Editable native 16x32 grayscale alias cells; no original atlas copied."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
import yama_uret as y
ROOT=y.ROOT/'varliklar/font_native';PLAN=ROOT/'plan.json'
def sha(x):return hashlib.sha256(x).hexdigest()
def raw_cell(data,x,yy,w=16,h=32):
 return b''.join(data[j*256+x:j*256+x+w]for j in range(yy,yy+h))
def source(src):
 data=(src/'font2.raw').read_bytes();assert len(data)==65536 and sha(data)==y.FONT_SHA
 return data
def export(src):
 old=source(src);target=y._font_reference(src);patch=y.OUT/y.ID/'files/data/font2.raw';assert target==patch.read_bytes()
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();cells=[]
 im=Image.new('L',(16*len(y.ALIAS),32),255)
 for i,(ch,alias)in enumerate(y.ALIAS.items()):
  code=alias.encode('cp1252')[0];row,col=divmod(code-32,16);x,yy=col*16,row*32
  before=raw_cell(old,x,yy);after=raw_cell(target,x,yy)
  assert before!=after and len(after)==512
  im.paste(Image.frombytes('L',(16,32),after),(i*16,0))
  cells.append({'character':ch,'unicode':ord(ch),'alias':alias,'native_code':code,'atlas_rect':[x,yy,16,32],'strip_x':i*16,'source_roi_sha256':sha(before),'baseline_roi_sha256':sha(after),'native_offset':yy*256+x,'native_row_stride':256,'fixed_cell_metrics':[16,32]})
 im.save(ROOT/'font2_tr.png')
 PLAN.write_text(json.dumps({'version':1,'source_path':'font2.raw','source_sha256':sha(old),'baseline_sha256':sha(target),'source_width':256,'source_height':256,'pixel_format':'L8 grayscale, linear rows; white background/black glyph','png':'font2_tr.png','cells':cells},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(src):
 old=source(src);p=json.loads(PLAN.read_text(encoding='utf-8'));assert p['version']==1 and p['source_sha256']==sha(old) and (p['source_width'],p['source_height'])==(256,256)
 im=Image.open(ROOT/p['png']);assert im.mode=='L' and im.size==(96,32)
 masks=[];used=set()
 assert len(p['cells'])==len(y.ALIAS)==6
 for i,(c,(ch,alias))in enumerate(zip(p['cells'],y.ALIAS.items())):
  code=alias.encode('cp1252')[0];row,col=divmod(code-32,16);x,yy=col*16,row*32
  assert (c['character'],c['unicode'],c['alias'],c['native_code'],c['atlas_rect'],c['strip_x'],c['native_offset'],c['native_row_stride'],c['fixed_cell_metrics'])==(ch,ord(ch),alias,code,[x,yy,16,32],i*16,yy*256+x,256,[16,32])
  assert sha(raw_cell(old,x,yy))==c['source_roi_sha256']
  area={(j,k)for j in range(x,x+16)for k in range(yy,yy+32)};assert not area&used;used|=area
  raw=im.crop((i*16,0,i*16+16,32)).tobytes();assert len(raw)==512 and any(v<255 for v in raw)
  masks.append((x,yy,raw))
 return p,old,masks
def apply(src):
 p,old,masks=load(src);out=bytearray(old)
 for x,yy,raw in masks:
  for j in range(32):out[(yy+j)*256+x:(yy+j)*256+x+16]=raw[j*16:j*16+16]
 return bytes(out)
def verify_saved(src,target):
 p,old,masks=load(src)
 for x,yy,raw in masks:assert raw_cell(target,x,yy)==raw
 return len(masks)
def check(src):
 p,old,masks=load(src);out=apply(src);assert out==y._font_reference(src)==(y.OUT/y.ID/'files/data/font2.raw').read_bytes()and sha(out)==p['baseline_sha256']
 assert all(sha(raw)==c['baseline_roi_sha256']for c,(_,_,raw)in zip(p['cells'],masks))
 print('FONT WORK HATA 0: 6 native alias cells, 65536 bytes identical')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--source',type=Path,default=y.SOURCE);m=a.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=a.parse_args()
 if args.export:export(args.source)
 else:check(args.source)
