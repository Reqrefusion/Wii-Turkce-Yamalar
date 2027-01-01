"""Editable actual Turkish packed-C4 font planes; no source atlas contained in assets."""
from pathlib import Path
from functools import lru_cache
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
@lru_cache(None)
def plans():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))['pairs']
def key(f,t):return sha(f)+':'+sha(t)
def pgm(path,w,h,mx):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),str(mx)]
 b=bytes(map(int,t[4:]));assert len(b)==w*h and any(b) and max(b)<=mx;return b

def apply(f,t,F,T,todo):
 import font_native as fn
 plan=plans().get(key(f,t))
 if plan is None:return F,T # World source pair not proven against published compact output.
 p,fmt,rows,tail,aid,W,H=fn.parse(f,t);P,FMT,nrows,TAIL,AID,NW,NH=fn.parse(F,T)
 assert (fmt,W,H,NH,hex(aid))==(plan['format'],plan['width'],plan['source_height'],plan['output_height'],plan['atlas_id'])
 old={r[0]:r for r in rows};new={r[0]:list(r) for r in nrows};assert set(todo)=={r['codepoint'] for r in plan['glyphs']}
 texture=bytearray(T);mx=1 if fmt==2 else (15 if fmt==1 else 3)
 for r in plan['glyphs']:
  cp=r['codepoint'];row=new[cp];assert r['donor_codepoint']==ord(todo[cp][0]) and r['source_target_row']==(list(old[cp]) if cp in old else None)
  x,y,X,Y=r['roi'];assert (x,y,X,Y)==fn.bounds(row,W,NH) and r['metrics'][0]==0 and r['metrics'][5]==Y-y
  metric=r['metrics'];assert len(metric)==9 and all(isinstance(v,int) and 0<=v<=255 for v in metric)
  row[5:]=metric
  data=pgm(BASE/r['mask'],X-x,Y-y,mx)
  for iy in range(Y-y):
   for ix in range(X-x):
    xx=x+ix; yy=y+iy; q=52+((yy//8)*(W//8)+xx//8)*32+(yy%8)*4+(xx%8)//2; v=data[iy*(X-x)+ix]
    texture[q]=(texture[q]&240)|v if xx%2 else (texture[q]&15)|(v<<4)
 out=bytearray(F[:P]);out+=b''.join(struct.pack('>H4f9B',*new[k]) for k in sorted(new));out+=TAIL
 verify(f,t,bytes(out),bytes(texture));return bytes(out),bytes(texture)

def verify(f,t,F,T,required=False):
 # Independent source native FONT parser, direct packed C4 pixels and exact appended strip.
 plan=plans().get(key(f,t))
 if plan is None:
  assert not required,'compact native font asset pair not present'
  return 0
 def parse(a,b):
  assert a[:4]==b'FONT' and b[:4]==b'\0\0\0\4';version=int.from_bytes(a[4:8],'big');end=a.index(0,34);width={4:4,5:8}[version];aid=int.from_bytes(a[end+1:end+1+width],'big');start=end+1+width+8
  fmt,n=struct.unpack_from('>II',a,start-8);rows=[struct.unpack_from('>H4f9B',a,start+i*27) for i in range(n)];assert [r[0] for r in rows]==sorted({r[0] for r in rows});trail=a[start+27*n:];k=struct.unpack_from('>I',trail)[0];tail=trail[:4+k*8];assert trail[len(tail):]==b'\xff'*(len(trail)-len(tail))
  W,H=struct.unpack_from('>HH',b,4);assert W%8==H%8==0 and len(b)>=52+W*H//2
  return start,fmt,{r[0]:r for r in rows},tail,aid,W,H
 def bounds(r,W,H):return tuple(round(v*n) for v,n in zip(r[1:5],(W,H,W,H)))
 o,fmt,a,tail,aid,W,H=parse(f,t);n,nfmt,b,ntail,naid,NW,NH=parse(F,T)
 assert (o,fmt,aid,W,tail)==(n,nfmt,naid,NW,ntail) and (fmt,W,H,NH,hex(aid))==(plan['format'],plan['width'],plan['source_height'],plan['output_height'],plan['atlas_id'])
 assert f[:o-4]==F[:n-4] and t[:6]==T[:6] and t[8:52+W*H//2]==T[8:52+W*H//2]
 target={r['codepoint']:r for r in plan['glyphs']};assert set(b)==set(a)|set(target)
 for cp,r in a.items():
  if cp not in target:assert r[5:]==b[cp][5:] and bounds(r,W,H)==bounds(b[cp],W,NH)
 # Exact reconstruction of the entire appended C4 strip, including zero gutters.
 strip=bytearray(W*(NH-H)//2);touched=set();mx=1 if fmt==2 else (15 if fmt==1 else 3)
 for cp,r in target.items():
  z=b[cp];x,y,X,Y=r['roi'];assert y>=H and (x,y,X,Y)==bounds(z,W,NH) and list(z[5:])==r['metrics'] and z[5]==0
  assert r['source_target_row']==(list(a[cp]) if cp in a else None);data=pgm(BASE/r['mask'],X-x,Y-y,mx)
  for iy in range(Y-y):
   for ix in range(X-x):
    xx=x+ix;yy=y+iy-H;assert (xx,yy) not in touched;touched.add((xx,yy));off=((yy//8)*(W//8)+xx//8)*32+(yy%8)*4+(xx%8)//2;v=data[iy*(X-x)+ix]
    strip[off]|=v if xx%2 else v<<4
 assert T[52+W*H//2:52+W*NH//2]==strip
 return len(target)
