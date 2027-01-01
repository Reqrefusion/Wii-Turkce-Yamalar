"""Use the checked-in editable masks for native SAVX5G bitmap glyph packing."""
import argparse,csv,hashlib,json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'varliklar/glifler'
def sha(b):return hashlib.sha256(b).hexdigest()
class AssetReader:
 def __init__(self,folder=ASSETS):
  self.folder=Path(folder);manifest=json.loads((self.folder/'glif_manifest.json').read_text(encoding='utf8'))
  assert manifest['total']==408
  self.by={x['source']:x for x in manifest['files']}
  assert len(self.by)==len(manifest['files']) and sum(len(x['glyphs']) for x in self.by.values())==408
  self.used=set()
 def for_file(self,rel,source):
  if rel not in self.by:return None
  assert rel not in self.used;self.used.add(rel)
  return GlyphFile(self.by[rel],source,self.folder)
 def finish(self):
  assert self.used==set(self.by),'unused glyph input file'
class GlyphFile:
 def __init__(self,m,source,folder):
  assert sha(source)==m['source_sha256'],m['source']
  self.meta=m;self.pos=0;self.pending=None;self.changed=0
  f=folder/m['working_png'];assert f.resolve().parent==folder.resolve()
  with Image.open(f) as im:
   assert im.mode=='RGBA' and im.format=='PNG'
   self.img=im.copy()
  # Every declared editable cell is disjoint, rectangular, and native dimensions fixed.
  w,h=self.img.size;self.cells=bytearray(w*h);maxx=maxy=0
  for v in m['glyphs']:
   x,y,cw,ch=v['sheet_xywh'];assert cw>0 and ch>0 and x>=0 and y>=0 and x+cw<=w and y+ch<=h
   assert (cw,ch)==tuple(v['target_record'][4:6])
   maxx=max(maxx,x+cw);maxy=max(maxy,y+ch)
   for ay in range(y,y+ch):
    for ax in range(x,x+cw):
     j=ay*w+ax;assert not self.cells[j],'overlapping cells';self.cells[j]=1
  assert w==512 and maxy==h
  for i,p in enumerate(self.img.getdata()):
   if not self.cells[i]:assert p==(0,0,0,0),'edited outside glyph cell'
 def mask(self,c,rows,tex,img,r):
  v=self.meta['glyphs'][self.pos];assert self.pending is None and v['codepoint']==ord(c)
  by={x[1]:x for x in rows};base={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}[c]
  src=by[ord(base)];assert tuple(v['source_base_record'])==src
  sample=tex[src[0]].sample(src);assert sha(bytes(i for row in sample for px in row for i in px))==v['source_template_sha']
  if c in 'şŞ':assert tuple(v['source_cedilla_record'])==by[ord('ç' if c=='ş' else 'Ç')]
  x,y,w,h=v['sheet_xywh'];assert len(img)==h and len(img[0])==w
  rgba=list(self.img.crop((x,y,x+w,y+h)).getdata())
  assert all(a%17==0 for _,_,_,a in rgba) and any(a>=34 for _,_,_,a in rgba)
  if sha(bytes(z for px in rgba for z in px))!=v['working_rgba_sha256']:self.changed+=1
  self.pending=tuple(v['target_record'])
  return [[(rr,gg,bb,aa//17) for rr,gg,bb,aa in rgba[j*w:(j+1)*w]] for j in range(h)]
 def record(self,r):
  assert self.pending==tuple(r),'native glyph metrics changed'
  self.pending=None;self.pos+=1
 def finish(self):
  assert self.pending is None and self.pos==len(self.meta['glyphs'])
def check():
 import ui_uret as u
 import ui_dogrula as independent
 from collections import Counter
 manifest=json.loads((ROOT/'ceviri/ui-source-sha.json').read_text(encoding='utf8'))
 with (ROOT/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='') as f:mp={r['EN']:r['TR'] for r in csv.DictReader(f) if r['scope']=='TR'}
 assets=AssetReader();count=edited=0
 for rel,h in manifest.items():
  orig=(u.SRC/rel).read_bytes();assert sha(orig)==h
  a=assets.for_file(rel,orig);out,c,g=u.process(orig,mp,a)
  assert (a is not None)==bool(g)
  if a:a.finish();edited+=a.changed
  if out==orig:continue
  p=ROOT/'yama/riivolution/SAVX5G/files/Platform/Wii/SumoTool'/rel
  actual=p.read_bytes();assert actual==out,rel
  # Independent parser checks old native atlas planes and font records byte-exact.
  sc=independent.parse(orig);dc=independent.parse(actual)
  assert [x[0] for x in sc]==[x[0] for x in dc]
  oldtex={};newtex={}
  for (tag,q),(_,r) in zip(sc,dc):
   if tag==b'PTEX':
    oldtex=independent.textures(q);newtex=independent.textures(r)
    for k,(fmt,w,h,col,al) in oldtex.items():
     nf,nw,nh,ncol,nal=newtex[k];assert (fmt,w)==(nf,nw) and nh>=h and ncol.startswith(col) and nal.startswith(al)
     if nh>h:
      cells=bytearray(w*(nh-h))
      for z in a.meta['glyphs']:
       rr=z['target_record']
       if rr[0]!=k:continue
       gx,gy,gw,gh=rr[2:6];assert gy>=h and gx+gw<=w and gy+gh<=nh
       for yy in range(gy,gy+gh):
        for xx in range(gx,gx+gw):
         j=(yy-h)*w+xx;assert not cells[j];cells[j]=1
      for yy in range(h,nh):
       for xx in range(w):
        if not cells[(yy-h)*w+xx]:assert independent.alpha(nal,w,xx,yy)==0,'nontransparent atlas exterior'
   elif tag==b'FONT':
    old=independent.fonts(q);new=independent.fonts(r)
    assert old.keys()==new.keys()
    for k,gg in old.items():
     nn=new[k];assert all(nn[cp]==v for cp,v in gg.items())
     count+=len(set(nn)-set(gg))
   elif tag!=b'TEXT':assert q==r
 assets.finish();assert count==408
 print('GLIF GIRDI HATA 0:',count,'glyphs,',edited,'edited working cells, existing exterior and native metrics exact')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true',required=True);ap.parse_args();check()
