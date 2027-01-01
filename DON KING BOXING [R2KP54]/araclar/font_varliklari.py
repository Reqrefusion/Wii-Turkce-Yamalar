"""Editable native I4 RFNT Turkish and CP1252 alias cells; no source atlas copy."""
import hashlib,json,struct
from pathlib import Path
from functools import lru_cache
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def u16(b,p):return struct.unpack_from('>H',b,p)[0]
def u32(b,p):return struct.unpack_from('>I',b,p)[0]
@lru_cache(None)
def plans():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))['fonts']
class Native:
 def __init__(self,d):
  self.offset=d.index(b'RFNT');length=u32(d,self.offset+8);b=d[self.offset:self.offset+length];self.b=b;self.length=length
  assert b[:8]==b'RFNT\xfe\xff\x01\x04' and len(b)==length
  p=u16(b,12);decl=u16(b,14);self.blocks={}
  while p<len(b):
   tag=b[p:p+4];n=u32(b,p+4);assert n>=8 and p+n<=len(b);self.blocks[p]=(tag,n);p+=n
  assert p==len(b) and len(self.blocks)==decl
  fin=next(p for p,(t,n) in self.blocks.items() if t==b'FINF');self.tglp=next(p for p,(t,n) in self.blocks.items() if t==b'TGLP');self.cwdh=next(p for p,(t,n) in self.blocks.items() if t==b'CWDH')
  assert u32(b,fin+16)==self.tglp+8 and u32(b,fin+20)==self.cwdh+8
  t=self.tglp;c=self.cwdh
  self.first,self.last=struct.unpack_from('>HH',b,c+8);assert u32(b,c+12)==0
  self.cw,self.ch,_,_=struct.unpack_from('>4B',b,t+8)
  self.ss=u32(b,t+12);self.sheets,self.fmt,self.rows,self.cols,self.tw,self.th,self.ptr=struct.unpack_from('>6HI',b,t+16)
  assert self.fmt==0 and self.ss==self.tw*self.th//2 and self.last<self.sheets*self.rows*self.cols and self.ptr+self.ss*self.sheets<=t+self.blocks[t][1]
  cmaps={p for p,(tag,n) in self.blocks.items() if tag==b'CMAP'};self.cmap={};seen=set();p=u32(b,fin+24)-8
  while p>=0:
   assert p in cmaps and p not in seen;seen.add(p)
   lo,hi,m=struct.unpack_from('>HHH',b,p+8);n=self.blocks[p][1]
   if m==0:
    start=u16(b,p+20);pairs=[(cp,start+cp-lo) for cp in range(lo,hi+1)]
   elif m==1:
    assert 20+2*(hi-lo+1)<=n;pairs=[(cp,u16(b,p+20+2*(cp-lo))) for cp in range(lo,hi+1)]
   else:
    assert m==2;count=u16(b,p+20);assert 22+count*4<=n
    pairs=[struct.unpack_from('>HH',b,p+22+4*i) for i in range(count)]
    assert pairs==sorted(pairs) and len({x for x,y in pairs})==count and all(lo<=cp<=hi for cp,gid in pairs)
   for cp,gid in pairs:
    if gid==65535:continue
    assert self.first<=gid<=self.last and cp not in self.cmap;self.cmap[cp]=gid
   q=u32(b,p+16);p=q-8 if q else -1
  assert seen==cmaps
 def metric(self,gid):return struct.unpack_from('>bBB',self.b,self.cwdh+16+3*(gid-self.first))
 def cell(self,gid):
  sheet,k=divmod(gid,self.rows*self.cols);return [sheet,1+k%self.rows*(self.cw+1),1+k//self.rows*(self.ch+1)]
 def addresses(self,gid):
  sheet,x,y=self.cell(gid);assert x+self.cw<=self.tw and y+self.ch<=self.th
  for yy in range(y,y+self.ch):
   for xx in range(x,x+self.cw):yield self.ptr+sheet*self.ss+((yy//8)*(self.tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,240 if xx%2==0 else 15
 def pixels(self,gid):return bytes(self.b[o]>>4 if mask==240 else self.b[o]&15 for o,mask in self.addresses(gid))
 def geometry(self):return {k:getattr(self,k) for k in ('offset','length','first','last','cw','ch','fmt','ss','sheets','tw','th','ptr','rows','cols')}
def pgm(path,w,h):
 t=' '.join(s.split('#',1)[0] for s in path.read_text(encoding='ascii').splitlines()).split()
 assert t[:4]==['P2',str(w),str(h),'15'];v=bytes(map(int,t[4:]));assert len(v)==w*h and any(v) and max(v)<=15
 return v

def verify(orig,new,name):
 p=plans()[name];a,b=Native(orig),Native(new)
 assert sha(orig)==p['source_dec_sha256'] and sha(a.b)==p['source_rfnt_sha256'] and a.geometry()==b.geometry()==p['geometry']
 assert len(a.blocks)==len(b.blocks)==p['block_count'] and orig[:a.offset]==new[:b.offset] and orig[a.offset+a.length:]==new[b.offset+b.length:]
 target={r['codepoint']:r['gid'] for r in p['glyphs']};removed={r['codepoint']:r['gid'] for r in p['removed_maps']}
 assert not target.keys()&a.cmap.keys() and all(a.cmap[cp]==gid for cp,gid in removed.items())
 assert b.cmap=={cp:gid for cp,gid in a.cmap.items() if cp not in removed}|target
 touched={};all_gids=set()
 for r in p['glyphs']:
  gid=r['gid'];assert r['roi']==b.cell(gid) and r['source_metric']==list(a.metric(gid)) and b.metric(gid)==tuple(r['metrics'])
  assert sorted(r['source_aliases'])==sorted(cp for cp,v in a.cmap.items() if v==gid) and r['mask']==f'U+{r["codepoint"]:04X}.pgm'
  donor=r['donor_codepoint'];assert donor in a.cmap and list(a.metric(a.cmap[donor]))==r['donor_metric'] and sha(a.pixels(a.cmap[donor]))==r['donor_pixels_sha256']
  alias=r['cp1252_alias'];ag=alias['gid']
  assert alias['codepoint'] in a.cmap and a.cmap[alias['codepoint']]==b.cmap[alias['codepoint']]==ag and alias['codepoint'].to_bytes(2,'big').decode('utf-16-be').encode('cp1252').hex()==alias['byte_hex']
  assert alias['roi']==b.cell(ag) and alias['source_metric']==list(a.metric(ag)) and b.metric(ag)==b.metric(gid) and sorted(alias['source_aliases'])==sorted(cp for cp,v in a.cmap.items() if v==ag)
  data=pgm(BASE/r['mask'],b.cw,b.ch);assert b.pixels(gid)==b.pixels(ag)==data
  for g in (gid,ag):
   assert g not in all_gids;all_gids.add(g)
   for o,m in b.addresses(g):touched[o-a.ptr]=touched.get(o-a.ptr,0)|m
 assert len(all_gids)==12
 for gid in range(a.first,a.last+1):
  if gid not in all_gids:assert a.metric(gid)==b.metric(gid)
 for i,(x,y) in enumerate(zip(a.b[a.ptr:a.ptr+a.ss*a.sheets],b.b[b.ptr:b.ptr+b.ss*b.sheets])):assert not (x^y)&~touched.get(i,0)
 return len(target)
def apply(orig,prepared,name):
 p=plans()[name];b=Native(prepared);f=bytearray(b.b)
 for r in p['glyphs']:
  m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  pix=pgm(BASE/r['mask'],b.cw,b.ch)
  for gid in (r['gid'],r['cp1252_alias']['gid']):
   struct.pack_into('>bBB',f,b.cwdh+16+3*(gid-b.first),*m)
   for (o,mask),v in zip(b.addresses(gid),pix):f[o]=(f[o]&~mask)|(v<<4 if mask==240 else v)
 out=prepared[:b.offset]+bytes(f)+prepared[b.offset+b.length:];verify(orig,out,name);return out
def legacy(Y,orig):
 import csv
 used=set('\u00c7\u011e\u0130\u00d6\u015e\u00dc\u00e7\u011f\u0131\u00f6\u015f\u00fc')|set(Y.ALIAS.values())|set(map(chr,range(32,127)))
 for r in csv.DictReader((Y.ROOT/'ceviri/boxing.csv').open(encoding='utf-8-sig',newline='')):
  used.update(r['EN']);used.update(r['TR'] or r['EN'])
 B=Y.B;new,_=B.font_isle(orig,used);f=B.Font(new)
 for tr,alias in Y.ALIAS.items():
  B.write_planes(f,f.gid(alias),B.glyph_planes(f,f.gid(tr)));f.metrik_yaz(f.gid(alias),f.metrik(f.gid(tr)))
 f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f
 return bytes(f.arc)
def export():
 import yama_uret as Y
 orig=(Y.SRC/Y.FONT).read_bytes();new=(Y.DST/Y.FONT).read_bytes();assert legacy(Y,orig)==new
 a,b=Native(orig),Native(new);rows=[]
 for ch,alias in Y.ALIAS.items():
  cp,ac=ord(ch),ord(alias);gid=b.cmap[cp];ag=b.cmap[ac];data=b.pixels(gid);assert data==b.pixels(ag)
  path=f'U+{cp:04X}.pgm';dest=BASE/path;dest.parent.mkdir(parents=True,exist_ok=True)
  dest.write_text(f'P2\n{b.cw} {b.ch}\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+b.cw]) for i in range(0,len(data),b.cw))+'\n',encoding='ascii',newline='\n')
  dn=ord(Y.B.KAYNAK[ch]);dg=a.cmap[dn];rows.append({'codepoint':cp,'gid':gid,'roi':b.cell(gid),'metrics':list(b.metric(gid)),'source_metric':list(a.metric(gid)),'source_aliases':[x for x,v in a.cmap.items() if v==gid],'donor_codepoint':dn,'donor_metric':list(a.metric(dg)),'donor_pixels_sha256':sha(a.pixels(dg)),'mask':path,'initial_mask_sha256':sha(data),'cp1252_alias':{'codepoint':ac,'byte_hex':alias.encode('cp1252').hex(),'gid':ag,'roi':b.cell(ag),'source_metric':list(a.metric(ag)),'source_aliases':[x for x,v in a.cmap.items() if v==ag]}})
 assert len(rows)==6
 p={Y.FONT:{'source_dec_sha256':sha(orig),'source_rfnt_sha256':sha(a.b),'previous_dec_sha256':sha(new),'geometry':a.geometry(),'block_count':len(a.blocks),'removed_maps':[{'codepoint':cp,'gid':a.cmap[cp]} for cp in sorted(a.cmap.keys()-b.cmap.keys())],'glyphs':rows}}
 (BASE/'plan.json').write_text(json.dumps({'fonts':p},indent=2)+'\n',encoding='utf8')
 assert verify(orig,new,Y.FONT)==6 and apply(orig,legacy(Y,orig),Y.FONT)==new
 print('RFNT asset HATA0, 6 masks / 12 physical native glyph cells, previous output exact',len(new),sha(new))
if __name__=='__main__':export()
