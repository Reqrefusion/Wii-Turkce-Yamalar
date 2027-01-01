"""Editable native I4 and IA4 glyphs, deduplicated by exact source RFNT SHA."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan(name,source):
 p=json.loads((BASE/'plan.json').read_text(encoding='utf-8'))['fonts'][name+':'+sha(source)];assert p['name']==name and p['source_sha256']==sha(source);return p

def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];b=bytes(map(int,t[4:]));assert len(b)==w*h and max(b)<=15 and any(b);return b

def masks(name,source,r,w,h,fmt):
 cp=r['codepoint'];labels=('i4',) if fmt==0 else ('high','low');paths=[f'{Path(name).stem}-{sha(source)[:16]}/U+{cp:04X}-{label}.pgm' for label in labels];assert paths==r['masks'];return [pgm(BASE/path,w,h) for path in paths]

def apply(source,prepared,name):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan(name,source);assert all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items())
 assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap}
 for r in p['glyphs']:
  gid=r['gid'];assert gid not in a.cmap.values() and r['roi']==list(b.hucre(gid));planes=masks(name,source,r,b.cw,b.ch,b.fmt);metric=r['metrics'];assert len(metric)==3 and -128<=metric[0]<=127 and 0<metric[1]<=b.cw and 0<metric[2]<=255
  ft.write_planes(b,gid,[[list(data[i:i+b.cw]) for i in range(0,len(data),b.cw)] for data in planes]);b.metrik_yaz(gid,tuple(metric))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f;out=bytes(b.arc);verify(source,out,name);return out

def verify(source,output,name):
 from font_dogrula import RawFont
 a,b=RawFont(source),RawFont(output);p=plan(name,source);assert all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items());assert len(a.blocks)==p['source_block_count'] and len(b.blocks)==p['output_block_count']
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert all(cp not in a.cmap for cp in target) and b.cmap==a.cmap|target;tg=set(target.values());assert len(tg)==len(target) and not tg&set(a.cmap.values());touched=set()
 for r in p['glyphs']:
  gid=r['gid'];sheet,slot=divmod(gid,b.per);x0=1+(slot%b.rows)*(b.cw+1);y0=1+(slot//b.rows)*(b.ch+1);assert r['roi']==[sheet,x0,y0]
  planes=masks(name,source,r,b.cw,b.ch,b.fmt);expected=planes[0] if b.fmt==0 else bytes((h<<4)|l for h,l in zip(*planes));assert b.pixels(gid)==expected and b.metric(gid)==tuple(r['metrics'])
  for y in range(y0,y0+b.ch):
   for x in range(x0,x0+b.cw):
    if b.fmt==0:at=sheet*b.sheet_size+((y//8)*(b.tw//8)+x//8)*32+(y%8)*4+(x%8)//2;touched.add((at,x%2))
    else:assert b.fmt==2;at=sheet*b.sheet_size+((y//4)*(b.tw//8)+x//8)*32+(y%4)*8+x%8;touched.add((at,0));touched.add((at,1))
 assert all(a.metric(gid)==b.metric(gid) for gid in range(a.first,a.last+1))
 oldtex=source[a.ptr:a.ptr+a.sheets*a.sheet_size];newtex=output[b.ptr:b.ptr+b.sheets*b.sheet_size];assert len(newtex)>=len(oldtex)
 for i,y in enumerate(newtex):
  x=oldtex[i] if i<len(oldtex) else 0
  if x>>4!=y>>4:assert (i,0) in touched
  if x&15!=y&15:assert (i,1) in touched
 return len(target)
