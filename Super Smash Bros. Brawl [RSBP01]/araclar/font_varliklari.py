"""Editable actual native I4 game and HOME RFNT glyph masks."""
from pathlib import Path
import json,hashlib,struct
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan(name):return json.loads((BASE/'plan.json').read_text(encoding='utf8'))['fonts'][name]
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];b=bytes(map(int,t[4:]));assert len(b)==w*h and any(b) and max(b)<=15;return b

def apply(source,prepared,name):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan(name);assert sha(source)==p['source_sha256'] and all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items());assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap}
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];assert gid not in a.cmap.values() and r['roi']==list(b.hucre(gid)) and r['mask']==f'{Path(name).stem}/U+{cp:04X}.pgm';pix=pgm(BASE/r['mask'],b.cw,b.ch);m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  b.matris_yaz(gid,[list(pix[i:i+b.cw]) for i in range(0,len(pix),b.cw)]);b.metrik_yaz(gid,tuple(m))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f;out=bytes(b.arc);verify(source,out,name);return out

def verify(source,output,name):
 from font_dogrula import parse,mask_slot
 p=plan(name);assert sha(source)==p['source_sha256'];a,ac,ag,am=parse(source);b,bc,bg,bm=parse(output);assert len(a)==p['source_blocks'] and len(b)==p['output_blocks']
 keys=('cw','ch','sheet_size','sheets','rows','cols','tw','th','ptr');assert dict(zip(keys,ag))=={k:p['source_geometry'][k] for k in keys} and dict(zip(keys,bg))=={k:p['output_geometry'][k] for k in keys}
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert all(cp not in ac for cp in target) and bc==ac|target and len(set(target.values()))==len(target) and not set(target.values())&set(ac.values());touched={}
 assert bm[:len(am)]==am
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];w,h,ss,sheets,rows,cols,tw,th,ptr=bg;page,slot=divmod(gid,rows*cols);assert r['roi']==[page,1+(slot%rows)*(w+1),1+(slot//rows)*(h+1)] and r['mask']==f'{Path(name).stem}/U+{cp:04X}.pgm';pix=pgm(BASE/r['mask'],w,h);got=[];assert bm[gid*3:gid*3+3]==struct.pack('>bBB',*r['metrics'])
  for offset,mask in mask_slot(bg,gid):
   got.append(output[offset]&15 if mask==15 else output[offset]>>4);o=offset-ptr;touched[o]=touched.get(o,0)|mask
  assert bytes(got)==pix
 oldtex=source[ag[-1]:ag[-1]+ag[2]*ag[3]];newtex=output[bg[-1]:bg[-1]+bg[2]*bg[3]];assert len(newtex)>=len(oldtex)
 for i,y in enumerate(newtex):
  x=oldtex[i] if i<len(oldtex) else 0;assert not (x^y)&~touched.get(i,0)
 return len(target)
