"""Editable native I4 glyph masks for the four source-proven RNPE69 fonts."""
import hashlib,json,struct,math
from pathlib import Path
from PIL import Image
import font_uret as f
from ceviri_cikar import B,DEFAULT,zdir
ROOT=B/'varliklar/font_native';PLAN=ROOT/'plan.json'
DEFS={'menu':(0xa9a00,0xaae78,0x4c500+0x11780,256,256,1),'fx':(0xaae80,0xac2f8,0x4c500+0x1bb80,512,256,2),'title':(0xac300,0xad778,0x4c500+0x1780,512,256,1),'body':(0xa780,0xbd78,0x780+0x1a00,256,256,1)}
def sha(d):return hashlib.sha256(d).hexdigest()
def read_sources(src):
 import yama_uret as y
 idx=zdir(src)
 bun=y.read_asset(src,idx,y.BUN);boot=y.read_asset(src,idx,y.BOOT)
 return {'menu':bun,'fx':bun,'title':bun,'body':boot}
def raw_region(a,rect):
 x,y,w,h=rect;return bytes(a.get(x+i,y+j)for j in range(h)for i in range(w))
def native_roi(r,scale):
 x,y=struct.unpack_from('>2H',r,4);w,h=r[2:4]
 return (x//scale,y//scale,math.ceil((x+w)/scale)-x//scale,math.ceil((y+h)/scale)-y//scale)
def name_of(chunk):
 n=chunk[8:chunk.index(0,8)].decode('ascii');assert n.startswith('font_nfs_')
 return n[9:]
def donor_records(cp,g):
 ch=chr(cp);base={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}[ch]
 extras={'Ğ':'ÅA','ğ':'åa','İ':'Z','ı':'','Ş':'ÇC','ş':'çc'}[ch]
 return [g[ord(c)].hex()for c in base+extras]
def source_obj(chunk,a,scale):
 name=name_of(chunk);q=chunk[520:];s,e,g=f.glyphs(q);footer=struct.unpack_from('>I',q,48)[0]
 assert (a.w,a.h,scale)==DEFS[name][3:]
 return name,q,s,e,g,footer
def source_info(chunk,a,scale):
 name,q,s,e,g,footer=source_obj(chunk,a,scale)
 return {'name':name,'source_chunk_sha256':sha(chunk),'source_fnt_sha256':sha(q),'source_atlas_sha256':sha(a.b),'source_records_sha256':sha(q[s:e]),'source_kerning_sha256':sha(q[e:footer]),'source_footer_sha256':sha(q[footer:]),'width':a.w,'height':a.h,'scale':scale,'background':a.bg}
def export(src):
 bundles=read_sources(src);ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();descs=[]
 for name,raw in bundles.items():
  a,b,t,w,h,scale=DEFS[name];chunk=raw[a:b];old=f.Atlas(raw[t:t+w*h//2],w,h);work=f.Atlas(bytes(old.b),w,h)
  out,placements=f._synthesize_font_chunk(chunk,work,scale);desc=source_info(chunk,old,scale);_,_,g=f.glyphs(chunk[520:]);_,_,new=f.glyphs(out[520:])
  im=Image.new('L',(sum(p[3]for p in placements),max(p[4]for p in placements)),old.bg*17);sx=0;cells=[]
  for cp,x,y,ww,hh in placements:
   rect=(x,y,ww,hh);assert native_roi(new[cp],scale)==rect
   roi=raw_region(work,rect)
   for j in range(hh):
    for i in range(ww):im.putpixel((sx+i,j),roi[j*ww+i]*17)
   cells.append({'codepoint':cp,'rect':list(rect),'strip_x':sx,'native_record_hex':new[cp].hex(),'donor_records_hex':donor_records(cp,g),'source_roi_sha256':sha(raw_region(old,rect)),'baseline_roi_sha256':sha(roi)})
   sx+=ww
  desc.update({'png':name+'.png','source_bundle_sha256':sha(raw),'cells':cells,'baseline_chunk_sha256':sha(out),'baseline_atlas_sha256':sha(work.b)})
  im.save(ROOT/desc['png']);descs.append(desc)
 PLAN.write_text(json.dumps({'version':1,'source_zdir_sha256':sha((src/'ZDIR.BIN').read_bytes()),'fonts':descs},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def load(chunk,a,scale):
 info=source_info(chunk,a,scale);p=next(x for x in json.loads(PLAN.read_text(encoding='utf-8'))['fonts']if x['name']==info['name'])
 assert all(p[k]==v for k,v in info.items())
 name,q,s,e,g,footer=source_obj(chunk,a,scale)
 im=Image.open(ROOT/p['png']);assert im.mode=='L' and im.size==(sum(c['rect'][2]for c in p['cells']),max(c['rect'][3]for c in p['cells']))
 oldpix=set()
 for r in g.values():
  x,y,w,h=native_roi(r,scale);oldpix.update((i,j)for i in range(x,x+w)for j in range(y,y+h))
 expected=[cp for cp in map(ord,f.NEEDED)if cp not in g];assert [c['codepoint']for c in p['cells']]==expected
 rects=[];new={};values=[];used=set();sx=0
 for c in p['cells']:
  cp=c['codepoint'];rect=tuple(c['rect']);x,y,w,h=rect;record=bytes.fromhex(c['native_record_hex']);assert int.from_bytes(record[:2],'big')==cp and native_roi(record,scale)==rect
  assert c['donor_records_hex']==donor_records(cp,g) and c['strip_x']==sx
  area={(i,j)for i in range(x,x+w)for j in range(y,y+h)}
  assert not area&(oldpix|used) and all(0<=i<a.w and 0<=j<a.h for i,j in area);used.update(area)
  assert sha(raw_region(a,rect))==c['source_roi_sha256']
  patch=bytes(im.getpixel((sx+i,j))for j in range(h)for i in range(w));assert all(x%17==0 for x in patch)
  assert any(x!=a.bg*17 for x in patch)
  assert all(im.getpixel((i,j))==a.bg*17 for i in range(sx,sx+w)for j in range(h,im.height));sx+=w
  rects.append((cp,*rect));new[cp]=record;values.append(bytes(x//17 for x in patch))
 return p,(name,q,s,e,g,footer),rects,new,values
def apply(chunk,a,scale):
 p,(_,q,s,e,g,footer),rects,extra,values=load(chunk,a,scale)
 for (_,x,y,w,h),raw in zip(rects,values):
  for j in range(h):
   for i in range(w):a.put(x+i,y+j,raw[j*w+i])
 new={**g,**extra};delta=f.round_up(16*len(extra),128)
 head=bytearray(q[:s]);struct.pack_into('>H',head,10,len(new));struct.pack_into('>I',head,24,e+16*len(extra));struct.pack_into('>I',head,48,footer+delta)
 head.extend(b''.join(new[k]for k in sorted(new)));head.extend(q[e:footer]);head.extend(bytes(delta-16*len(extra)));head.extend(q[footer:])
 out=chunk[:4]+struct.pack('<I',len(chunk)-8+delta)+chunk[8:520]+head
 assert len(out)==len(chunk)+delta and f.glyphs(out[520:])[2]==dict(sorted(new.items()))
 return out,rects
def verify_saved(chunk,new_chunk,source,dst,w,h,scale):
 a=f.Atlas(source,w,h);b=f.Atlas(dst,w,h);p,(_,q,s,e,old,footer),rects,extra,values=load(chunk,a,scale)
 no,ne,new=f.glyphs(new_chunk[520:]);assert new==dict(sorted({**old,**extra}.items()))
 for (_,x,y,ww,hh),raw in zip(rects,values):assert raw_region(b,(x,y,ww,hh))==raw
 return len(extra)
def check(src):
 bundles=read_sources(src);plan=json.loads(PLAN.read_text(encoding='utf-8'));assert plan['source_zdir_sha256']==sha((src/'ZDIR.BIN').read_bytes())
 total=0
 for name,raw in bundles.items():
  a,b,t,w,h,scale=DEFS[name];chunk=raw[a:b];old=f.Atlas(raw[t:t+w*h//2],w,h);work=f.Atlas(bytes(old.b),w,h)
  oldout,oldrect=f._synthesize_font_chunk(chunk,work,scale);newout,newrect=apply(chunk,old,scale);p=next(x for x in plan['fonts']if x['name']==name)
  assert (oldout,oldrect,work.b)==(newout,newrect,old.b) and sha(raw)==p['source_bundle_sha256']
  assert (sha(newout),sha(old.b))==(p['baseline_chunk_sha256'],p['baseline_atlas_sha256'])
  assert [sha(raw_region(old,tuple(c['rect'])))for c in p['cells']]==[c['baseline_roi_sha256']for c in p['cells']]
  total+=len(newrect)
 assert total==21
 print('FONT WORK HATA 0: 4 source fonts, 21 glyph records, exact baseline bitmap and metrics')
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=DEFAULT);m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=ap.parse_args()
 if args.export:export(args.source)
 else:check(args.source)
