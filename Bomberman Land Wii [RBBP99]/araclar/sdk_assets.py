"""Actual existing native RFNT glyph cells and CMPR strap text-only ROIs."""
import json,struct,hashlib,csv
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/sdk_native';PLAN=BASE/'plan.json'
OUT=ROOT/'yama/riivolution/RBBP99/files/cddata.dig.g16'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def group_source():
 import home_yama_uret as h
 with (h.DEFAULT_SRC/'cddata.dig').open('rb') as f:
  f.seek(16*16);sector,size,count,zero=struct.unpack('>4I',f.read(16));assert count==9 and zero==0;f.seek(sector*2048);b=f.read(size*2048)
 return b
def item(g,j):
 typ,n,o,z=struct.unpack_from('>4I',g,j*16);assert z==0 and o+n<=len(g);return g[o:o+n]
def font(arc):
 n=struct.unpack_from('>I',arc,4)[0];count=struct.unpack_from('>I',arc,n+8)[0]
 rr=[]
 for j in range(1,count):
  t,o,l=struct.unpack_from('>III',arc,n+j*12)
  if not t>>24 and arc[o:o+4]==b'RFNT':rr.append(arc[o:o+l])
 assert len(rr)==1;return rr[0]
def strap_roi(raw,i,box):
 import atlas_incele as A,strap
 t=list(A.tpl(raw))[i];_,_,w,h,fmt,off,payload,*_=t;x,y,X,Y=box;im=Image.new('RGB',(X-x,Y-y));native=bytearray()
 assert all(v%8==0 for v in box)
 for b in range(y,Y,8):
  for a in range(x,X,8):
   pos=off+((b//8)*(w//8)+a//8)*32;q=raw[pos:pos+32];native+=q;im.paste(strap.tiledecode(q),(a-x,b-y))
 return im,bytes(native)
def export():
 import home_yama_uret as h,strap
 BASE.mkdir(parents=True,exist_ok=True);a=group_source();b=OUT.read_bytes();r=dict(source_group_sha=sha(a),target_group_sha=sha(b),fonts={},physical_font_members=[],strap=[])
 for i in (0,8):
  old=font(item(a,i));new=font(item(b,i));om,_=h.cmap_correct(old);nm,_=h.cmap_correct(new);f=h.gfx.Font(new);f.cmap=nm;src=h.gfx.Font(old);src.cmap=om;rr={}
  for c,g in nm.items():
   if c in om:continue
   mat=f.matris(g);w,hh=len(mat[0]),len(mat);raw=bytes(v*17 for row in mat for v in row);fn=f'glyph_{c:04x}_{sha(raw)[:8]}.png';Image.frombytes('L',(w,hh),raw).save(BASE/fn)
   donor={'\u00f6':ord('o'),'\u011f':ord('g'),'\u0131':ord('i'),'\u015f':ord('s')}[chr(c)]
   rr[str(c)]=dict(gid=g,metric=list(f.metrik(g)),donor=donor,donor_gid=om[donor],donor_metric=list(src.metrik(om[donor])),blank_sha=sha(bytes(v for row in src.matris(g) for v in row)),dimensions=[w,hh],native_sha=sha(raw),png=fn)
  r['fonts'][sha(old)]=dict(source_sha=sha(old),target_sha=sha(new),glyphs=rr);r['physical_font_members'].append([i,sha(old)])
 old=item(a,5);new=item(b,5);assert sha(old)==strap.SOURCE_HASH;r['strap_source_sha']=sha(old);r['strap_target_sha']=sha(new)
 for j,row in enumerate(strap.rowlist()):
  i=int(row['texture']);box=[int(row[k]) for k in ('x0','y0','x1','y1')];im,blocks=strap_roi(new,i,box);fn=f'strap_{j}.png';im.save(BASE/fn);native=f'strap_{j}.cmpr';(BASE/native).write_bytes(blocks)
  r['strap'].append(dict(texture=i,roi=box,translation=row['TR'],kind=row['kind'],source_roi_sha=sha(strap_roi(old,i,box)[1]),native_sha=sha(blocks),pixel_sha=sha(im.tobytes()),png=fn,blocks=native))
 PLAN.write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
def glyph(data,f,ch,gid,ng):
 r=read()['fonts'][sha(data)]['glyphs'][str(ord(ch))];assert r['gid']==ng and r['donor_gid']==gid and list(f.metrik(gid))==r['donor_metric']==r['metric']
 assert sha(bytes(v for row in f.matris(ng) for v in row))==r['blank_sha']
 im=Image.open(BASE/r['png']);assert im.mode=='L' and list(im.size)==r['dimensions'] and all(v%17==0 for v in im.tobytes())
 w,h=im.size;raw=im.tobytes();return [[v//17 for v in raw[y*w:(y+1)*w]] for y in range(h)]
def strap_apply(raw,check=False):
 import strap,atlas_incele as A
 r=read();assert sha(raw)==r['strap_source_sha'];out=bytearray(raw);tex=list(A.tpl(raw))
 for row,q in zip(strap.rowlist(),r['strap']):
  i=q['texture'];x,y,X,Y=q['roi'];assert i==int(row['texture']) and row['TR']==q['translation'] and sha(strap_roi(raw,i,q['roi'])[1])==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.mode=='RGB' and im.size==(X-x,Y-y);native=(BASE/q['blocks']).read_bytes();assert sha(native)==q['native_sha'];changed=sha(im.tobytes())!=q['pixel_sha'];_,_,w,h,fmt,off,*_=tex[i];k=0
  for b in range(y,Y,8):
   for a in range(x,X,8):
    pos=off+((b//8)*(w//8)+a//8)*32;tile=native[k:k+32]
    if changed:
     desired=im.crop((a-x,b-y,a-x+8,b-y+8))
     if desired.tobytes()!=strap.tiledecode(tile).tobytes():tile=strap.tileencode(desired,(90,90,90) if row['kind']=='grey' else (0,167,215))
    out[pos:pos+32]=tile;k+=32
  assert k==len(native)
 if check:assert sha(out)==r['strap_target_sha']
 return bytes(out)
def verify():
 import home_yama_uret as h
 a=group_source();b=OUT.read_bytes();r=read();assert sha(a)==r['source_group_sha'] and sha(b)==r['target_group_sha']
 for i,k in r['physical_font_members']:
  old=font(item(a,i));new=font(item(b,i));assert sha(old)==k and h.font_patch(old,''.join(chr(c) for c in h.cmap_correct(new)[0]))==new
 assert strap_apply(item(a,5),True)==item(b,5)
 print('SDK ASSET HATA 0',len(r['physical_font_members']),'RFNT copies',sum(len(r['fonts'][k]['glyphs']) for i,k in r['physical_font_members']),'physical glyphs',len(r['strap']),'strap ROI')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
