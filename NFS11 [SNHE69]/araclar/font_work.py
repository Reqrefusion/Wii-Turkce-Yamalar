"""Native C4 editable index strips for existing Hot Pursuit Turkish glyphs."""
from pathlib import Path
import argparse,hashlib,json,struct
import numpy as np
from PIL import Image
import yama_uret as y
ROOT=y.OYUN/'varliklar/font_native';PLAN=ROOT/'plan.json'
def sha(d):return hashlib.sha256(d).hexdigest()
def pixels(a,r):
 pg,cp,x,yy,w,h=r;return a[yy:yy+h,x:x+w]
def palette(raw):
 rgb=[];alpha=[]
 for v, in struct.iter_unpack('>H',raw):
  if v&0x8000:
   alpha.append(255);rgb.extend(((v>>s)&31)*255//31 for s in (10,5,0))
  else:
   alpha.append(((v>>12)&7)*255//7);rgb.extend(((v>>s)&15)*17 for s in (8,4,0))
 return rgb,bytes(alpha)
def source(ad,src):
 b=(src/f'FE/Fonts/{ad}.FNT').read_bytes();assert b[:4]==b'XGSF';n,pages=struct.unpack_from('<2I',b,8);assert n==911 and len(b)==16+12*n
 rs=[list(struct.unpack_from('<6H',b,16+12*i))for i in range(n)];assert len({r[1]for r in rs})==n
 info=[];a={}
 for p in range(pages):
  name=f'FE/Fonts/{ad}_{p:02d}.twi';a[p]=y.twi_idx(src/name);pix,raw,w,h,off=a[p];assert off==64
  info.append({'page':p,'file':name,'sha256':sha(raw),'header_hex':bytes(raw[:32]).hex(),'palette_hex':bytes(raw[32:off]).hex(),'base_sha256':sha(raw[off:off+w*h//2]),'mip_tail_sha256':sha(raw[off+w*h//2:]),'width':w,'height':h,'data_offset':off})
 assert len(set(x['palette_hex']for x in info))==1
 meta={'font':ad,'source_fnt_sha256':sha(b),'source_header_hex':b[:16].hex(),'source_records_sha256':sha(b[16:]),'source_pages':info,'target_page':pages-1,'format':'C4 indexed RGB5A3 palette; native low-nibble-first GX 8x8 tiles; only base mip modified'}
 return b,rs,a,meta
def donor(cp,rs,a):
 lookup={r[1]:r for r in rs};letters=y.KAYNAK[cp]+('i' if cp==0x0130 else '')
 return [{'record':lookup[ord(c)],'roi_sha256':sha(pixels(a[lookup[ord(c)][0]][0],lookup[ord(c)]).tobytes())}for c in letters]
def export():
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();plan=[]
 for ad in y.FONTLAR:
  b,rs,a,meta=source(ad,y.K);fnt,twis,added=y._font_reference(ad)
  assert (y.HEDEF/f'FE/Fonts/{ad}.FNT').read_bytes()==fnt and all((y.HEDEF/'FE/Fonts'/n).read_bytes()==d for n,d in twis.items())
  lp=meta['target_page'];target=y.twi_idx(y.HEDEF/f'FE/Fonts/{ad}_{lp:02d}.twi')[0];strip=np.zeros((max(r[5]for r in added),sum(r[4]for r in added)),dtype=np.uint8);sx=0;cells=[]
  for r in added:
   pg,cp,x,yy,w,h=r;m=pixels(target,r);strip[:h,sx:sx+w]=m
   cells.append({'record':r,'strip_x':sx,'donors':donor(cp,rs,a),'source_roi_sha256':sha(pixels(a[pg][0],r).tobytes()),'baseline_roi_sha256':sha(m.tobytes())});sx+=w
  rgb,alpha=palette(bytes.fromhex(meta['source_pages'][lp]['palette_hex']))
  im=Image.fromarray(strip,'P');im.putpalette(rgb+[0]*(768-len(rgb)));name=ad+'.png';im.save(ROOT/name,transparency=alpha)
  meta.update({'png':name,'cells':cells,'baseline_fnt_sha256':sha(fnt),'baseline_twi_sha256':{n:sha(d)for n,d in twis.items()}})
  plan.append(meta)
 PLAN.write_text(json.dumps({'version':1,'fonts':plan},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(ad,src):
 b,rs,a,meta=source(ad,src);plan=json.loads(PLAN.read_text(encoding='utf-8'));assert plan['version']==1;p=next(x for x in plan['fonts']if x['font']==ad)
 assert all(p[k]==v for k,v in meta.items());lp=p['target_page'];im=Image.open(ROOT/p['png']);rgb,alpha=palette(bytes.fromhex(p['source_pages'][lp]['palette_hex']))
 assert im.mode=='P' and im.getpalette()[:48]==rgb and im.info.get('transparency')==alpha
 strip=np.asarray(im);cells=p['cells'];assert strip.shape==(max(c['record'][5]for c in cells),sum(c['record'][4]for c in cells))and int(strip.max())<=15
 used=set();old=set();added=[];masks=[];sx=0;lookup={r[1]:r for r in rs}
 for r in rs:
  if r[0]!=lp:continue
  _,_,x,yy,w,h=r;old.update((i,j)for i in range(x,x+w)for j in range(yy,yy+h))
 for cp,c in zip(y.HEDEF_KOD,cells):
  r=c['record'];pg,cc,x,yy,w,h=r;assert pg==lp and cc==cp and c['strip_x']==sx and (w,h)==tuple(lookup[ord(y.KAYNAK[cp])][4:])
  aa=a[pg][0];area={(i,j)for i in range(x,x+w)for j in range(yy,yy+h)}
  assert all(0<=i<aa.shape[1]and 0<=j<aa.shape[0]for i,j in area)and not area&(used|old)
  used.update(area);assert not pixels(aa,r).any() and sha(pixels(aa,r).tobytes())==c['source_roi_sha256'] and c['donors']==donor(cp,rs,a)
  m=strip[:h,sx:sx+w].copy();assert m.any() and not strip[h:,sx:sx+w].any();added.append(r);masks.append(m);sx+=w
 assert len(cells)==len(added)==6
 return p,b,rs,a,added,masks
def apply(ad,src=None):
 src=src or y.K;p,b,rs,a,added,masks=load(ad,src);lp=p['target_page']
 pix,raw,w,h,off=a[lp]
 for r,m in zip(added,masks):pixels(pix,r)[:]=m
 fnt=b[:8]+struct.pack('<I',len(rs)+len(added))+b[12:16]+b''.join(struct.pack('<6H',*r)for r in rs+added)
 out=y.twi_yaz(pix,raw,w,h,off)
 return fnt,{f'{ad}_{lp:02d}.twi':out},added
def verify_saved(ad,src,patched_fnt,patched_twi):
 p,b,rs,a,added,masks=load(ad,src)
 exp=b[:8]+struct.pack('<I',len(rs)+len(added))+b[12:16]+b''.join(struct.pack('<6H',*r)for r in rs+added)
 assert exp==patched_fnt
 # Direct native nibble extraction, independent from atlas producer.
 offset=p['source_pages'][p['target_page']]['data_offset']
 for r,m in zip(added,masks):
  _,cp,x,yy,w,h=r;v=[]
  for j in range(yy,yy+h):
   for i in range(x,x+w):
    q=offset+((j//8)*64+i//8)*32+(j%8)*4+(i%8)//2
    v.append((patched_twi[q]>>(4*(1-i%2)))&15)
  assert bytes(v)==m.tobytes(),(ad,cp)
 return len(added)
def check():
 total=0
 for ad in y.FONTLAR:
  fnt,twis,added=apply(ad);assert (fnt,twis,added)==y._font_reference(ad)
  p=next(x for x in json.loads(PLAN.read_text(encoding='utf-8'))['fonts']if x['font']==ad)
  assert sha(fnt)==p['baseline_fnt_sha256'] and {n:sha(d)for n,d in twis.items()}==p['baseline_twi_sha256']
  assert (y.HEDEF/f'FE/Fonts/{ad}.FNT').read_bytes()==fnt and all((y.HEDEF/'FE/Fonts'/n).read_bytes()==d for n,d in twis.items());total+=len(added)
 assert total==18
 print('FONT WORK HATA 0: 3 native fonts, 18 glyphs, 6 exact existing FNT/TWI payloads')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=ap.parse_args()
 if args.export:export()
 else:check()
