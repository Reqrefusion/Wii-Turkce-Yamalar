"""Native FONTv5 and C8 low-nibble channel assets; only new Turkish cells."""
from pathlib import Path
import hashlib,struct,json,os
from functools import lru_cache
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
TR='\u00c7\u011e\u0130\u00d6\u015e\u00dc\u00e7\u011f\u0131\u00f6\u015f\u00fc'
@lru_cache(None)
def plans():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))['pairs']
def key(f,t):return sha(f)+':'+sha(t)
def pgm(path,w,h,mx):
 vals=' '.join(x.split('#',1)[0] for x in path.read_text(encoding='ascii').splitlines()).split()
 assert vals[:4]==['P2',str(w),str(h),str(mx)];data=bytes(map(int,vals[4:]));assert len(data)==w*h and any(data) and max(data)<=mx
 return data
def native(f,t):
 assert f[:8]==b'FONT\0\0\0\5';p=f.index(0,34)+1
 tid,fmt,n=struct.unpack_from('>QII',f,p);p+=16
 assert fmt in (2,4,8)
 rows=[struct.unpack_from('>H4f7bH',f,p+27*i) for i in range(n)]
 assert [r[0] for r in rows]==sorted({r[0] for r in rows})
 tail=f[p+27*n:];k=struct.unpack_from('>I',tail)[0];assert len(tail)==4+8*k
 image_fmt,w,h,mips,pal_fmt,pw,ph=struct.unpack_from('>IHHIIHH',t)
 assert image_fmt==5 and mips==1 and pal_fmt==2 and pw==256 and ph==1 and w%8==h%4==0 and len(t)==532+w*h and max(t[532:])<16
 return p,tid,fmt,{r[0]:r for r in rows},tail,w,h
