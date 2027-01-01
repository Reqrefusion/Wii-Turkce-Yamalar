"""Editable native Sumo font page inputs, preserving exact original generated CMPR/I4 words."""
import argparse,collections,functools,hashlib,io,json,struct,zlib
from pathlib import Path
from PIL import Image
import numpy as np
import font as F
import format as fmt
G=fmt.GAME;V=G/'varliklar/glifler'
ROOT=G/'yama/riivolution/R3RP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def manifest():
 return json.loads((G/'yama/manifest.json').read_text(encoding='utf8'))
def source_targets():
 for rec in manifest()['files']:
  if not rec['glyphs']:continue
  rel=rec['path'].removeprefix('Resource/SumoToolResources/');p=fmt.SOURCE/rel
  a=p.read_bytes();b=(ROOT/rec['path']).read_bytes();assert sha(a)==rec['source'] and sha(b)==rec['output']
  for i,(x,z) in enumerate(zip(fmt.unpack(a),fmt.unpack(b))):
   aa={m:d for m,o,d in fmt.chunks(x)};bb={m:d for m,o,d in fmt.chunks(z)}
   if b'FONT' in aa:yield rel,i,aa[b'PTEX'],aa[b'FONT'],bb[b'PTEX'],bb[b'FONT']
def export():
 pages={};refs=[];out={};blob=bytearray();total=0
 for rel,i,pt,ft,pt2,ft2 in source_targets():
  old=F.parse_font(ft);new=F.parse_font(ft2);ot=F.parse_tex(pt);nt=F.parse_tex(pt2)
  for h,(head,rows) in old.items():
   nr=new[h][1];adds=list((collections.Counter(nr)-collections.Counter(rows)).elements());assert not(collections.Counter(rows)-collections.Counter(nr))
   if not adds:continue
   adds.sort(key=lambda q:q[1]);assert len({r[1] for r in adds})==len(adds)
   th=adds[0][0];assert all(r[0]==th for r in adds) and th not in ot
   info,raw=nt[th];im=F.decode_atlas(info,raw);w,height=im.size
   layout=[list(r[1:]) for r in adds];key=sha(raw+json.dumps(layout,separators=(',',':')).encode())
   # An alias is deduplicated only if complete native page bytes and every metric/ROI/code agree.
   if key not in pages:
    mask=np.zeros((height,w),bool)
    for r in adds:
     _,c,x,y,W,H,*_=r;assert x>=0 and y>=0 and x+W<=w and y+H<=height and not mask[y:y+H,x:x+W].any()
     mask[y:y+H,x:x+W]=True
     # Some tiny source glyphs lose fill at native quantization; preserve prior pixels exactly.
    pix=np.asarray(im);assert not pix[:,:,3][~mask].any()
    name=f'page_{key[:20]}.png';out[name]=png(im);packed=zlib.compress(raw,9);off=len(blob);blob.extend(packed)
    pages[key]=dict(png=name,size=[w,height],native_sha256=sha(raw),native_offset=off,native_packed_length=len(packed),working_rgba_sha256=sha(im.tobytes()),layout=layout)
   else:assert pages[key]['native_sha256']==sha(raw) and pages[key]['layout']==layout
   refs.append(dict(entry=rel,block=i,font_hash=h,source_pt_sha256=sha(pt),source_font_sha256=sha(ft),source_font_records_sha256=sha(b''.join(F.GLYPH.pack(*r) for r in rows)),target_texture_hash=th,native_texture_header=list(info[:6])+list(info[7:]),target_page_id=key))
   total+=len(adds)
 assert total==23670 and len(refs)==844
 out['native_pages.zlib']=bytes(blob)
 out['glif_manifest.json']=(json.dumps(dict(physical_pages=len(refs),physical_glyphs=total,unique_working_pages=len(pages),native_blob_sha256=sha(blob),pages=pages,physical=refs),ensure_ascii=False,separators=(',',':'))+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/k).exists() or (V/k).read_bytes()==v for k,v in out.items()),'Existing glyph inputs differ; preserve edits'
 for k,v in out.items():(V/k).write_bytes(v)
 print('GLIF EXPORT HATA 0:',len(refs),'physical pages',len(pages),'unique editable pages',total,'glyphs; native bytes',len(blob))
@functools.lru_cache(maxsize=1)
def assets():
 m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));refs={(r['entry'],r['block'],r['font_hash']):r for r in m['physical']};raw=(V/'native_pages.zlib').read_bytes()
 assert len(refs)==m['physical_pages']==844 and sha(raw)==m['native_blob_sha256']
 return m,refs,raw
