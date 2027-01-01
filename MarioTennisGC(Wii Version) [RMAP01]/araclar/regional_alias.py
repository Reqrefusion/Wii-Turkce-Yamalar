"""Copy only source-identical translated CMPR records to US-English native banks."""
import csv,collections
import xml.etree.ElementTree as ET
import stpl
from PIL import Image,ImageChops
CSV=stpl.ROOT/'ceviri/regional_alias.csv'
TEXT_CSV=stpl.ROOT/'ceviri/regional_text.csv'
def read_rows():
 with CSV.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def build_aliases(render_func=None,verify_previous=False):
 if render_func is None:
  from yama_uret import render as render_func
 donor_rows={(r['bank'],int(r['texture'])):r for r in csv.DictReader((stpl.ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig',newline=''))};by=collections.defaultdict(list)
 for r in read_rows():by[r['bank']].append(r)
 texts=collections.defaultdict(list)
 with TEXT_CSV.open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):texts[r['bank']].append(r)
 cache={}
 def read(path):
  if path not in cache:
   raw=stpl.decompress(path.read_bytes());cache[path]=(raw,stpl.entries(raw))
  return cache[path]
 for bank in sorted(set(by)|set(texts)):
  rows=by[bank]
  assert bank.startswith(('grp_noaeng/','textures_l10n/noaeng/'))
  src,entries=read(stpl.SOURCE/bank);out=bytearray(src);seen=set()
  for r in rows:
   k=int(r['texture']);j=int(r['donor_texture']);donor=r['donor_bank'];assert k not in seen;seen.add(k)
   rr=donor_rows[donor,j];assert rr['TR'] and rr['original_sha256']==r['source_sha256']
   old,oe=read(stpl.SOURCE/donor);translated,te=read(stpl.PATCH/donor);assert oe==te
   x,y=entries[k],oe[j];assert x[1:4]==y[1:4] and x[3]==14 and x[5]==y[5]
   a=src[x[4]:x[4]+x[5]];b=old[y[4]:y[4]+y[5]];q=translated[y[4]:y[4]+y[5]]
   assert a==b and stpl.sha(a)==r['source_sha256'] and q!=a
   out[x[4]:x[4]+x[5]]=q
  for r in texts[bank]:
   k=int(r['texture']);assert k not in seen;seen.add(k);info=entries[k];_,w,h,fmt,off,size=info;assert fmt==14 and stpl.sha(src[off:off+size])==r['original_sha256']
   source=stpl.decode(src,info);opaque=source.getchannel('A').getextrema()==(255,255);box=source.getbbox()
   if opaque:
    assert all(source.getpixel(pt)==(0,0,0,255) for pt in ((0,0),(0,h-1),(w-1,0),(w-1,h-1)))
    box=ImageChops.difference(source.convert('RGB'),Image.new('RGB',(w,h))).getbbox()
   proof=tuple(int(r[k]) for k in ('source_x0','source_y0','source_x1','source_y1'));renderbox=tuple(int(r[k]) for k in ('render_x0','render_y0','render_x1','render_y1'))
   assert (w,h,fmt)==tuple(int(r[k]) for k in ('width','height','format')) and box==proof and r['style']==('opaque_black' if opaque else 'transparent')
   x0,y0,x1,y1=renderbox;assert 0<=x0<x1<=w and 0<=y0<y1<=h and r['TR']
   from native_work import image
   overlay,_=image('regional',dict(r),lambda:(render_func(r['TR'],w,h,renderbox,opaque),{}));encoded=stpl.cmpr_encode(overlay);assert len(encoded)==size and encoded!=src[off:off+size];out[off:off+size]=encoded
  p=stpl.PATCH/bank;p.parent.mkdir(parents=True,exist_ok=True)
  if verify_previous and p.exists():
   old=stpl.decompress(p.read_bytes());assert len(old)==len(out);mask=bytearray(out)
   for r in texts[bank]:
    info=entries[int(r['texture'])];off,size=info[4:6];mask[off:off+size]=old[off:off+size]
   assert bytes(mask)==old,'existing regional bytes unexpectedly changed'
  data=stpl.compress(bytes(out));assert stpl.decompress(data)==bytes(out)
  if not p.exists() or p.read_bytes()!=data:p.write_bytes(data)
 print('regional',sum(map(len,by.values())),'source-identical labels',sum(map(len,texts.values())),'new text rasters',len(set(by)|set(texts)),'banks')
 return set(by)|set(texts)
def add_to_existing_xml():
 banks=build_aliases(verify_previous=True);p=stpl.ROOT/'yama/riivolution/RMAP01.xml';tree=ET.parse(p);patch=tree.find('.//patch[@id="turkce"]');assert patch is not None
 # The real file-bearing patch is the root-level patch, not the choice reference.
 patch=tree.getroot().find('./patch');assert patch is not None
 existing={x.attrib['disc'] for x in patch.findall('file')}
 for bank in sorted(banks):
  if '/'+bank not in existing:ET.SubElement(patch,'file',{'disc':'/'+bank,'external':'RMAP01/files/'+bank})
 patch[:]=sorted(patch,key=lambda x:x.attrib['disc']);ET.indent(tree.getroot());tree.write(p,encoding='utf-8',xml_declaration=True)
if __name__=='__main__':add_to_existing_xml()
