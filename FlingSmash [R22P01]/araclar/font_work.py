"""Editable Turkish glyph I4 masks, source-bound RFNA/RFNT mapping."""
import json,hashlib
from pathlib import Path
from PIL import Image
from dogrula import G,S,D,LANGS,cmap,rfna_donustur,brfnt_tr
F=G/'varliklar/fontlar'
TR='\u011e\u011f\u0130\u0131\u015e\u015f'
def sha(x):return hashlib.sha256(x).hexdigest()
def load():return json.loads((F/'glyph_plan.json').read_text(encoding='utf8'))
def pixels(f,gid):return bytes(v for row in f.matris(gid) for v in row)
def geometry(f):return [f.cw,f.ch,f.fmt,f.sheets,f.rows,f.cols,f.tw,f.th,f.sheet_size]
def meta(src,old,new):
 a,b=brfnt_tr.Font(old),brfnt_tr.Font(new);x,y=cmap(old),cmap(new)
 assert geometry(a)==geometry(b) and a.fmt==0
 added=set(y)-set(x);removed=set(x)-set(y);assert added==set(map(ord,TR)) and removed==set(range(0xe002,0xe008))
 assert len(x)==len(y) and all(y[k]==v for k,v in x.items() if k not in removed)
 assert not set(x.values())&{y[k] for k in added}
 oldgids=set(x.values());assert all(a.metrik(g)==b.metrik(g) and pixels(a,g)==pixels(b,g) for g in oldgids)
 # Compare every source atlas nibble, including unreferenced cells and border pixels.
 allowed={}
 records={}
 for i,c in enumerate(TR):
  gid=y[ord(c)];sheet,x0,y0=b.hucre(gid)
  base=brfnt_tr.TAM_KAYNAK[c];bgid=x[ord(base)]
  assert a.metrik(bgid)==b.metrik(gid)
  for yy in range(b.ch):
   for xx in range(b.cw):
    off,nib=b._adres(x0+xx,y0+yy,sheet);allowed[off]=allowed.get(off,0)|(0x0f if nib else 0xf0)
  records[c]={'gid':gid,'source_unmapped':True,'source_cell_sha':sha(pixels(a,gid)),'source_metric':list(a.metrik(gid)),
      'base':base,'base_gid':bgid,'base_pixel_sha':sha(pixels(a,bgid)),'metric':list(b.metrik(gid)),
      'native_cell':[sheet,x0,y0],'roi':[i*b.cw,0,(i+1)*b.cw,b.ch]}
 assert len(a.tex)==len(b.tex) and all((u^v)&~allowed.get(i,0)==0 for i,(u,v) in enumerate(zip(a.tex,b.tex)))
 return {'source_rfna_sha':sha(src),'decompressed_rfnt_sha':sha(old),'source_texture_sha':sha(a.tex),'geometry':geometry(a),'retired_lookup':{str(k):x[k] for k in sorted(removed)},'glyphs':records},b
def export():
 F.mkdir(parents=True,exist_ok=True);groups={};bind=[]
 for src in sorted(S.glob('font_*/en/*.brfna')):
  raw=src.read_bytes();old=rfna_donustur.rfna_to_rfnt(raw);rel=src.relative_to(S)
  new=(D/'files/event'/rel).read_bytes();key=sha(raw);bind.append({'source':rel.as_posix(),'source_sha':key,'copies':LANGS})
  p,b=meta(raw,old,new)
  if key in groups:
   assert groups[key]['baseline_rfnt_sha']==sha(new);continue
  im=Image.new('L',(b.cw*len(TR),b.ch))
  for c,r in p['glyphs'].items():
   g=Image.new('L',(b.cw,b.ch));g.putdata([v*17 for v in pixels(b,r['gid'])]);im.paste(g,(r['roi'][0],0))
  name=src.stem+'_tr.png';im.save(F/name);p.update({'png':name,'size':list(im.size),'baseline_rfnt_sha':sha(new),'baseline_render_sha':sha(im.tobytes())})
  groups[key]=p
 assert len(groups)==2 and len(bind)==6
 (F/'glyph_plan.json').write_text(json.dumps({'sources':groups,'bindings':bind},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('EXPORT 2 unique, 6 physical source fonts, 54 output copies')
def apply(src,old,new):
 p,b=meta(src,old,new);q=load()['sources'][sha(src)];assert all(q[k]==v for k,v in p.items())
 im=Image.open(F/q['png']);assert im.mode=='L' and list(im.size)==q['size']
 for c,r in q['glyphs'].items():
  crop=im.crop(r['roi']);values=list(crop.getdata());assert all(v%17==0 for v in values) and any(values)
  b.matris_yaz(r['gid'],[[values[y*b.cw+x]//17 for x in range(b.cw)] for y in range(b.ch)])
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex
 b.arc[b.off:b.off+b.font_boyutu]=b.f
 return bytes(b.arc)
def verify(src,old,new):
 assert apply(src,old,new)==new
if __name__=='__main__':
 export()
 for r in load()['bindings']:
  src=S/r['source'];raw=src.read_bytes();old=rfna_donustur.rfna_to_rfnt(raw);new=(D/'files/event'/r['source']).read_bytes();verify(raw,old,new)
 print('EDITABLE FONT HATA 0')
