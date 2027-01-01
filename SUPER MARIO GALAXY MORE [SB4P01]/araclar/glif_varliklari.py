"""SB4P01 actual I4 MessageFont26 masks, six source-identical locale aliases."""
import argparse,csv,hashlib,io,json,re,sys
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];V=G/'varliklar/glifler'
sys.path.insert(0,str(G.parent/'araclar'))
import brfnt_tr as br
import dogrula_yama as iv
LANGS=('EuEnglish','EuFrench','EuGerman','EuItalian','EuSpanish','EuDutch')
NAME='MessageFont26.brfnt';TARGET=set(map(ord,'ğĞıİşŞ'))
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def protected(src):
 with (G/'ceviri/msbt_tr.csv').open(encoding='utf-8-sig',newline='') as f:
  chars={c for r in csv.DictReader(f) for c in re.sub(r'⟦MSBT:[0-9A-F]+⟧','',r['TR']) if c not in '\r\n'}
 return chars|{chr(c) for c in br.Font(src).cmap if 0xe000<=c<=0xf8ff}
def spec(src,dst):
 f=br.Font(src);t=br.Font(dst);o,og,os=iv.font(src);n,ng,ns=iv.font(dst)
 assert f.fmt==t.fmt==0 and (f.cw,f.ch)==(t.cw,t.ch) and len(src)==len(dst)
 assert set(n)-set(o)==TARGET and all(o[c]==n[c] for c in o.keys()&n.keys())
 gids={n[c] for c in TARGET};assert len(gids)==6
 old_gids=set(o.values());assert gids<=old_gids
 assert all(og(g)==ng(g) for g in old_gids-gids)
 assert all(c not in protected(src) for c in map(chr,set(o)-set(n)))
 im=Image.new('L',(6*f.cw+5,f.ch),0);items=[]
 for i,c in enumerate(sorted(TARGET)):
  gid=n[c];base=ord(br.TAM_KAYNAK[chr(c)]);bg=o[base];metric,raw=ng(gid);oldm,oldr=og(gid);bm,braster=og(bg)
  assert any(raw) and raw!=oldr
  x=i*(f.cw+1);mask=bytes(v*17 for v in raw);im.paste(Image.frombytes('L',(f.cw,f.ch),mask),(x,0))
  items.append(dict(codepoint=c,gid=gid,source_gid_aliases=sorted(k for k,v in o.items() if v==gid),target_gid_aliases=sorted(k for k,v in n.items() if v==gid),donor_metric=oldm.hex(),donor_mask_sha256=sha(bytes(oldr)),base_codepoint=base,base_gid=bg,base_metric=bm.hex(),base_mask_sha256=sha(bytes(braster)),target_metric=metric.hex(),native_cell=list(t.hucre(gid)),sheet_xywh=[x,0,f.cw,f.ch],working_mask_sha256=sha(mask)))
 return dict(source_font_sha256=sha(src),baseline_font_sha256=sha(dst),source_font_bytes=len(src),old_cmap_sha256=sha(json.dumps(sorted(o.items()),separators=(',',':')).encode()),new_cmap_sha256=sha(json.dumps(sorted(n.items()),separators=(',',':')).encode()),removed_source_cmap=[dict(codepoint=c,gid=o[c]) for c in sorted(set(o)-set(n))],unchanged_old_donor_excluded_gids=len(old_gids-gids),font_format='I4',sheet_size=list(im.size),png='MessageFont26_calisma.png',glyphs=items),im
def sources():
 for loc in LANGS:
  a=(iv.source/loc/'LayoutData/Font.arc').read_bytes();b=(iv.dest/loc/'LayoutData/Font.arc').read_bytes()
  sa,sm=iv.arc(a);sb,bm=iv.arc(b);assert sa.keys()==sb.keys() and sm==bm
  assert all(sa[k]==sb[k] for k in sa if k!=NAME)
  yield loc,a,b,sa[NAME],sb[NAME]