def native_raw(page):
 m,refs,blob=assets();o=page['native_offset'];n=page['native_packed_length'];b=zlib.decompress(blob[o:o+n]);assert sha(b)==page['native_sha256'];return b
def suboff(w,x,y):
 return ((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def alphaoff(w,x,y):
 return ((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
@functools.lru_cache(maxsize=64)
def edited_page(key):
 m,refs,_=assets();p=m['pages'][key];raw=native_raw(p);w,h=p['size'];info=(0,2,w,h,w,h,0,0x3f800000,0x3f800000,len(raw)//2)
 old=F.decode_atlas(info,raw);assert sha(old.tobytes())==p['working_rgba_sha256']
 path=V/p['png'];assert path.resolve().parent==V.resolve()
 with Image.open(path) as f:assert f.mode=='RGBA' and list(f.size)==p['size'];im=f.copy()
 a=np.asarray(old);b=np.asarray(im);mask=np.zeros((h,w),bool)
 for code,x,y,W,H,*metrics in p['layout']:
  assert not mask[y:y+H,x:x+W].any();mask[y:y+H,x:x+W]=True
 assert np.array_equal(a[~mask],b[~mask]),'edited outside glyph cells'
 if old.tobytes()==im.tobytes():return raw
 assert np.all(b[:,:,3]%17==0),'I4 alpha must be multiple of 17'
 out=bytearray(raw);color_changed=np.any(a[:,:,:3]!=b[:,:,:3],axis=2)
 if color_changed.any():
  co=F.cmpr_encode(im.convert('RGB').convert('RGBA'))
  for y in range(0,h,4):
   for x in range(0,w,4):
    if color_changed[y:y+4,x:x+4].any():
     off=suboff(w,x,y);out[off:off+8]=co[off:off+8]
 for y,x in np.argwhere(a[:,:,3]!=b[:,:,3]):
  y=int(y);x=int(x);off=len(raw)//2+alphaoff(w,x,y);sh=0 if x%2 else 4;out[off]=(out[off]&~(15<<sh))|(int(b[y,x,3])//17<<sh)
 # CMPR quantization is block-wide; reject changes that would affect an unedited neighboring glyph or exterior.
 final=np.asarray(F.decode_atlas(info,bytes(out)));edited=np.zeros((h,w),bool)
 for code,x,y,W,H,*metrics in p['layout']:
  if np.any(a[y:y+H,x:x+W]!=b[y:y+H,x:x+W]):edited[y:y+H,x:x+W]=True
 assert np.array_equal(a[~edited],final[~edited]),'native CMPR change crosses edited glyph ROI'
 return bytes(out)
def page_for(entry,block,h,ptex,fonts,rows,missing,th):
 rel=entry.relative_to(fmt.SOURCE).as_posix();m,refs,_=assets();r=refs[(rel,block,h)]
 assert r['source_pt_sha256']==sha(ptex) and r['source_font_sha256']==sha(fonts)
 assert r['source_font_records_sha256']==sha(b''.join(F.GLYPH.pack(*q) for q in rows)) and r['target_texture_hash']==th
 p=m['pages'][r['target_page_id']];assert [g[0] for g in p['layout']]==missing
 raw=edited_page(r['target_page_id']);w,height=p['size'];info=(th,2,w,height,w,height,0,0x3f800000,0x3f800000,len(raw)//2)
 assert list(info[:6])+list(info[7:])==r['native_texture_header']
 return info,raw,[(th,*q) for q in p['layout']]
def check():
 import yama_uret as y
 lookup,_=y.load();needed=''.join(set(''.join(lookup.values())))+F.TURKISH
 lib=F.Library(sorted(fmt.SOURCE.rglob('*.stz')))
 count=glyphs=0
 for rec in manifest()['files']:
  if not rec['glyphs']:continue
  p=fmt.SOURCE/rec['path'].removeprefix('Resource/SumoToolResources/');a=p.read_bytes()
  out,n,k,g=y.patchfile(p,a,lookup,lib,needed)
  assert out==(ROOT/rec['path']).read_bytes() and g==rec['glyphs'],rec['path'];count+=1;glyphs+=g
 assert count==222 and glyphs==23670
 m,_,_=assets();print('GLIF GIRDI HATA 0:',count,'exact complete STZ',m['physical_pages'],'pages',m['unique_working_pages'],'editable pages',glyphs,'glyph records')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
