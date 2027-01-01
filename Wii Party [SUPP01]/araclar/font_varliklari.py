"""Editable native I4 RFNT cells inside Wii Party U8/LZ11; no source atlas copy."""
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
 assert b.cmap=={cp:gid for cp,gid in a.cmap.items() if cp not in removed}|target and len(set(target.values()))==len(target)
 touched={}
 for r in p['glyphs']:
  gid=r['gid'];assert r['roi']==b.cell(gid) and r['source_metric']==list(a.metric(gid)) and b.metric(gid)==tuple(r['metrics'])
  assert sorted(r['source_aliases'])==sorted(cp for cp,v in a.cmap.items() if v==gid) and r['mask']==f'{Path(name).stem}/U+{r["codepoint"]:04X}.pgm'
  donor=r['donor_codepoint'];assert donor in a.cmap and list(a.metric(a.cmap[donor]))==r['donor_metric'] and sha(a.pixels(a.cmap[donor]))==r['donor_pixels_sha256']
  assert b.pixels(gid)==pgm(BASE/r['mask'],b.cw,b.ch)
  for o,m in b.addresses(gid):touched[o-a.ptr]=touched.get(o-a.ptr,0)|m
 for gid in range(a.first,a.last+1):
  if gid not in target.values():assert a.metric(gid)==b.metric(gid)
 for i,(x,y) in enumerate(zip(a.b[a.ptr:a.ptr+a.ss*a.sheets],b.b[b.ptr:b.ptr+b.ss*b.sheets])):assert not (x^y)&~touched.get(i,0)
 return len(target)
def apply(orig,prepared,name):
 p=plans()[name];b=Native(prepared);f=bytearray(b.b)
 for r in p['glyphs']:
  gid=r['gid'];m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  struct.pack_into('>bBB',f,b.cwdh+16+3*(gid-b.first),*m)
  for (o,mask),v in zip(b.addresses(gid),pgm(BASE/r['mask'],b.cw,b.ch)):
   f[o]=(f[o]&~mask)|(v<<4 if mask==240 else v)
 out=prepared[:b.offset]+bytes(f)+prepared[b.offset+b.length:];verify(orig,out,name);return out

def export():
 import yama_uret as Y,font_dogrula as D,csv
 raw=Y.TEXTBOX.read_bytes();prev=(Y.RI_KLASOR/'files/system/window/text_box.arc.lz').read_bytes()
 oldarc=Y.lz77.ac(raw);newarc=Y.lz77.ac(prev);name='wbf1.brfnt';orig=D.members(oldarc)[name];new=D.members(newarc)[name]
 a,b=Native(orig),Native(new);donor=dict(zip('\u011e\u011f\u0130\u0131\u015e\u015f','GgIiSs'))
 rr=list(csv.DictReader(Y.CSV.open(encoding='utf-8-sig',newline='')));used=set(ch for r in rr for ch in r['TR'])-{'\n','\r','\t'}
 legacy,_=Y.brfnt_tr.font_isle(orig,used);assert legacy==new and Y.lz77.sikistir_lz11(oldarc[:Y.FONT_OFF]+legacy)==prev
 rows=[]
 for cp,gid in b.cmap.items():
  if cp in a.cmap:continue
  data=b.pixels(gid);path=f'{Path(name).stem}/U+{cp:04X}.pgm';dest=BASE/path;dest.parent.mkdir(parents=True,exist_ok=True)
  dest.write_text(f'P2\n{b.cw} {b.ch}\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+b.cw]) for i in range(0,len(data),b.cw))+'\n',encoding='ascii',newline='\n')
  dn=ord(donor[chr(cp)]);dg=a.cmap[dn];rows.append({'codepoint':cp,'gid':gid,'roi':b.cell(gid),'metrics':list(b.metric(gid)),'source_metric':list(a.metric(gid)),'source_aliases':[x for x,v in a.cmap.items() if v==gid],'donor_codepoint':dn,'donor_metric':list(a.metric(dg)),'donor_pixels_sha256':sha(a.pixels(dg)),'mask':path,'initial_mask_sha256':sha(data)})
 assert len(rows)==6
 p={name:{'source_lz_sha256':sha(raw),'previous_lz_sha256':sha(prev),'source_u8_sha256':sha(oldarc),'previous_u8_sha256':sha(newarc),'source_dec_sha256':sha(orig),'source_rfnt_sha256':sha(a.b),'previous_dec_sha256':sha(new),'geometry':a.geometry(),'block_count':len(a.blocks),'removed_maps':[{'codepoint':cp,'gid':a.cmap[cp]} for cp in sorted(a.cmap.keys()-b.cmap.keys())],'glyphs':rows}}
 (BASE/'plan.json').write_text(json.dumps({'fonts':p},indent=2)+'\n',encoding='utf8')
 assert verify(orig,new,name)==6 and apply(orig,legacy,name)==new
 print('RFNT assets HATA 0, 6 native masks; previous LZ11 byte-exact',len(prev),sha(prev))
if __name__=='__main__':export()
