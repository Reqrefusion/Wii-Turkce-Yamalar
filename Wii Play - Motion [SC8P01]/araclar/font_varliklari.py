"""Editable masks for existing Wii Play Motion Turkish RFNT glyphs."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan(name):return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))['fonts'][name]
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15']
 b=bytes(map(int,t[4:]));assert len(b)==w*h and max(b)<=15 and any(b);return b

def apply(source,prepared,name,used):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan(name);assert sha(source)==p['source_sha256']
 assert all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items())
 assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap}
 assert p['removed_source_mappings']==[[cp,gid] for cp,gid in sorted(a.cmap.items()) if cp not in b.cmap]
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];assert r['roi']==list(b.hucre(gid));assert r['alias_codepoints']==[c for c,v in sorted(a.cmap.items()) if v==gid]
  assert all(chr(c) not in used for c in r['alias_codepoints']) and all(chr(c) not in used for c,v in p['removed_source_mappings'])
  assert r['mask']==f'{Path(name).stem}/U+{cp:04X}.pgm'; data=pgm(BASE/r['mask'],b.cw,b.ch);metrics=r['metrics'];assert len(metrics)==3 and -128<=metrics[0]<=127 and 0<metrics[1]<=b.cw and 0<metrics[2]<=255
  b.matris_yaz(gid,[list(data[i:i+b.cw]) for i in range(0,len(data),b.cw)]);b.metrik_yaz(gid,tuple(metrics))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f
 out=bytes(b.arc);verify(source,out,name,used);return out

def geometry(raw):
 n=struct.unpack_from('>H',raw,14)[0];pos=struct.unpack_from('>H',raw,12)[0];widths={};g={}
 for _ in range(n):
  tag=raw[pos:pos+4];sz=struct.unpack_from('>I',raw,pos+4)[0]
  if tag==b'TGLP':
   g['cw'],g['ch']=raw[pos+8:pos+10];g['sheet_size']=struct.unpack_from('>I',raw,pos+12)[0]
   g.update(dict(zip(('sheets','fmt','rows','cols','tw','th','ptr'),struct.unpack_from('>6HI',raw,pos+16))))
  if tag==b'CWDH':
   lo,hi=struct.unpack_from('>HH',raw,pos+8)
   for gid in range(lo,hi+1):widths[gid]=raw[pos+16+(gid-lo)*3:pos+19+(gid-lo)*3]
  pos+=sz
 assert pos==len(raw);return g,widths

def verify(source,output,name,used):
 # Independent RFNT/CWDH/CMAP reader plus all texture nibble data.
 from font_dogrula import font
 old,og=font(source);new,ng=font(output);p=plan(name);assert sha(source)==p['source_sha256'];a,aw=geometry(source);b,bw=geometry(output);assert a==p['source_geometry'] and b==p['output_geometry'] and a['fmt']==b['fmt']==0
 removed={cp:gid for cp,gid in p['removed_source_mappings']};targets={r['codepoint']:r['gid'] for r in p['glyphs']};assert len(set(targets.values()))==len(targets)
 assert all(cp not in old for cp in targets) and all(old[cp]==gid and chr(cp) not in used for cp,gid in removed.items())
 assert new==({cp:gid for cp,gid in old.items() if cp not in removed}|targets)
 touched=set(); tg=set(targets.values())
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];sheet,slot=divmod(gid,b['rows']*b['cols']);x0=1+(slot%b['rows'])*(b['cw']+1);y0=1+(slot//b['rows'])*(b['ch']+1)
  assert r['roi']==[sheet,x0,y0]; assert r['alias_codepoints']==[c for c,v in sorted(old.items()) if v==gid] and all(chr(c) not in used for c in r['alias_codepoints'])
  pixels=pgm(BASE/r['mask'],b['cw'],b['ch']);m,pix=ng(gid);assert pix==pixels and m==struct.pack('>bBB',*r['metrics'])
  for y in range(y0,y0+b['ch']):
   for x in range(x0,x0+b['cw']):
    at=sheet*b['sheet_size']+((y//8)*(b['tw']//8)+x//8)*32+(y%8)*4+(x%8)//2;touched.add((at,x%2))
 assert all(bw[g]==v for g,v in aw.items() if g not in tg)
 oldtex=source[a['ptr']:a['ptr']+a['sheets']*a['sheet_size']];newtex=output[b['ptr']:b['ptr']+b['sheets']*b['sheet_size']]
 for i,y in enumerate(newtex):
  x=oldtex[i] if i<len(oldtex) else 0
  if x>>4!=y>>4:assert (i,0) in touched
  if x&15!=y&15:assert (i,1) in touched
 return len(targets)


def apply_archive(source,prepared,name,used):
 from font_dogrula import members
 import brfnt_tr
 a,b=members(source),members(prepared);assert a.keys()==b.keys() and all(a[k]==b[k] for k in a if k!='wbf1.brfnt')
 old,new=a['wbf1.brfnt'],b['wbf1.brfnt']; edited=apply(old,new,name,used)
 assert len(edited)==len(new)
 wrapper=brfnt_tr.Font(prepared);assert prepared[wrapper.off:wrapper.off+len(new)]==new
 return prepared[:wrapper.off]+edited+prepared[wrapper.off+len(new):]
