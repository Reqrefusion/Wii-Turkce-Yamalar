"""MotoGP MENU.MIX: 42 actual native RGBA8 glyph crops, no original atlas copies."""
from pathlib import Path
import argparse,struct,hashlib,json,io
from PIL import Image
import font_native as F
from format import ROOT,S,archive
ASSETS=ROOT/'varliklar/menu_font';MANIFEST=ASSETS/'font_plan.json';CURRENT=ROOT/'yama/riivolution/RQ8E08/files/MENU.MIX'
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(g):return bytes(v for row in g for p in row for v in p)
def png(g):
 h=len(g);w=len(g[0]);im=Image.frombytes('RGBA',(w,h),bytes(v for row in g for a,r,g,b in row for v in (r,g,b,a)));out=io.BytesIO();im.save(out,format='PNG',optimize=True);return out.getvalue()
def decode(data,size):
 with Image.open(io.BytesIO(data)) as im:
  assert im.format=='PNG' and im.mode=='RGBA' and im.size==tuple(size);w,h=im.size;g=[]
  for y in range(h):
   row=[]
   for x in range(w):r,g0,b,a=im.getpixel((x,y));row.append((a,r,g0,b))
   g.append(row)
 return g

def bootstrap(original,new):
 items=archive(original);patched=archive(new);expected=F.patch_fonts(items,generated=True);plan={'version':1,'format':'GX RGBA8 split-plane; PNG RGBA keeps zero-alpha RGB', 'source_mix_sha256':sha(original),'baseline_mix_sha256':sha(new),'faces':{}};files={}
 for i in F.FONT_IDS:
  m,t=items[i][2],items[i+2][2];M,T=patched[i][2],patched[i+2][2];assert (M,T)==(expected[i],expected[i+2]);rows=F.metrics(m);r=F.metrics(M);w,h=F.dimensions(t);gs=[]
  for c in F.NEW:
   x,y,X,Y=r[ord(c)];donor=F.BASE[c];box=rows[ord(donor)];g=F.glyph(T,w,(x,y,X,Y));n=f'{i:02d}/{ord(c):04x}.png';files[n]=png(g);assert decode(files[n],[X-x,Y-y])==g
   gs.append({'char':c,'donor':donor,'source_roi':list(box),'target_roi':[x,y,X,Y],'size':[X-x,Y-y],'source_crop_sha256':sha(raw(F.glyph(t,w,box))),'source_blank_roi_sha256':sha(raw(F.glyph(t,w,(x,y,X,Y)))),'baseline_crop_sha256':sha(raw(g)),'mask':n})
  plan['faces'][str(i)]={'metric_id':i,'atlas_id':i+2,'source_metric_sha256':sha(m),'source_texture_sha256':sha(t),'baseline_metric_sha256':sha(M),'baseline_texture_sha256':sha(T),'texture_size':[w,h],'glyphs':gs}
 assert len(plan['faces'])==7 and len(files)==42;return plan,files

def load_face(i,met,tex,manifest=None,read=None):
 manifest=manifest or json.loads(MANIFEST.read_text(encoding='utf8'));read=read or (lambda n:(ASSETS/n).read_bytes());assert manifest['version']==1;f=manifest['faces'][str(i)];assert f['source_metric_sha256']==sha(met) and f['source_texture_sha256']==sha(tex) and f['metric_id']==i and f['atlas_id']==i+2;w,h=F.dimensions(tex);rows=F.metrics(met);assert f['texture_size']==[w,h] and [g['char'] for g in f['glyphs']]==list(F.NEW);out={}
 for q in f['glyphs']:
  c=q['char'];d=F.BASE[c];b=rows[ord(d)];x,y,X,Y=q['target_roi'];assert q['donor']==d and list(b)==q['source_roi'] and q['mask']==f'{i:02d}/{ord(c):04x}.png' and q['size']==[X-x,Y-y];assert sha(raw(F.glyph(tex,w,b)))==q['source_crop_sha256'] and sha(raw(F.glyph(tex,w,(x,y,X,Y))))==q['source_blank_roi_sha256'];out[c]=(decode(read(q['mask']),q['size']),q['target_roi'])
 return out

def verify_face_masks(i,met,tex,newmet,newtex):
 # No generated mask or font renderer; explicit RGBA8 tile-plane pixel check.
 f=json.loads(MANIFEST.read_text(encoding='utf8'))['faces'][str(i)];assert sha(met)==f['source_metric_sha256'] and sha(tex)==f['source_texture_sha256'];w,h=F.dimensions(tex);r=F.metrics(newmet)
 for q in f['glyphs']:
  c=q['char'];x,y,X,Y=q['target_roi'];assert list(r[ord(c)])==q['target_roi']
  with Image.open(ASSETS/q['mask']) as im:
   assert im.format=='PNG' and im.mode=='RGBA' and im.size==(X-x,Y-y)
   for yy in range(y,Y):
    for xx in range(x,X):
     o=108+((yy//4)*(w//4)+xx//4)*64+2*((yy%4)*4+(xx%4));a,r0=newtex[o:o+2];g,b=newtex[o+32:o+34];assert im.getpixel((xx-x,yy-y))==(r0,g,b,a)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=S);ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args();src=(a.source/'files/MENU.MIX').read_bytes();q=CURRENT.read_bytes()
 if a.bootstrap:
  assert not MANIFEST.exists(),'editable source exists';plan,files=bootstrap(src,q);ASSETS.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():p=ASSETS/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  MANIFEST.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 items=archive(src);patched=archive(q);out=F.patch_fonts(items);assert all(patched[i][2]==v for i,v in out.items());assert F.verify_fonts(items,patched)==84
 print('MENU editable masks HATA 0: 7 native faces/14 payloads, 42 editable glyphs, 42 pre-existing accented glyphs; byte exact')
if __name__=='__main__':main()
