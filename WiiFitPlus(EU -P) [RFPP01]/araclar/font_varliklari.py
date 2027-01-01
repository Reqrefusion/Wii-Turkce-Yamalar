"""Editable native I4 and IA4 glyph planes for Wii Fit Plus."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan(name):return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))['fonts'][name]
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];b=bytes(map(int,t[4:]));assert len(b)==w*h and max(b)<=15 and any(b);return b

def masks(name,r,w,h,fmt):
 cp=r['codepoint'];labels=('i4',) if fmt==0 else ('high','low');paths=[f'{Path(name).stem}/U+{cp:04X}-{label}.pgm' for label in labels];assert paths==r['masks'];return [pgm(BASE/path,w,h) for path in paths]

def apply(source,prepared,name,used):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan(name);assert sha(source)==p['source_sha256'];assert all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items())
 assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap};assert p['removed_source_mappings']==[[cp,gid] for cp,gid in sorted(a.cmap.items()) if cp not in b.cmap]
 for r in p['glyphs']:
  gid=r['gid'];assert r['roi']==list(b.hucre(gid)) and r['alias_codepoints']==[c for c,v in sorted(a.cmap.items()) if v==gid];assert all(chr(c) not in used for c in r['alias_codepoints']) and all(chr(c) not in used for c,gid in p['removed_source_mappings'])
  planes=masks(name,r,b.cw,b.ch,b.fmt);metric=r['metrics'];assert len(metric)==3 and -128<=metric[0]<=127 and 0<metric[1]<=b.cw and 0<metric[2]<=255
  ft.write_planes(b,gid,[[list(data[i:i+b.cw]) for i in range(0,len(data),b.cw)] for data in planes]);b.metrik_yaz(gid,tuple(metric))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f;out=bytes(b.arc);verify(source,out,name,used);return out

def geometry(raw):
 n=struct.unpack_from('>H',raw,14)[0];pos=struct.unpack_from('>H',raw,12)[0];widths={};g={}
 for _ in range(n):
  tag=raw[pos:pos+4];sz=struct.unpack_from('>I',raw,pos+4)[0]
  if tag==b'TGLP':
   g['cw'],g['ch']=raw[pos+8:pos+10];g['sheet_size']=struct.unpack_from('>I',raw,pos+12)[0];g.update(dict(zip(('sheets','fmt','rows','cols','tw','th','ptr'),struct.unpack_from('>6HI',raw,pos+16))))
  if tag==b'CWDH':
   lo,hi=struct.unpack_from('>HH',raw,pos+8)
   for gid in range(lo,hi+1):widths[gid]=raw[pos+16+(gid-lo)*3:pos+19+(gid-lo)*3]
  pos+=sz
 assert pos==len(raw);return g,widths

def verify(source,output,name,used):
 from font_dogrula import font
 old,og=font(source);new,ng=font(output);p=plan(name);assert sha(source)==p['source_sha256'];a,aw=geometry(source);b,bw=geometry(output);assert a==p['source_geometry'] and b==p['output_geometry'] and struct.unpack_from('>H',source,14)[0]==p['source_blocks'] and struct.unpack_from('>H',output,14)[0]==p['output_blocks']
 removed={cp:gid for cp,gid in p['removed_source_mappings']};targets={r['codepoint']:r['gid'] for r in p['glyphs']};assert all(cp not in old for cp in targets) and all(old[cp]==gid and chr(cp) not in used for cp,gid in removed.items());assert new==({cp:gid for cp,gid in old.items() if cp not in removed}|targets)
 tg=set(targets.values());assert len(tg)==len(targets);touched=set()
 for r in p['glyphs']:
  gid=r['gid'];sheet,slot=divmod(gid,b['rows']*b['cols']);x0=1+(slot%b['rows'])*(b['cw']+1);y0=1+(slot//b['rows'])*(b['ch']+1);assert r['roi']==[sheet,x0,y0] and r['alias_codepoints']==[c for c,v in sorted(old.items()) if v==gid] and all(chr(c) not in used for c in r['alias_codepoints'])
  planes=masks(name,r,b['cw'],b['ch'],b['fmt']);expected=planes[0] if b['fmt']==0 else bytes((h<<4)|l for h,l in zip(*planes));m,pix=ng(gid);assert pix==expected and m==struct.pack('>bBB',*r['metrics'])
  for y in range(y0,y0+b['ch']):
   for x in range(x0,x0+b['cw']):
    if b['fmt']==0:at=sheet*b['sheet_size']+((y//8)*(b['tw']//8)+x//8)*32+(y%8)*4+(x%8)//2;touched.add((at,x%2))
    else:assert b['fmt']==2;at=sheet*b['sheet_size']+((y//4)*(b['tw']//8)+x//8)*32+(y%4)*8+x%8;touched.add((at,0));touched.add((at,1))
 assert all(bw[gid]==v for gid,v in aw.items() if gid not in tg)
 oldtex=source[a['ptr']:a['ptr']+a['sheets']*a['sheet_size']];newtex=output[b['ptr']:b['ptr']+b['sheets']*b['sheet_size']];assert len(newtex)>=len(oldtex)
 for i,y in enumerate(newtex):
  x=oldtex[i] if i<len(oldtex) else 0
  if x>>4!=y>>4:assert (i,0) in touched
  if x&15!=y&15:assert (i,1) in touched
 return len(targets)
