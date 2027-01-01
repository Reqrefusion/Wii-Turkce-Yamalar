"""Editable, source-grounded glyph rasters and native metrics (408 SAVX5G glyphs)."""
import argparse,csv,hashlib,io,json
from pathlib import Path
from PIL import Image
import ui_uret as u
ROOT=Path(__file__).resolve().parents[1]
V=ROOT/'varliklar/glifler'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(img):
 p=io.BytesIO();img.save(p,format='PNG',compress_level=9);return p.getvalue()
def build():
 manifest=json.loads((ROOT/'ceviri/ui-source-sha.json').read_text(encoding='utf8'))
 with (ROOT/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='') as f:mp={r['EN']:r['TR'] for r in csv.DictReader(f) if r['scope']=='TR'}
 output={};meta=[];total=0
 original_add=u.Tex.add;original_glyph=u.glyph
 for rel,h in manifest.items():
  raw=(u.SRC/rel).read_bytes();assert sha(raw)==h
  p=ROOT/'yama/riivolution/SAVX5G/files/Platform/Wii/SumoTool'/rel
  if not p.exists():continue
  captures=[];context={}
  def glyph(c,rows,tex):
   by={r[1]:r for r in rows};base={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}[c]
   context.clear();context.update(codepoint=ord(c),source_base_record=by[ord(base)],source_template_sha=sha(bytes(i for row in tex[by[ord(base)][0]].sample(by[ord(base)]) for px in row for i in px)))
   if c in 'şŞ':
    s=by[ord('ç' if c=='ş' else 'Ç')];context['source_cedilla_record']=s
   return original_glyph(c,rows,tex)
  def add(self,img,r):
   nr=original_add(self,img,r);captures.append((dict(context),nr,img));return nr
  try:
   u.Tex.add=add;u.glyph=glyph;out,_,ng=u.process(raw,mp)
  finally:u.Tex.add=original_add;u.glyph=original_glyph
  assert out==p.read_bytes() and ng==len(captures),rel
  if not captures:continue
  total+=len(captures)
  W=512;x=y=maxh=0;layout=[]
  for ce,nr,pix in captures:
   w=len(pix[0]);h=len(pix);assert w+2<W
   if x+w>W:x=0;y+=maxh+1;maxh=0
   layout.append((x,y,w,h));x+=w+1;maxh=max(maxh,h)
  img=Image.new('RGBA',(W,y+maxh),(0,0,0,0));patchimg=Image.new('RGBA',img.size,(0,0,0,0))
  pc=list(u.chunks(out));tex= u.tex_read(next(q for tag,q,_ in pc if tag==b'PTEX'))[1]
  for (ce,nr,pix),(x,y,w,h) in zip(captures,layout):
   raster=[(r,g,b,a*17) for row in pix for r,g,b,a in row]
   patch=[(r,g,b,a*17) for row in tex[nr[0]].sample(nr) for r,g,b,a in row]
   for target,d in ((img,raster),(patchimg,patch)):
    z=Image.new('RGBA',(w,h));z.putdata(d);target.paste(z,(x,y))
    assert list(target.crop((x,y,x+w,y+h)).getdata())==d
   ce.update(target_record=nr,sheet_xywh=(x,y,w,h),working_rgba_sha256=sha(bytes(v for px in raster for v in px)),native_rgba_sha256=sha(bytes(v for px in patch for v in px)))
  key=rel.replace('/','__').removesuffix('.dat');work=key+'_calisma.png';native=key+'_native.png'
  output[work]=png(img);output[native]=png(patchimg)
  meta.append(dict(source=rel,source_sha256=sha(raw),patch_sha256=sha(out),working_png=work,native_png=native,glyphs=[c for c,_,_ in captures]))
 assert total==408
 output['glif_manifest.json']=(json.dumps(dict(alpha='Native 4-bit alpha represented losslessly as alpha*17; working raster before native quantization and decoded native raster after packing.',total=total,files=meta),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 return output
def main():
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 out=build()
 if a.export:
  # Do not erase a user's edited working cells or native proof snapshots.
  differing=[n for n,b in out.items() if (V/n).exists() and (V/n).read_bytes()!=b]
  if differing:raise SystemExit('Existing glyph assets differ; preserve edited working PNGs: '+', '.join(differing))
  V.mkdir(parents=True,exist_ok=True)
 for n,b in out.items():
  p=V/n
  if a.export:p.write_bytes(b)
  else:assert p.read_bytes()==b,n
 print('GLIF HATA 0: 408 native glyph masks and metrics',len(out),'files')
if __name__=='__main__':main()
