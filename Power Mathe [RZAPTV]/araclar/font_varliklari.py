"""Editable keyboard I4 glyphs and independent 24-block RFNT proof."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];b=bytes(map(int,t[4:]));assert len(b)==w*h and any(b) and max(b)<=15;return b

def apply(source,prepared,used):
 import brfnt_tr as ft
 a,b=ft.Font(source),ft.Font(prepared);p=plan();assert sha(source)==p['source_sha256'] and all(getattr(a,k)==v for k,v in p['source_geometry'].items()) and all(getattr(b,k)==v for k,v in p['output_geometry'].items());assert {r['codepoint']:r['gid'] for r in p['glyphs']}=={cp:gid for cp,gid in b.cmap.items() if cp not in a.cmap};assert p['removed_source_mappings']==[[cp,gid] for cp,gid in sorted(a.cmap.items()) if cp not in b.cmap] and all(chr(cp) not in used for cp,gid in p['removed_source_mappings'])
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];assert r['roi']==list(b.hucre(gid)) and r['alias_codepoints']==[c for c,v in sorted(a.cmap.items()) if v==gid] and all(chr(c) not in used for c in r['alias_codepoints']);assert r['mask']==f'U+{cp:04X}.pgm';pix=pgm(BASE/r['mask'],b.cw,b.ch);m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  b.matris_yaz(gid,[list(pix[i:i+b.cw]) for i in range(0,len(pix),b.cw)]);b.metrik_yaz(gid,tuple(m))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex;b.arc[b.off:b.off+b.font_boyutu]=b.f;out=bytes(b.arc);verify(source,out,used);return out

def read(raw):
 assert raw[:4]==b'RFNT' and struct.unpack_from('>I',raw,8)[0]==len(raw);pos,n=struct.unpack_from('>HH',raw,12);blocks={}
 while pos<len(raw):
  size=struct.unpack_from('>I',raw,pos+4)[0];assert size>=8 and pos+size<=len(raw);blocks[pos]=(raw[pos:pos+4],size);pos+=size
 assert pos==len(raw) and len(blocks)==n;finf=next(k for k,v in blocks.items() if v[0]==b'FINF');tg,cw,cm=[p-8 for p in struct.unpack_from('>3I',raw,finf+16)];assert [blocks[p][0] for p in (tg,cw,cm)]==[b'TGLP',b'CWDH',b'CMAP']
 g={'cw':raw[tg+8],'ch':raw[tg+9],'sheet_size':struct.unpack_from('>I',raw,tg+12)[0]};g.update(dict(zip(('sheets','fmt','rows','cols','tw','th','ptr'),struct.unpack_from('>6HI',raw,tg+16))));assert g['fmt']==0;lo,hi,nextw=struct.unpack_from('>HHI',raw,cw+8);assert lo==0 and nextw==0;metrics={gid:struct.unpack_from('>bBB',raw,cw+16+gid*3) for gid in range(hi+1)}
 seen=set();cmaps={k for k,v in blocks.items() if v[0]==b'CMAP'};cmap={};off=cm
 while off>=0:
  assert off in cmaps and off not in seen;seen.add(off);size=blocks[off][1];lo,hi,kind=struct.unpack_from('>HHH',raw,off+8)
  if kind==0:pairs=[(c,struct.unpack_from('>H',raw,off+20)[0]+c-lo) for c in range(lo,hi+1)]
  elif kind==1:
   assert 20+2*(hi-lo+1)<=size;pairs=[(c,struct.unpack_from('>H',raw,off+20+2*(c-lo))[0]) for c in range(lo,hi+1)]
  else:
   assert kind==2;m=struct.unpack_from('>H',raw,off+20)[0];assert 22+4*m<=size;pairs=[struct.unpack_from('>HH',raw,off+22+4*i) for i in range(m)];assert [c for c,gid in pairs]==sorted({c for c,gid in pairs}) and all(lo<=c<=hi for c,gid in pairs)
  for cp,gid in pairs:
   if gid==65535:continue
   assert gid in metrics and (cp not in cmap or cmap[cp]==gid);cmap[cp]=gid
  nxt=struct.unpack_from('>I',raw,off+16)[0];off=nxt-8 if nxt else -1
 assert seen==cmaps and nxt==0
 return g,metrics,cmap,n,blocks

def verify(source,output,used):
 p=plan();assert sha(source)==p['source_sha256'];a,am,ac,an,ab=read(source);b,bm,bc,bn,bb=read(output);assert a==p['source_geometry'] and b==p['output_geometry'] and an==p['source_header_blocks'] and bn==p['output_header_blocks'] and ab==bb
 removed={cp:gid for cp,gid in p['removed_source_mappings']};targets={r['codepoint']:r['gid'] for r in p['glyphs']};assert all(cp not in ac for cp in targets) and all(ac[cp]==gid and chr(cp) not in used for cp,gid in removed.items());assert bc==({cp:gid for cp,gid in ac.items() if cp not in removed}|targets);tg=set(targets.values());touched=set()
 for r in p['glyphs']:
  cp,gid=r['codepoint'],r['gid'];sheet,slot=divmod(gid,b['rows']*b['cols']);x0=1+(slot%b['rows'])*(b['cw']+1);y0=1+(slot//b['rows'])*(b['ch']+1);assert r['roi']==[sheet,x0,y0] and r['alias_codepoints']==[c for c,v in sorted(ac.items()) if v==gid] and all(chr(c) not in used for c in r['alias_codepoints']);assert r['mask']==f'U+{cp:04X}.pgm';pix=pgm(BASE/r['mask'],b['cw'],b['ch']);actual=[];assert bm[gid]==tuple(r['metrics'])
  for y in range(y0,y0+b['ch']):
   for x in range(x0,x0+b['cw']):
    at=sheet*b['sheet_size']+((y//8)*(b['tw']//8)+x//8)*32+(y%8)*4+(x%8)//2;touched.add((at,x%2));v=output[b['ptr']+at];actual.append(v&15 if x%2 else v>>4)
  assert bytes(actual)==pix
 assert all(bm[gid]==m for gid,m in am.items() if gid not in tg);old=source[a['ptr']:a['ptr']+a['sheets']*a['sheet_size']];new=output[b['ptr']:b['ptr']+b['sheets']*b['sheet_size']];assert len(old)==len(new)
 for i,(x,y) in enumerate(zip(old,new)):
  if x>>4!=y>>4:assert (i,0) in touched
  if x&15!=y&15:assert (i,1) in touched
 print('FONT VARLIK HATA 0: 24 blocks / 21 finite CMAP; six I4 masks, outside native pixels/metrics exact')
