"""Fire Emblem native I4 editable Turkish glyph masks. Only generated glyphs."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b: hashlib.sha256(b).hexdigest()
def pgm(path,w,h):
 tokens=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split()
 assert tokens[:4]==['P2',str(w),str(h),'15'],path
 data=bytes(map(int,tokens[4:]));assert len(data)==w*h and max(data)<=15 and any(data),path
 return data

def records(raw,rel,geometry,original,spec):
 plan=json.loads((BASE/'plan.json').read_text(encoding='utf-8'));assert plan['schema']==1
 p=plan['fonts'][rel];assert sha(raw)==p['source_raw_sha256'] and p['geometry']==dict(zip(('texture_offset','width','height','page_size','source_pages'),geometry))
 assert [(r['unicode'],r['native_code'],r['source_donor']) for r in p['glyphs']]==spec
 oldpage=geometry[-1];w,h=geometry[1:3];occupied=set()
 for r in p['glyphs']:
  code=r['native_code'];assert r['source_native_record']==(list(original[code]) if code in original else None)
  page,x,y,gw,gh=r['roi'];assert page==oldpage and 0<gw<=255 and 0<gh<=255 and 0<=x<=w-gw and 0<=y<=h-gh
  points={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+gh)};assert not points&occupied;occupied|=points
  m=r['metrics'];assert len(m)==6 and all(-128<=v<=127 for v in m[:3]) and all(0<=v<=255 for v in m[3:])
  assert r['mask']==f"{Path(rel).stem}/U+{r['unicode']:04X}.pgm"
  pixels=pgm(BASE/r['mask'],gw,gh)
  yield (code,page,x,y,gw,gh,*m),pixels

def verify(source_raw,patched_raw,rel,source_cms=None):
 # Header/table decoded independently of producer and actual new page checked in its entirety.
 def parse(b):
  off=struct.unpack_from('>I',b,36)[0];w,h=struct.unpack_from('>HH',b,30);sz,n=struct.unpack_from('>II',b,20)
  assert struct.unpack_from('>H',b,34)[0]==48 and sz==w*h//2 and len(b)==off+n*sz
  gs={};pos=48
  while pos+16<=off:
   rec=struct.unpack_from('>4H2B3b3B',b,pos)
   if rec[0]==0:break
   assert rec[0] not in gs;gs[rec[0]]=rec;pos+=16
  assert b[pos:off]==bytes(off-pos) and list(gs)==sorted(gs) and max(gs)==struct.unpack_from('>H',b,4)[0]
  return off,w,h,sz,n,gs
 plan=json.loads((BASE/'plan.json').read_text(encoding='utf-8'))['fonts'][rel]
 oo,w,h,sz,n,old=parse(source_raw); no,nw,nh,ns,nn,new=parse(patched_raw)
 assert sha(source_raw)==plan['source_raw_sha256'] and (source_cms is None or sha(source_cms)==plan['source_cms_sha256'])
 assert plan['geometry']==dict(texture_offset=oo,width=w,height=h,page_size=sz,source_pages=n)
 assert (w,h,sz,n+1)==(nw,nh,ns,nn) and source_raw[oo:]==patched_raw[no:no+n*sz]
 expected=bytearray(sz);codes=set();occupied=set()
 for r in plan['glyphs']:
  code=r['native_code'];page,x,y,gw,gh=r['roi'];assert page==n and len(r['metrics'])==6
  assert new[code]==(code,page,x,y,gw,gh,*r['metrics']) and (list(old[code]) if code in old else None)==r['source_native_record']
  assert r['mask']==f"{Path(rel).stem}/U+{r['unicode']:04X}.pgm"
  mask=pgm(BASE/r['mask'],gw,gh);codes.add(code)
  for iy in range(gh):
   for ix in range(gw):
    px,py=x+ix,y+iy;assert 0<=px<w and 0<=py<h and (px,py) not in occupied;occupied.add((px,py));v=mask[iy*gw+ix];off=((py//8)*(w//8)+px//8)*32+(py%8)*4+(px%8)//2
    expected[off]|=v if px%2 else v<<4
 assert len(codes)==6 and {k:v for k,v in old.items() if k not in codes}=={k:v for k,v in new.items() if k not in codes}
 assert patched_raw[no+n*sz:]==expected
 # Original header bytes outside fields changed only for native expansion.
 head=bytearray(patched_raw[:48]);head[4:6]=source_raw[4:6];head[24:28]=source_raw[24:28];head[36:44]=source_raw[36:44];assert head==source_raw[:48]
 return len(codes)
