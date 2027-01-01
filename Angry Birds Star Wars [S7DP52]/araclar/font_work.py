"""Editable 16-bit XGST Turkish glyph strips, source metadata and unchanged native pages."""
from pathlib import Path
import argparse,hashlib,json,struct
import numpy as np
from PIL import Image
import yama_uret as y
ROOT=y.OYUN/'varliklar/font_native';PLAN=ROOT/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def pixels(a,r):
 pg,cp,x,yy,w,h=r;return a[yy:yy+h,x:x+w]
def raw(a):return np.asarray(a,dtype='>u2').tobytes()
def source(fn):
 b=(y.K/(fn+'.fnt')).read_bytes();v,n,pages,rs=y.fnt_oku(b)
 assert n==182 and len({r[1]for r in rs})==n
 arrays={};info=[]
 for p in sorted({r[0]for r in rs} | {0}):
  name=f'{fn}_{p:02d}.xgt';rr=(y.K/name).read_bytes();a,hdr=y.xgt_oku(rr);arrays[p]=(a,hdr)
  info.append({'page':p,'file':name,'sha256':sha(rr),'header_hex':hdr.hex(),'width':a.shape[1],'height':a.shape[0],'format':'GX-swizzled big-endian u16'})
 extra=[]
 for p in sorted(y.K.glob(fn+'_*.xgt')):
  if p.name not in {x['file']for x in info}:extra.append({'file':p.name,'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size,'status':'unused original page; untouched'})
 meta={'font':fn,'source_fnt_sha256':sha(b),'source_header_hex':b[:20].hex(),'source_records_sha256':sha(b[20:20+12*n]),'source_tail_sha256':sha(b[20+12*n:]),'source_tail_bytes':len(b)-20-12*n,'source_pages':info,'unused_pages':extra}
 return b,rs,arrays,meta
def donor_records(ch,rs,arrays):
 by={r[1]:r for r in rs};letters=y.KAYNAK[ch]+('i' if ch=='İ' else '')
 return [{'record':list(by[ord(c)]),'roi_sha256':sha(raw(pixels(arrays[by[ord(c)][0]][0],by[ord(c)])))} for c in letters]
def export():
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();plans=[]
 for fn in [n[:-4]for n in y.FNT_DOSYA]:
  b,rs,arrays,meta=source(fn);old={r[1]:r for r in rs};nb=(y.HEDEF/(fn+'.fnt')).read_bytes();_,_,_,newrs=y.fnt_oku(nb);new={r[1]:r for r in newrs};assert old.items()<=new.items()
  added=[new[cp]for cp in y.TR_KOD.values()];assert set(new)-set(old)==set(y.TR_KOD.values())
  ref,refadded=y._font_payloads_reference(fn)
  assert refadded==added and all((y.HEDEF/n).read_bytes()==d for n,d in ref.items())
  dst={pg:y.xgt_oku((y.HEDEF/f'{fn}_{pg:02d}.xgt').read_bytes())[0]for pg in arrays}
  strip=np.zeros((max(r[5]for r in added),sum(r[4]for r in added)),dtype=np.uint16);sx=0;cells=[]
  for r in added:
   pg,cp,x,yy,w,h=r;m=pixels(dst[pg],r);strip[:h,sx:sx+w]=m
   cells.append({'record':list(r),'strip_x':sx,'donors':donor_records(chr(cp),rs,arrays),'source_roi_sha256':sha(raw(pixels(arrays[pg][0],r))),'baseline_roi_sha256':sha(raw(m))});sx+=w
  name=fn+'.png';Image.fromarray(strip).save(ROOT/name)
  meta.update({'png':name,'cells':cells,'baseline_output_sha256':{n:sha(d)for n,d in ref.items()}})
  plans.append(meta)
 PLAN.write_text(json.dumps({'version':1,'fonts':plans},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(fn):
 b,rs,arrays,meta=source(fn);plan=json.loads(PLAN.read_text(encoding='utf-8'));assert plan['version']==1;p=next(x for x in plan['fonts']if x['font']==fn)
 assert all(p[k]==v for k,v in meta.items());im=Image.open(ROOT/p['png']);assert im.mode in ('I','I;16','I;16B','I;16L')
 a=np.asarray(im);cells=p['cells'];assert a.ndim==2 and a.shape==(max(c['record'][5]for c in cells),sum(c['record'][4]for c in cells))and np.all((a>=0)&(a<=65535));a=a.astype(np.uint16)
 occ={pg:np.zeros(aa.shape,dtype=bool)for pg,(aa,hdr)in arrays.items()}
 for r in rs:
  pg,_,x,yy,w,h=r;occ[pg][max(0,yy-1):yy+h+1,max(0,x-1):x+w+1]=True
 added=[];maps=[];sx=0
 for c,cp in zip(cells,y.TR_KOD.values()):
  r=tuple(c['record']);pg,cc,x,yy,w,h=r;assert cc==cp and pg in arrays and c['strip_x']==sx
  aa=arrays[pg][0];assert 0<=x<x+w<=aa.shape[1] and 0<=yy<yy+h<=aa.shape[0]
  assert not occ[pg][yy:yy+h,x:x+w].any()
  assert c['donors']==donor_records(chr(cp),rs,arrays) and sha(raw(pixels(aa,r)))==c['source_roi_sha256']
  m=a[:h,sx:sx+w].copy();assert (m>y.TH).any() and not a[h:,sx:sx+w].any()
  occ[pg][max(0,yy-1):yy+h+1,max(0,x-1):x+w+1]=True;sx+=w;added.append(r);maps.append(m)
 assert len(cells)==len(added)==6
 return p,b,rs,arrays,added,maps
def apply(fn):
 p,b,rs,arrays,added,maps=load(fn)
 for r,m in zip(added,maps):pixels(arrays[r[0]][0],r)[:]=m
 out={fn+'.fnt':y.fnt_yaz(b,rs+added)}
 for pg,(a,hdr)in arrays.items():out[f'{fn}_{pg:02d}.xgt']=y.xgt_yaz(a,hdr)
 assert set(out)==set(p['baseline_output_sha256'])
 return out,added
def verify_saved(fn,dst_fnt,dst_pages):
 p,b,rs,arrays,added,maps=load(fn);_,_,_,out=y.fnt_oku(dst_fnt);assert {r[1]:r for r in out}=={r[1]:r for r in rs+added}
 # Independent comparison against actual swizzled output bytes, not producer-generated pixel array.
 for r,m in zip(added,maps):
  pg,_,x,yy,w,h=r;d=dst_pages[pg];aw=struct.unpack_from('<H',d,16)[0];vals=[]
  for j in range(yy,yy+h):
   for i in range(x,x+w):
    off=32+((j//4)*(aw//4)+i//4)*32+(j%4)*8+(i%4)*2;vals.append(d[off:off+2])
  assert b''.join(vals)==raw(m)
 return len(added)
def check():
 total=0
 for fn in [n[:-4]for n in y.FNT_DOSYA]:
  out,added=apply(fn);ref,refadded=y._font_payloads_reference(fn);assert out==ref and added==refadded
  p=next(x for x in json.loads(PLAN.read_text(encoding='utf-8'))['fonts']if x['font']==fn)
  assert {n:sha(d)for n,d in out.items()}==p['baseline_output_sha256']
  assert all((y.HEDEF/n).read_bytes()==d for n,d in out.items())
  total+=len(added)
 assert total==30
 print('FONT WORK HATA 0: 5 native fonts, 30 glyphs, 11 output FNT/XGT files exact')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=ap.parse_args()
 if args.export:export()
 else:check()
