"""RWLP01 native-font editable glyph ROI input; exact source and alias verification."""
import argparse,hashlib,io,json,sys
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(G.parent/'araclar'))
import brfnt_tr as br
import bmg_gfac as B
import dogrula as iv
V=G/'varliklar/glifler'
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RWLP01/kaynak/DATA/files'
PATCH=G/'yama/riivolution/RWLP01/files'
RELS=('env/Common/Common/__PACK__.gfa','env/Common/Ending/__PACK__.gfa','env/Common/Movie/__PACK__.gfa')
TARGET=set(map(ord,'ğĞıİşŞ'))
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def members():
 for rel in RELS:
  old=B.gfa_oku(SRC/rel);new=B.gfa_oku(PATCH/rel);by={e['name']:e['data'] for e in new['entries']}
  for e in old['entries']:
   a=e['data']
   if a[:4]!=b'U\xaa8-':continue
   n=by[e['name']];nm=B.u8_members(n)
   for ad,(_,o,size) in B.u8_members(a).items():
    if not ad.endswith('.brfnt'):continue
    _,p,q=nm[ad];yield rel,e['name'],ad,a[o:o+size],n[p:p+q]
def spec(src,dst):
 old=br.Font(src);new=br.Font(dst);assert old.fmt==new.fmt and (old.cw,old.ch)==(new.cw,new.ch)
 cm,mt,glyph=iv.font(src);nc,nt,ng=iv.font(dst)
 assert all(nc[c]==gid for c,gid in cm.items()) and set(nc)-set(cm)==TARGET
 assert all(mt[gid]==nt[gid] and glyph(gid)==ng(gid) for gid in set(cm.values()))
 assert len({nc[c] for c in TARGET})==6 and not set(cm.values())&{nc[c] for c in TARGET}
 mode='L' if old.fmt==1 else 'LA';assert old.fmt in (1,3);cw,ch=old.cw,old.ch
 im=Image.new(mode,(cw*6+5,ch),0 if mode=='L' else (0,0))
 recs=[]
 for i,c in enumerate(sorted(TARGET)):
  gid=nc[c];base=ord(br.TAM_KAYNAK[chr(c)]);basegid=cm[base];raw=ng(gid);assert len(raw)==cw*ch*(1 if mode=='L' else 2)
  x=i*(cw+1);im.paste(Image.frombytes(mode,(cw,ch),raw),(x,0))
  recs.append(dict(codepoint=c,gid=gid,source_codepoint=base,source_gid=basegid,source_gid_aliases=sorted(k for k,v in cm.items() if v==basegid),source_metric=mt[basegid],source_native_sha256=sha(glyph(basegid)),target_metric=nt[gid],native_cell=list(new.hucre(gid)),sheet_xywh=[x,0,cw,ch],native_mask_sha256=sha(raw)))
 oldmap=sha(json.dumps(sorted(cm.items()),separators=(',',':')).encode())
 return dict(source_sha256=sha(src),baseline_font_sha256=sha(dst),source_mapping_sha256=oldmap,source_mapped_glyphs=len(set(cm.values())),format=old.fmt,mode=mode,size=list(im.size),glyphs=recs),im
def export():
 out={};groups={}
 for rel,archive,path,src,dst in members():
  generated,_=br.font_isle(src,set(map(chr,br.Font(src).cmap)));assert generated==dst
  key=sha(src);m,im=spec(src,dst);m['identities']=[dict(FST=rel,archive=archive,member=path)]
  if key in groups:
   x=groups[key];assert all(x[k]==v for k,v in m.items() if k!='identities' and k!='png');x['identities'].extend(m['identities'])
  else:
   name=archive.removesuffix('.arc')+'_calisma.png';m['png']=name;groups[key]=m;out[name]=png(im)
 assert len(groups)==3 and sum(len(x['identities']) for x in groups.values())==4
 out['glif_manifest.json']=(json.dumps(dict(version=1,physical_glyphs=24,unique_editable_cells=18,source_groups=list(groups.values())),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/k).exists() or (V/k).read_bytes()==v for k,v in out.items()),'Existing glyph assets differ; do not overwrite user edits'
 for k,v in out.items():(V/k).write_bytes(v)
 print('GLIF EXPORT 18 unique editable cells, 24 physical')
