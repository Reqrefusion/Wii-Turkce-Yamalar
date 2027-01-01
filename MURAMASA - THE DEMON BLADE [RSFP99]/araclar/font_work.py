"""Editable actual CI4 glyph cells from existing Muramasa font patches."""
from pathlib import Path
import argparse,hashlib,json,struct
import numpy as np
from PIL import Image
import yama_uret as y
ROOT=y.OYUN/'varliklar/font_native';PLAN=ROOT/'plan.json'
DONORS={'ğ':'g','Ğ':'G','ı':'i','İ':'Ii','ş':'s','Ş':'S'}
def sha(b):return hashlib.sha256(b).hexdigest()
def palette(raw):
 rgb=[];alpha=[]
 for v, in struct.iter_unpack('>H',raw):
  if v&0x8000:alpha.append(255);rgb.extend(((v>>k)&31)*255//31 for k in (10,5,0))
  else:alpha.append(((v>>12)&7)*255//7);rgb.extend(((v>>k)&15)*17 for k in (8,4,0))
 return rgb,bytes(alpha)
def source(ad):
 p=y.K/'_US/other'/ad;raw=p.read_bytes();d,ch=y.ftex_coz(raw);c=ch[0];o=c['tpl_off'];n=c['size'];tpl=bytearray(d[o:o+n]);idx,off,w,h=y.tpl_ci4_oku(tpl)
 img,pal=struct.unpack_from('>II',tpl,12);num,_,fmt,po=struct.unpack_from('>HHII',tpl,pal);assert (num,fmt)==(16,2)
 palette_bytes=bytes(tpl[po:po+num*2]);root=(y.K/'other'/ad).read_bytes()
 meta={'font':ad,'source_us_fcmp_sha256':sha(raw),'source_us_ftex_sha256':sha(d),'source_root_fcmp_sha256':sha(root),'source_root_differs':raw!=root,'root_patch_policy':'existing intentional US font mirror; distinct JP/root source is not used for glyph synthesis','source_chunks':[{**x,'tpl_sha256':sha(d[x['tpl_off']:x['tpl_off']+x['size']])}for x in ch],'source_first_tpl_header_sha256':sha(tpl[:off]),'source_palette_hex':palette_bytes.hex(),'palette_format':fmt,'width':w,'height':h,'native_data_offset':off,'native_tpl_offset':o,'slot_metric':[32,32],'encoding':'GX CI4 8x8 tile, low nibble first; byte slot index = CP1252 code minus 0x20'}
 return d,ch,tpl,idx,off,w,h,meta
def donor(ch,idx):
 return [{'code':ord(c),'source_roi_sha256':sha(y.hucre(idx,ord(c)).tobytes())}for c in DONORS[ch]]
def export():
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();plans=[]
 for ad in y.FONT_DOSYA:
  d,ch,tpl,idx,off,w,h,p=source(ad);out=y._font_reference(ad)
  assert out==(y.HEDEF/'files/_US/other'/ad).read_bytes()==(y.HEDEF/'files/other'/ad).read_bytes()
  dd,cc=y.ftex_coz(out);c=cc[0];target,*_=y.tpl_ci4_oku(dd[c['tpl_off']:c['tpl_off']+c['size']])
  strip=np.zeros((32,192),dtype=np.uint8);cells=[]
  for j,(ch,code)in enumerate(y.OZEL.items()):
   m=y.hucre(target,code);strip[:,j*32:(j+1)*32]=m;r,c=divmod(code-32,32)
   cells.append({'character':ch,'unicode':ord(ch),'native_code':code,'rect':[c*32,r*32,32,32],'strip_x':j*32,'donors':donor(ch,idx),'source_roi_sha256':sha(y.hucre(idx,code).tobytes()),'baseline_roi_sha256':sha(m.tobytes())})
  rgb,alpha=palette(bytes.fromhex(p['source_palette_hex']));im=Image.fromarray(strip,'P');im.putpalette(rgb+[0]*(768-len(rgb)));name=Path(ad).stem+'.png';im.save(ROOT/name,transparency=alpha)
  p.update({'png':name,'cells':cells,'baseline_fcmp_sha256':sha(out)});plans.append(p)
 PLAN.write_text(json.dumps({'version':1,'fonts':plans},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(ad):
 d,cs,tpl,idx,off,w,h,meta=source(ad);plan=json.loads(PLAN.read_text(encoding='utf-8'));assert plan['version']==1;p=next(x for x in plan['fonts']if x['font']==ad);assert all(p[k]==v for k,v in meta.items())
 im=Image.open(ROOT/p['png']);rgb,alpha=palette(bytes.fromhex(p['source_palette_hex']));assert im.mode=='P'and im.size==(192,32)and im.getpalette()[:48]==rgb and im.info.get('transparency')==alpha
 a=np.asarray(im);assert int(a.max())<=15 and len(p['cells'])==6
 masks={}
 for j,(c,(ch,code))in enumerate(zip(p['cells'],y.OZEL.items())):
  r,col=divmod(code-32,32);assert (c['character'],c['unicode'],c['native_code'],c['rect'],c['strip_x'])==(ch,ord(ch),code,[col*32,r*32,32,32],j*32)
  assert c['donors']==donor(ch,idx)and c['source_roi_sha256']==sha(y.hucre(idx,code).tobytes())
  m=a[:,j*32:(j+1)*32].copy();assert (m>0).sum()>10;masks[code]=m
 return p,d,cs,tpl,idx,off,w,h,masks
def apply(ad):
 p,d,cs,tpl,idx,off,w,h,masks=load(ad)
 for code,cell in masks.items():y.hcre_yaz(idx,code,cell)
 y.tpl_ci4_yaz(tpl,idx,off,w,h);o=cs[0]['tpl_off'];d[o:o+cs[0]['size']]=tpl
 return y.fcmp_yaz(bytes(d))
def verify_saved(ad,decoded_patch):
 p,d,cs,tpl,idx,off,w,h,masks=load(ad);base=p['native_tpl_offset']+off
 for code,m in masks.items():
  r,c=divmod(code-32,32);x,y0=c*32,r*32;vals=[]
  for j in range(y0,y0+32):
   for i in range(x,x+32):
    q=base+((j//8)*128+i//8)*32+(j%8)*4+(i%8)//2;vals.append((decoded_patch[q]>>(4*(i%2)))&15)
  assert bytes(vals)==m.tobytes()
 return len(masks)
def check():
 for ad in y.FONT_DOSYA:
  out=apply(ad);assert out==y._font_reference(ad)==(y.HEDEF/'files/_US/other'/ad).read_bytes()==(y.HEDEF/'files/other'/ad).read_bytes()
  p=next(x for x in json.loads(PLAN.read_text(encoding='utf-8'))['fonts']if x['font']==ad);assert sha(out)==p['baseline_fcmp_sha256']
 print('FONT WORK HATA 0: 3 US font sources, 18 actual glyph cells, 6 existing mirror outputs exact')
if __name__=='__main__':
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args()
 if a.export:export()
 else:check()
