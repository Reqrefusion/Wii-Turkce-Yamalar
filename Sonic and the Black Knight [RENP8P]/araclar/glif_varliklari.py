"""Source-proven actual appended native I4 GVR glyph pages; no original atlas copy."""
import argparse,hashlib,io,json,math,struct
from pathlib import Path
from PIL import Image
import knight_codec as K
G=K.B;V=G/'varliklar/glifler';ROOT=G/'yama/riivolution/RENP8P/files'
TR='ÇĞİÖŞÜçğıöşü'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def record(r):return struct.pack('>I4f',*r).hex()
def box(r,w,h):
 return [round(r[1]*w),round(r[2]*h),round(r[3]*w),round(r[4]*h)]
def export():
 m=json.loads((G/'raporlar/glyph_map.json').read_text(encoding='utf8'));out={};groups=[];count=0;pages=0
 for path,rec in m.items():
  srcraw=(K.DEFAULT/path).read_bytes();dstrain=(ROOT/path).read_bytes();assert sha(srcraw)==rec['sha256'] and sha(dstrain)==rec['patch_sha256']
  _,src=K.parse_text(K.DEFAULT/path);_,dst=K.parse_text(ROOT/path)
  for fn,meta in rec['sheets'].items():
   tx,gl=K.fte(src[fn+'.fte']);nt,ng=K.fte(dst[fn+'.fte']);assert len(gl)==meta['initial'] and nt[:len(tx)]==tx and ng[:len(gl)]==gl
   cache={int(i):tuple(v) for i,v in meta['glyphs'].items()};assert set(cache)==set(range(len(gl)+10,len(ng)+10))
   glyphs=[];pp=[]
   for idx in range(len(tx),len(nt)):
    name,w,h=nt[idx];native=dst[(name+'.gvr').lower()];im=K.gvr_i4(native);assert im.size==(w,h) and K.pack_i4(im)==native
    slots=[]
    for gid,(size,ch) in sorted(cache.items()):
     r=ng[gid-10]
     if r[0]!=idx:continue
     x,y,X,Y=box(r,w,h);assert 0<=x<X<=w and 0<=y<Y<=h and Y-y==size and im.crop((x,y,X,Y)).getbbox()
     slots.append(dict(gid=gid,size=size,character=ch,record=record(r),roi=[x,y,X,Y],native_mask_sha=sha(im.crop((x,y,X,Y)).tobytes())))
    px=bytearray(w*h)
    for a in slots:
     x,y,X,Y=a['roi']
     for yy in range(y,Y):
      for xx in range(x,X):j=yy*w+xx;assert not px[j];px[j]=1
    assert all(not v or px[i] for i,v in enumerate(im.tobytes()))
    pn=name+'_calisma.png';assert pn not in out;out[pn]=png(im);pp.append(dict(texture_index=idx,name=name,png=pn,size=[w,h],native_sha=sha(native),working_mask_sha=sha(im.tobytes()),glyph_rois=slots));pages+=1
   for gid,(size,ch) in sorted(cache.items()):
    r=ng[gid-10];assert (ch==' ' and r[2]==r[4]) or r[0]>=len(tx)
    glyphs.append(dict(gid=gid,size=size,character=ch,native_record=record(r)))
   groups.append(dict(path=path,fte=fn,source_archive_sha=rec['sha256'],source_fte_sha=sha(src[fn+'.fte']),target_fte_sha=sha(dst[fn+'.fte']),source_texture_count=len(tx),source_glyph_count=len(gl),source_atlases=[dict(name=n,width=w,height=h,sha256=sha(src[(n+'.gvr').lower()])) for n,w,h in tx],glyphs=glyphs,pages=pp));count+=len(glyphs)
 assert len(groups)==34 and count==2132 and pages==34
 out['glif_manifest.json']=(json.dumps(dict(groups=groups,added_glyph_records=count,new_pages=pages),ensure_ascii=False,separators=(',',':'))+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==b for n,b in out.items()),'Existing glyph masks differ; preserve edits'
 for n,b in out.items():(V/n).write_bytes(b)
 print('GLIF EXPORT HATA 0:',len(groups),'groups',pages,'I4 pages',count,'native glyph records')
def page_mask(a):
 p=V/a['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode=='L' and list(f.size)==a['size'];im=f.copy()
 w,h=im.size;used=bytearray(w*h)
 for c in a['glyph_rois']:
  x,y,X,Y=c['roi'];assert 0<=x<X<=w and 0<=y<Y<=h and im.crop((x,y,X,Y)).getbbox()
  for yy in range(y,Y):
   for xx in range(x,X):j=yy*w+xx;assert not used[j];used[j]=1
 assert all(v%17==0 and (not v or used[i]) for i,v in enumerate(im.tobytes()))
 raw=K.pack_i4(im)
 if sha(im.tobytes())==a['working_mask_sha']:assert sha(raw)==a['native_sha']
 return im
def load_group(path,fn,archive_sha,source_items,tx,gl,chars):
 m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));a=next(x for x in m['groups'] if x['path']==path and x['fte']==fn)
 assert archive_sha==a['source_archive_sha'] and sha(source_items[fn+'.fte'])==a['source_fte_sha']
 assert len(tx)==a['source_texture_count'] and len(gl)==a['source_glyph_count']
 for x,(n,w,h) in zip(a['source_atlases'],tx):assert (x['name'],x['width'],x['height'],x['sha256'])==(n,w,h,sha(source_items[(n+'.gvr').lower()]))
 needed={(size,c) for size,cc in chars.items() for c in set(cc+TR) if c!='\n'}
 cache={(x['size'],x['character']):x['gid'] for x in a['glyphs']};assert set(cache)==needed
 atlases=[]
 for q in a['pages']:
  assert q['texture_index']==len(tx);tx.append((q['name'],*q['size']));atlases.append([page_mask(q),q['texture_index'],0,0,0])
 for r in a['glyphs']:
  assert len(gl)+10==r['gid']
  gr=struct.unpack('>I4f',bytes.fromhex(r['native_record']));gl.append(gr)
  if r['character']!=' ':
   page=next(q for q in a['pages'] if q['texture_index']==gr[0]);c=next(c for c in page['glyph_rois'] if c['gid']==r['gid']);assert c['record']==r['native_record'] and c['roi']==box(gr,*page['size'])
 assert sha(K.pack_fte(tx,gl))==a['target_fte_sha']
 return atlases,cache
def check():
 import yama_uret as y
 cat=y.catalog();idx=y.index();count=0
 for path,rows in idx.items():
  result=y.build_archive(path,rows,cat)
  if result is None:continue
  b,meta=result;assert b==(ROOT/path).read_bytes(),path;count+=1
 assert count==17
 print('GLIF GIRDI HATA 0 17 complete native ONE/PRS payloads; 34 I4 pages/2132 glyph records')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
