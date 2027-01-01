"""Native editable Turkish RFNT cells, no original texture atlas."""
from pathlib import Path
import hashlib,json,struct
from font_dogrula import RawFont
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()

def plan(name):return json.loads((BASE/'plan.json').read_text(encoding='utf8'))['fonts'][name]
def pgm(path,w,h):
 t=' '.join(s.split('#',1)[0] for s in path.read_text(encoding='ascii').splitlines()).split()
 assert t[:4]==['P2',str(w),str(h),'15'];v=bytes(map(int,t[4:]));assert len(v)==w*h and any(v) and max(v)<=15;return v
def pixels(p,r,f):
 cp=r['codepoint'];k=Path(r['planes'][next(iter(r['planes']))]['path']).parent
 assert k.name in ('HOME','Arare','CommonEB','CommonEBFixed','CommonEBOL','CommonEBOLFixed','Skip','SkipOutline','StaffCredits')
 def read(plane):
  m=r['planes'][plane]; path=f'{k}/U+{cp:04X}_{plane}.pgm'.replace('\\','/');assert m['path']==path
  return pgm(BASE/path,f.cw,f.ch)
 if f.fmt==0:
  assert set(r['planes'])=={'I4'};return read('I4')
 assert f.fmt==2 and set(r['planes'])=={'hi','lo'}
 return bytes((a<<4)|b for a,b in zip(read('hi'),read('lo')))
def geom(f):return {k:getattr(f,k) for k in ['cw','ch','fmt','rows','cols','tw','th','ptr','sheet_size','sheets','first','last']}
def slot(f,gid):
 sheet,r=divmod(gid,f.per)
 return [sheet,1+(r%f.rows)*(f.cw+1),1+(r//f.rows)*(f.ch+1)]
def addresses(f,gid):
 sheet,x0,y0=slot(f,gid)
 off=f.ptr+sheet*f.sheet_size
 for y in range(y0,y0+f.ch):
  for x in range(x0,x0+f.cw):
   if f.fmt==0:yield off+((y//8)*(f.tw//8)+x//8)*32+(y%8)*4+(x%8)//2,15 if x%2 else 240
   else:
    assert f.fmt==2;yield off+((y//4)*(f.tw//8)+x//8)*32+(y%4)*8+x%8,255
def verify(source,output,name):
 p=plan(name);a,b=RawFont(source),RawFont(output)
 assert sha(source)==p['source_sha256'] and geom(a)==p['source_geometry'] and geom(b)==p['output_geometry']
 assert len(a.blocks)==p['source_blocks'] and len(b.blocks)==p['output_blocks']
 target={r['codepoint']:r['gid'] for r in p['glyphs']}
 assert not target.keys()&a.cmap.keys() and b.cmap==a.cmap|target and len(set(target.values()))==len(target)
 touched={}
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];assert r['roi']==slot(b,gid)
  assert sorted(r['source_aliases'])==sorted(c for c,v in a.cmap.items() if v==gid)
  assert r['source_metrics']==(list(a.metric(gid)) if gid<=a.last else None)
  assert b.metric(gid)==tuple(r['metrics']) and b.pixels(gid)==pixels(p,r,b)
  for o,m in addresses(b,gid):touched[o-b.ptr]=touched.get(o-b.ptr,0)|m
 assert a.first==b.first
 for gid in range(a.first,a.last+1):
  if gid not in target.values():assert b.metric(gid)==a.metric(gid)
 assert set(range(a.last+1,b.last+1))<=set(target.values())
 aa=source[a.ptr:a.ptr+a.sheet_size*a.sheets];bb=output[b.ptr:b.ptr+b.sheet_size*b.sheets];assert len(aa)==len(bb)
 for i,(x,y) in enumerate(zip(aa,bb)):assert not (x^y)&~touched.get(i,0)
 return len(target)
def apply(source,prepared,name):
 p=plan(name);b=RawFont(prepared);out=bytearray(prepared)
 for r in p['glyphs']:
  gid=r['gid'];m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  struct.pack_into('>bBB',out,b.cwdh+16+3*(gid-b.first),*m)
  for (o,mask),v in zip(addresses(b,gid),pixels(p,r,b)):
   out[o]=(out[o]&~mask)|(v<<4 if mask==240 else v)
 result=bytes(out);verify(source,result,name);return result