def export():
 refs=[];common=None;im=None
 for loc,a,b,src,dst in sources():
  gen,_=br.font_isle(src,protected(src));assert gen==dst
  m,img=spec(src,dst)
  if common is None:common=m;im=img
  else:assert m==common and img.tobytes()==im.tobytes()
  refs.append(dict(locale=loc,FST=f'LocalizeData/{loc}/LayoutData/Font.arc',archive_source_sha256=sha(a),baseline_archive_sha256=sha(b),member=NAME))
 common['identities']=refs;common['physical_glyphs']=36;common['unique_editable_cells']=6
 out={'glif_manifest.json':(json.dumps(common,ensure_ascii=False,indent=2)+'\n').encode('utf8'),common['png']:png(im)}
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==b for n,b in out.items()),'Existing glyph inputs differ; preserve user edits'
 for n,b in out.items():(V/n).write_bytes(b)
 print('GLIF EXPORT HATA 0 6 unique, 36 physical')
class Inputs:
 def __init__(self):
  self.m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));self.by={x['locale']:x for x in self.m['identities']};assert set(self.by)==set(LANGS)
  self.used=set();self.changed=0
 def apply(self,loc,archive,src,korunan):
  m=self.m;assert loc not in self.used and sha(archive)==self.by[loc]['archive_source_sha256'] and sha(src)==m['source_font_sha256'];self.used.add(loc)
  baseline,report=br.font_isle(src,korunan);assert sha(baseline)==m['baseline_font_sha256']
  expected,_=spec(src,baseline);assert all(m[k]==v for k,v in json.loads(json.dumps(expected)).items())
  p=V/m['png'];assert p.resolve().parent==V.resolve()
  with Image.open(p) as z:assert z.mode=='L' and list(z.size)==m['sheet_size'];im=z.copy()
  f=br.Font(baseline);cm,readglyph,_=iv.font(baseline);allowed={};cells=set()
  for c in m['glyphs']:
   gid=c['gid'];assert cm[c['codepoint']]==gid and readglyph(gid)[0].hex()==c['target_metric']
   x,y,w,h=c['sheet_xywh'];assert w==f.cw and h==f.ch
   raw=im.crop((x,y,x+w,y+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
   self.changed+=sha(raw)!=c['working_mask_sha256']
   sh,rx,ry=f.hucre(gid);assert [sh,rx,ry]==c['native_cell']
   for iy in range(h):
    for ix in range(w):
     assert (x+ix,y+iy) not in cells;cells.add((x+ix,y+iy))
     off,alt=f._adres(rx+ix,ry+iy,sh);shift=0 if alt else 4;mask=15<<shift
     assert not allowed.get(off,0)&mask;allowed[off]=allowed.get(off,0)|mask
     f.tex[off]=(f.tex[off]&~mask)|((raw[iy*w+ix]//17)<<shift)
  assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells),'edited outside glyph cells'
  f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc)
  assert len(out)==len(baseline) and all(not((a^b)&~allowed.get(i-f.ptr-f.off,0)) for i,(a,b) in enumerate(zip(baseline,out)))
  nc,ng,ns=iv.font(out);assert nc==cm
  for gid in set(cm.values())-{c['gid'] for c in m['glyphs']}:assert readglyph(gid)==ng(gid)
  for c in m['glyphs']:
   x,y,w,h=c['sheet_xywh'];metric,mask=ng(c['gid']);assert metric.hex()==c['target_metric'] and bytes(v*17 for v in mask)==im.crop((x,y,x+w,y+h)).tobytes()
  return out,report
 def finish(self):assert self.used==set(self.by)
def check():
 import yama_uret as y
 assets=Inputs()
 for loc,a,b,src,dst in sources():
  rebuilt,_=assets.apply(loc,a,src,protected(src));assert rebuilt==dst
  r=y.yaz0_ac(a) if a[:4]==b'Yaz0' else a
  out=y.rarc_yenile(r,{NAME:rebuilt});out=y.yaz0_sik(out) if a[:4]==b'Yaz0' else out
  assert out==b,loc
 assets.finish()
 print('GLIF GIRDI HATA 0: 36 physical, 6 unique I4 cells, 801 old non-donor glyphs each exact;',assets.changed,'edited physical cells')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
