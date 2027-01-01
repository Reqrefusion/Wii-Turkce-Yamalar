"""Editable native CI4 MTD appended glyph rectangles only; exact IA8 palette."""
from pathlib import Path
import argparse,json,struct,hashlib,io
from PIL import Image
import madworld_codec as C
ROOT=C.ROOT;ASSETS=ROOT/'varliklar/mtd_glyphs';MANIFEST=ASSETS/'font_plan.json';OUT=ROOT/'yama/riivolution/RZZP8P'
def sha(b):return hashlib.sha256(b).hexdigest()
def palette_raw(d,meta):
 tex,h,pal,off,p,o=meta;n,_,fmt,pp=struct.unpack_from('>HHII',d,tex+pal);assert (n,fmt)==(16,0);return d[tex+pp:tex+pp+32]
def palette_png(im,raw):
 colors=[v for i in range(16) for v in [raw[2*i+1]]*3];alpha=raw[::2];q=Image.frombytes('P',im.size,im.tobytes());q.putpalette(colors+[0]*(768-len(colors)));q.info['transparency']=alpha;f=io.BytesIO();q.save(f,format='PNG',optimize=True);return f.getvalue()
def read_png(data,size,raw):
 with Image.open(io.BytesIO(data)) as q:
  assert q.format=='PNG' and q.mode=='P' and q.size==tuple(size);p=q.getpalette();assert p[:48]==[v for i in range(16) for v in [raw[2*i+1]]*3] and bytes(q.info['transparency'])[:16]==raw[::2];v=q.tobytes();assert max(v)<=15;return Image.frombytes('L',q.size,v)
def patchfont(ms,mt,parts):
 if parts is None:return (OUT/mt.relative_to(C.SOURCE)).read_bytes() if (OUT/mt.relative_to(C.SOURCE)).exists() else mt.read_bytes()
 q=(OUT/ms.relative_to(C.SOURCE)).read_bytes();return next(q[a:z] for t,a,z in C.idpac(q) if t==b'MTD\0')
def bootstrap():
 from native_patch import read_csv
 from font_native import template_bank,expand
 rows=read_csv();bank=template_bank();plan={'version':1,'format':'GX CI4 indices; IA8 palette in PNG PLTE/tRNS', 'fonts':{}};files={}
 for name,ms,mt,db,fb,parts in C.packs():
  texts=[r['TR'] for r in rows if r['pack']==name and r['TR'] and r['TR']!=r['EN']]
  if not texts:continue
  new,chars,ss,_=expand(name,fb,texts,bank,generated=True);assert new==patchfont(ms,mt,parts)
  if new==fb:continue
  ro,mo,io,co,meta=C.mtd(fb);rn,mn,im,cn,nmeta=C.mtd(new);raw=palette_raw(fb,meta);assert raw==palette_raw(new,nmeta);w,h=io.size;W,H=im.size;assert w==W and H>h;cells=[]
  for gid in range(len(ro),len(rn)):
   _,g,box=cn[gid];assert box[1]>=h and g.getbbox();cells.append({'gid':gid,'style':ss[gid],'char':chars[gid],'roi':list(box),'uv_record_hex':new[12+20*gid:12+20*(gid+1)].hex(),'metric_record_hex':new[12+20*len(rn)+12+12*gid:12+20*len(rn)+12+12*(gid+1)].hex(),'baseline_indices_sha256':sha(g.tobytes())})
  crop=im.crop((0,h,W,H));filename=name+'.png';files[filename]=palette_png(crop,raw);assert read_png(files[filename],crop.size,raw).tobytes()==crop.tobytes();plan['fonts'][name]={'source_sha256':sha(fb),'baseline_mtd_sha256':sha(new),'source_size':[w,h],'output_size':[W,H],'source_glyph_count':len(ro),'source_indices_sha256':sha(io.tobytes()),'palette_hex':raw.hex(),'mask':filename,'mask_size':list(crop.size),'glyphs':cells}
 assert len(plan['fonts'])==20 and sum(len(f['glyphs']) for f in plan['fonts'].values())==478;return plan,files

def glyph_inputs(name,d,missing,manifest=None,read=None):
 manifest=manifest or json.loads(MANIFEST.read_text(encoding='utf8'));read=read or (lambda n:(ASSETS/n).read_bytes());assert manifest['version']==1;f=manifest['fonts'][name];assert f['source_sha256']==sha(d) and f['mask']==name+'.png';r,m,im,c,meta=C.mtd(d);raw=palette_raw(d,meta);assert raw.hex()==f['palette_hex'] and len(r)==f['source_glyph_count'] and list(im.size)==f['source_size'] and sha(im.tobytes())==f['source_indices_sha256'];assert [(g['style'],g['char']) for g in f['glyphs']]==list(missing)
 crop=read_png(read(f['mask']),f['mask_size'],raw);h=im.height;result={};seen=set()
 for g in f['glyphs']:
  st,ch=g['style'],g['char'];x,y,X,Y=g['roi'];assert y>=h and 0<=x<X<=crop.width and Y-h<=crop.height;assert not any((a,b) in seen for b in range(y-h,Y-h) for a in range(x,X));seen.update((a,b) for b in range(y-h,Y-h) for a in range(x,X));q=crop.crop((x,y-h,X,Y-h));assert q.getbbox();gid,z,a,b=struct.unpack('>HH2f',bytes.fromhex(g['metric_record_hex']));assert gid==g['gid'] and z==0;result[st,ch]=(q,(a,b))
 assert all(not crop.getpixel((x,y)) or (x,y) in seen for y in range(crop.height) for x in range(crop.width));return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args()
 if a.bootstrap:
  assert not MANIFEST.exists(),'editable plan already exists';plan,files=bootstrap();ASSETS.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():(ASSETS/n).write_bytes(b)
  MANIFEST.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 from native_patch import prepare
 result,stats=prepare();assert stats['fonts']==20 and stats['glyphs']==478 and all((OUT/rel).read_bytes()==b for rel,b in result.items());print('MTD masks HATA 0:',stats['fonts'],'native atlases,',stats['glyphs'],'glyph cells,',len(result),'existing text/font payloads exact')
if __name__=='__main__':main()
