"""Independent source/donor native equality and exact unaffected data proof."""
import csv,collections,hashlib
from PIL import Image,ImageChops
import stpl

def verify(root,base,patch,unpack,tex):
 with (root/'ceviri/raster.csv').open(encoding='utf-8-sig',newline='') as f:donors={(r['bank'],int(r['texture'])):r for r in csv.DictReader(f)}
 with (root/'ceviri/regional_alias.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 by=collections.defaultdict(list);text=collections.defaultdict(list);seen=set();cache={}
 for r in rows:
  key=(r['bank'],int(r['texture']));assert key not in seen;seen.add(key);by[r['bank']].append(r)
 with (root/'ceviri/regional_text.csv').open(encoding='utf-8-sig',newline='') as f:new_rows=list(csv.DictReader(f))
 for r in new_rows:
  key=(r['bank'],int(r['texture']));assert key not in seen;seen.add(key);text[r['bank']].append(r)
 def read(p):
  if p not in cache:
   data=unpack(p.read_bytes());cache[p]=(data,tex(data))
  return cache[p]
 for bank in sorted(set(by)|set(text)):
  rs=by[bank]
  assert bank.startswith(('grp_noaeng/','textures_l10n/noaeng/'));src,se=read(base/bank);out,oe=read(patch/bank);assert se==oe and len(src)==len(out);mask=bytearray(out)
  for r in rs:
   k=int(r['texture']);j=int(r['donor_texture']);d=r['donor_bank'];rr=donors[d,j];assert rr['original_sha256']==r['source_sha256'] and rr['TR'];a,b=read(base/d);q,t=read(patch/d);assert b==t
   x,y=se[k],b[j];assert x[:3]==y[:3] and x[2]==14 and x[4]==y[4]
   old=src[x[3]:x[3]+x[4]];donor=a[y[3]:y[3]+y[4]];new=out[x[3]:x[3]+x[4]];expected=q[y[3]:y[3]+y[4]]
   assert old==donor and hashlib.sha256(old).hexdigest()==r['source_sha256'] and new==expected and new!=old
   mask[x[3]:x[3]+x[4]]=old
  for r in text[bank]:
   k=int(r["texture"]);w,h,fmt,off,size=se[k];assert fmt==14 and r["EN"] and r["TR"] and hashlib.sha256(src[off:off+size]).hexdigest()==r["original_sha256"] and out[off:off+size]!=src[off:off+size]
   assert (w,h,fmt)==tuple(int(r[k]) for k in ('width','height','format'))
   q=stpl.decode(src,(k,w,h,fmt,off,size));opaque=q.getchannel('A').getextrema()==(255,255);box=q.getbbox()
   if opaque:box=ImageChops.difference(q.convert('RGB'),Image.new('RGB',(w,h))).getbbox()
   assert box==tuple(int(r[k]) for k in ('source_x0','source_y0','source_x1','source_y1')) and r['style']==('opaque_black' if opaque else 'transparent')
   x0,y0,x1,y1=(int(r[k]) for k in ('render_x0','render_y0','render_x1','render_y1'));assert 0<=x0<x1<=w and 0<=y0<y1<=h
   from native_work import image
   im,_=image('regional',dict(r));assert stpl.cmpr_encode(im)==out[off:off+size]
   mask[off:off+size]=src[off:off+size]
  assert bytes(mask)==src
 print('REGIONAL HATA 0',len(rows),'exact donor textures;',len(new_rows),'new source-hash label rasters;',len(set(by)|set(text)),'STPL banks; all other bytes exact')
 return {'paths':{'/'+x for x in set(by)|set(text)},'labels':len(rows)+len(new_rows)}