class Inputs:
 def __init__(self):
  m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));assert m['physical_glyphs']==24 and m['unique_editable_cells']==18
  self.by={(i['FST'],i['archive'],i['member']):g for g in m['source_groups'] for i in g['identities']};assert len(self.by)==4
  self.used=set();self.changed=0
 def apply(self,rel,archive,path,src,kul):
  key=(rel,archive,path);assert key in self.by and key not in self.used;self.used.add(key);m=self.by[key]
  assert sha(src)==m['source_sha256']
  baseline,report=br.font_isle(src,kul);assert sha(baseline)==m['baseline_font_sha256']
  expected,_=spec(src,baseline);assert all(m[k]==v for k,v in json.loads(json.dumps(expected)).items())
  p=V/m['png'];assert p.resolve().parent==V.resolve()
  with Image.open(p) as f:
   assert f.mode==m['mode'] and list(f.size)==m['size'];im=f.copy()
  f=br.Font(baseline);cm,mt,readglyph=iv.font(baseline);bpp=1 if m['mode']=='L' else 2
  allowed=set()
  img_cells=set()
  for c in m['glyphs']:
   gid=c['gid'];assert cm[c['codepoint']]==gid and list(mt[gid])==c['target_metric']
   x,y,w,h=c['sheet_xywh'];assert (w,h)==(f.cw,f.ch)
   for yy in range(y,y+h):
    for xx in range(x,x+w):
     assert (xx,yy) not in img_cells;img_cells.add((xx,yy))
   raw=im.crop((x,y,x+w,y+h)).tobytes();assert len(raw)==w*h*bpp and any(raw[::bpp] if bpp==1 else raw[1::2])
   self.changed+=sha(raw)!=c['native_mask_sha256']
   sh,xx,yy=f.hucre(gid);assert [sh,xx,yy]==c['native_cell']
   for iy in range(h):
    for ix in range(w):
     a=f._adres(xx+ix,yy+iy,sh)[0];z=(iy*w+ix)*bpp
     for q in range(a,a+bpp):assert q not in allowed;allowed.add(q)
     f.tex[a:a+bpp]=raw[z:z+bpp]
  zero=0 if bpp==1 else (0,0)
  assert all(im.getpixel((x,y))==zero for y in range(im.height) for x in range(im.width) if (x,y) not in img_cells),'edited outside editable cell'
  f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f
  out=bytes(f.arc);assert len(out)==len(baseline)
  # Exact baseline-independent full binary exterior check, not just mapped glyphs.
  assert all(a==b or i-f.ptr-f.off in allowed for i,(a,b) in enumerate(zip(baseline,out)))
  oc,om,og=iv.font(src);nc,nm,ng=iv.font(out)
  assert all(nc[k]==v for k,v in oc.items()) and all(om[v]==nm[v] and og(v)==ng(v) for v in set(oc.values()))
  for c in m['glyphs']:
   x,y,w,h=c['sheet_xywh'];assert ng(c['gid'])==im.crop((x,y,x+w,y+h)).tobytes() and list(nm[c['gid']])==c['target_metric']
  return out,report
 def finish(self):assert self.used==set(self.by)
def check():
 inputs=Inputs();oldcount=0
 for rel in RELS:
  gp=B.gfa_oku(SRC/rel);repl={}
  for e in gp['entries']:
   a=e['data'];rr={}
   if a[:4]!=b'U\xaa8-':continue
   for path,(_,o,n) in B.u8_members(a).items():
    if not path.endswith('.brfnt'):continue
    src=a[o:o+n];oldcount+=len(set(iv.font(src)[0].values()))
    rr[path],_=inputs.apply(rel,e['name'],path,src,set(map(chr,br.Font(src).cmap)))
   if rr:repl[e['name']]=B.u8_replace(a,rr)
  expected=B.gfa_yaz(gp,repl);assert expected==(PATCH/rel).read_bytes(),rel
 inputs.finish();assert oldcount==1932
 print('GLIF GIRDI HATA 0: 24 physical/18 unique editable, old 1932 native exact,',inputs.changed,'changed physical masks')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
