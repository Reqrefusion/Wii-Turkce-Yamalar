"""Editable actual Just Dance 2014 native I4 glyphs and independent RFNT proof."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];data=bytes(map(int,t[4:]));assert len(data)==w*h and any(data) and max(data)<=15;return data

def apply(source,prepared,used):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan();assert sha(source)==p['source_sha256'] and all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items());assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap}
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];assert r['roi']==list(b.hucre(gid)) and r['alias_codepoints']==[c for c,v in sorted(a.cmap.items()) if v==gid] and not set(r['alias_codepoints'])&used
  assert r['mask']==f'U+{cp:04X}.pgm';pixels=pgm(BASE/r['mask'],b.cw,b.ch);m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  b.matris_yaz(gid,[list(pixels[i:i+b.cw]) for i in range(0,len(pixels),b.cw)]);b.metrik_yaz(gid,tuple(m))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f;out=bytes(b.arc);verify(source,out,used);return out

def read(b):
 assert b[:4]==b'RFNT' and struct.unpack_from('>I',b,8)[0]==len(b);pos,declared=struct.unpack_from('>HH',b,12);blocks={}
 while pos<len(b):
  n=struct.unpack_from('>I',b,pos+4)[0];assert n>=8 and pos+n<=len(b);blocks[pos]=(b[pos:pos+4],n);pos+=n
 assert pos==len(b) and declared==len(blocks);finf=next(k for k,v in blocks.items() if v[0]==b'FINF');t=next(k for k,v in blocks.items() if v[0]==b'TGLP');w=next(k for k,v in blocks.items() if v[0]==b'CWDH')
 g={'cw':b[t+8],'ch':b[t+9],'sheet_size':struct.unpack_from('>I',b,t+12)[0]};g.update(dict(zip(('sheets','fmt','rows','cols','tw','th','ptr'),struct.unpack_from('>6HI',b,t+16))));lo,hi=struct.unpack_from('>HH',b,w+8);metrics={gid:struct.unpack_from('>bBB',b,w+16+(gid-lo)*3) for gid in range(lo,hi+1)};assert g['fmt']==0
 cmaps={k for k,v in blocks.items() if v[0]==b'CMAP'};seen=set();cmap={};off=struct.unpack_from('>I',b,finf+24)[0]-8
 while off>=0:
  assert off in cmaps and off not in seen;seen.add(off);n=blocks[off][1];a,z,kind=struct.unpack_from('>HHH',b,off+8)
  if kind==0:pairs=[(c,struct.unpack_from('>H',b,off+20)[0]+c-a) for c in range(a,z+1)]
  elif kind==1:
   assert 20+2*(z-a+1)<=n;pairs=[(c,struct.unpack_from('>H',b,off+20+2*(c-a))[0]) for c in range(a,z+1)]
  else:raise ValueError(kind)
  for cp,gid in pairs:
   if gid!=65535:assert gid in metrics and cp not in cmap;cmap[cp]=gid
  nxt=struct.unpack_from('>I',b,off+16)[0];off=nxt-8 if nxt else -1
 assert seen==cmaps
 return g,metrics,cmap,declared,len(blocks),blocks

def verify(source,output,used):
 p=plan();assert sha(source)==p['source_sha256'];a,am,ac,ad,an,ab=read(source);b,bm,bc,bd,bn,bb=read(output);assert a==p['source_geometry'] and b==p['output_geometry'];assert ad==an==p['source_header_blocks'] and bd==bn==p['output_header_blocks']==p['output_physical_blocks']
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert len(target)==6 and not set(target)&ac.keys() and bc==ac|target;tg=set(target.values());touched=set()
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];sheet,slot=divmod(gid,b['rows']*b['cols']);x0=1+(slot%b['rows'])*(b['cw']+1);y0=1+(slot//b['rows'])*(b['ch']+1);assert r['roi']==[sheet,x0,y0] and r['alias_codepoints']==[c for c,v in sorted(ac.items()) if v==gid] and not set(r['alias_codepoints'])&used
  assert r['mask']==f'U+{cp:04X}.pgm';data=pgm(BASE/r['mask'],b['cw'],b['ch']);got=[];assert bm[gid]==tuple(r['metrics'])
  for y in range(y0,y0+b['ch']):
   for x in range(x0,x0+b['cw']):
    at=sheet*b['sheet_size']+((y//8)*(b['tw']//8)+x//8)*32+(y%8)*4+(x%8)//2;touched.add((at,x%2));v=output[b['ptr']+at];got.append(v&15 if x%2 else v>>4)
  assert bytes(got)==data
 assert all(bm[gid]==v for gid,v in am.items() if gid not in tg)
 old=source[a['ptr']:a['ptr']+a['sheets']*a['sheet_size']];new=output[b['ptr']:b['ptr']+b['sheets']*b['sheet_size']];assert len(old)==len(new)
 for i,(x,y) in enumerate(zip(old,new)):
  if x>>4!=y>>4:assert (i,0) in touched
  if x&15!=y&15:assert (i,1) in touched
 print('FONT VARLIK HATA 0: six I4 masks; source metrics and atlas outside six ROIs exact; RFNT header and physical blocks both six')