def roi(r,w,h):return tuple(round(v*n) for v,n in zip(r[1:5],(w,h,w,h)))
def addresses(w,x,y,X,Y):
 for yy in range(y,Y):
  for xx in range(x,X):yield ((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8
def crop(t,r,w,h,fmt):
 x,y,X,Y=roi(r,w,h);bits=fmt//2;sh=r[5]*bits;assert 0<=x<=X<=w and 0<=y<=Y<=h and 0<=sh<4
 return bytes((t[532+off]>>sh)&((1<<bits)-1) for off in addresses(w,x,y,X,Y))
def verify(f,t,F,T):
 plan=plans()[key(f,t)]
 p,tid,fmt,old,tail,w,h=native(f,t);q,ntid,nfmt,new,ntail,W,H=native(F,T)
 assert (p,tid,fmt,w,tail)==(q,ntid,nfmt,W,ntail)
 assert (hex(tid),fmt,w,h,H)==(plan['texture_id'],plan['format'],plan['width'],plan['source_height'],plan['output_height'])
 assert f[:p-4]==F[:q-4] and t[:6]==T[:6] and t[8:532+w*h]==T[8:532+w*h]
 target={r['codepoint']:r for r in plan['glyphs']}
 missing={ord(ch) for ch in TR if ord(ch) not in old or not any(crop(t,old[ord(ch)],w,h,fmt))}
 assert target.keys()==missing and set(new)==set(old)|set(target)
 for cp,r in old.items():
  if cp not in target:assert r[5:]==new[cp][5:] and roi(r,w,h)==roi(new[cp],W,H)
 strip=bytearray(w*(H-h));touched=set();mx=(1<<(fmt//2))-1
 for cp,r in target.items():
  z=new[cp];x,y,X,Y=r['roi'];assert h<=y<Y<=H and 0<=x<X<=w and z[5]==0 and tuple(r['roi'])==roi(z,W,H) and list(z[5:])==r['metrics']
  assert r['source_target_row']==(list(old[cp]) if cp in old else None)
  donor=r['donor_codepoint'];assert donor in old and r['source_donor_row']==list(old[donor])
  assert sha(crop(t,old[donor],w,h,fmt))==r['source_donor_mask_sha256']
  data=pgm(BASE/r['mask'],X-x,Y-y,mx)
  for off,v in zip(addresses(w,x,y-h,X,Y-h),data):
   assert off not in touched;touched.add(off);strip[off]=v
 assert T[532+w*h:]==strip
 return len(target)
def apply(f,t,F,T):
 plan=plans()[key(f,t)];p,tid,fmt,old,tail,w,h=native(f,t);q,ntid,nfmt,new,ntail,W,H=native(F,T)
 tex=bytearray(T);mx=(1<<(fmt//2))-1
 for r in plan['glyphs']:
  cp=r['codepoint'];g=list(new[cp]);x,y,X,Y=r['roi'];assert roi(g,W,H)==tuple(r['roi']) and y>=h
  m=r['metrics'];assert len(m)==8 and m[0]==0 and all(-128<=v<=127 for v in m[:7]) and 0<=m[7]<=65535
  assert m[2]==X-x and m[5]==Y-y
  g[5:]=m;new[cp]=g;data=pgm(BASE/r['mask'],X-x,Y-y,mx)
  for off,v in zip(addresses(w,x,y,X,Y),data):tex[532+off]=v
 out=F[:q]+b''.join(struct.pack('>H4f7bH',*new[cp]) for cp in sorted(new))+ntail
 verify(f,t,out,bytes(tex));return out,bytes(tex)
def read_pairs():
 import cikar as C
 from dogrula import payload
 ROOT=BASE.parents[1];target=ROOT/'yama/riivolution'
 m=json.loads((target.parent/'manifest.json').read_text(encoding='utf8'))
 archives={a['path']:a for a in m['archives']};pairs={};refs={}
 for a in m['archives']:
  for r in a['mods']:
   if r['type'] in ('FONT','TXTR'):refs.setdefault((r['type'],r['id']),[]).append({'path':a['path'],'index':r['index'],'old':r['old'],'new':r['new']})
 for f,rel in C.pak_paths():
  if rel not in archives:continue
  a=archives[rel];_,_,rb,entries=C.header(f)
  with f.open('rb') as stream:
   for r in a['mods']:
    kind,aid=r['type'],r['id']
    if kind not in ('FONT','TXTR') or (kind,aid) in pairs:continue
    c,k,i,l,o=entries[r['index']];assert k.decode()==kind and f'{i:016x}'==aid
    stream.seek(rb+o);source=payload(stream.read(l),c);assert sha(source)==r['old']
    begin=rb+r['offset'];end=begin+r['size'];stream.seek(begin);blob=bytearray(stream.read(end-begin));blob+=bytes(end-begin-len(blob))
    for part in a['parts']:
     lo=part['offset'];hi=lo+part['length'];L=max(lo,begin);H=min(hi,end)
     if L>=H:continue
     data=(target/part['file']).read_bytes();assert sha(data)==part['sha'];blob[L-begin:H-begin]=data[L-lo:H-lo]
    current=payload(blob,1);assert sha(current)==r['new']
    pairs[kind,aid]=source,current
  if len(pairs)==12:break
 assert len(pairs)==12 and sum(len(v) for k,v in refs.items() if k[0]=='FONT')==369 and sum(len(v) for k,v in refs.items() if k[0]=='TXTR')==369
 return pairs,refs,m,target
def export():
 import font_tr as FT
 os.environ["SF8P01_RENDER_GENERATED"]="1"
 pairs,refs,m,target=read_pairs()
 out={};donor=dict(zip(TR,'CGIOSUcgiosu'))
 for (kind,aid),(f,F) in pairs.items():
  if kind!='FONT':continue
  tid=f'{FT.font_parse(f)[1]:016x}';t,T=pairs['TXTR',tid]
  oldfont,oldtex,count=FT.extend(f,t);assert oldfont==F and oldtex==T
  p,native_tid,fmt,old,tail,w,h=native(f,t);q,_,_,new,_,W,H=native(F,T)
  rows=[];mx=(1<<(fmt//2))-1
  for ch in TR:
   cp=ord(ch)
   if cp in old and any(crop(t,old[cp],w,h,fmt)):continue
   g=new[cp];x,y,X,Y=roi(g,W,H);data=crop(T,g,W,H,fmt);assert y>=h and data and any(data)
   path=f'{aid}/U+{cp:04X}.pgm';dst=BASE/path;dst.parent.mkdir(parents=True,exist_ok=True)
   dst.write_text(f'P2\n{X-x} {Y-y}\n{mx}\n'+'\n'.join(' '.join(str(v) for v in data[i:i+X-x]) for i in range(0,len(data),X-x))+'\n',encoding='ascii',newline='\n')
   d=ord(donor[ch]);rows.append({'codepoint':cp,'roi':[x,y,X,Y],'metrics':list(g[5:]),'source_target_row':list(old[cp]) if cp in old else None,'donor_codepoint':d,'source_donor_row':list(old[d]),'source_donor_mask_sha256':sha(crop(t,old[d],w,h,fmt)),'mask':path,'initial_mask_sha256':sha(data)})
  assert len(rows)==count
  out[key(f,t)]={'font_id':aid,'texture_id':hex(native_tid),'source_font_sha256':sha(f),'source_texture_sha256':sha(t),'previous_font_sha256':sha(F),'previous_texture_sha256':sha(T),'format':fmt,'width':w,'source_height':h,'output_height':H,'font_refs':refs['FONT',aid],'texture_refs':refs['TXTR',tid],'glyphs':rows}
 assert len(out)==6 and sum(len(p['glyphs']) for p in out.values())==42
 (BASE/'plan.json').write_text(json.dumps({'pairs':out},indent=2)+'\n',encoding='utf8')
 for (kind,aid),(f,F) in pairs.items():
  if kind=='FONT':
   t,T=pairs['TXTR',f'{FT.font_parse(f)[1]:016x}'];assert verify(f,t,F,T)>0
 print('FONT assets HATA 0: 6 FONT/TXTR pairs, 42 masks, 369+369 modified source references')
def check():
 import xml.etree.ElementTree as ET
 import font_tr as FT
 pairs,refs,m,target=read_pairs()
 keys=set();n=0
 for (kind,aid),(f,F) in pairs.items():
  if kind!='FONT':continue
  tid=f'{FT.font_parse(f)[1]:016x}';t,T=pairs['TXTR',tid];k=key(f,t);p=plans()[k];keys.add(k)
  assert p['font_id']==aid and p['font_refs']==refs['FONT',aid] and p['texture_refs']==refs['TXTR',tid]
  assert p['previous_font_sha256']==sha(F) and p['previous_texture_sha256']==sha(T)
  n+=verify(f,t,F,T)
  new,newtex,count=FT.extend(f,t);assert new==F and newtex==T and count==len(p['glyphs'])
 assert n==42 and keys==plans().keys()
 # Complete published sparse parts + XML; this is not a fresh full-source world reconstruction.
 es=ET.parse(target/'SF8P01.xml').findall('./patch/file')
 parts={p['file']:(a['path'],p) for a in m['archives'] for p in a['parts']}
 assert len(es)==len(parts)==len({e.get('external') for e in es})
 total=0
 for e in es:
  path,p=parts[e.get('external')];data=(target/p['file']).read_bytes()
  assert e.get('disc')=='/'+path and int(e.get('offset'),0)==p['offset'] and p['offset']%4==0 and int(e.get('length'),0)==len(data)==p['length'] and sha(data)==p['sha'] and (e.get('resize')=='true')==p['resize']
  total+=len(data)
 assert set(parts)=={p.relative_to(target).as_posix() for p in (target/'SF8P01').rglob('*') if p.is_file()} and total==m['bytes']
 print('FONT / SPARSE HATA 0 | 6 native pairs, 42 glyphs, 738 manifest physical resource refs,',len(parts),'parts,',len(m['archives']),'archives,',total,'bytes; no world source reconstruction')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args()
 (export if a.export else check)()

