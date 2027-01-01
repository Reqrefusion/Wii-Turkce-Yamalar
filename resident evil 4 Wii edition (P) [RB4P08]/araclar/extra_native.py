"""Lossless extra native English MDT documents, inventory and report.
Four byte-identical item resources share one catalog; keep source rows unchanged
byte-for-byte and preserve all other languages and archive member payloads.
"""
import struct,csv,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TARGETS={('ss_file.dat',1):('extra_docs.csv',-1),('ss_item.dat',0):('extra_item.csv',-1),('ss_cap.dat',0):('extra_item.csv',-1),('ss_pzzl.dat',400):('extra_item.csv',-1),('omk_pzzl.dat',400):('extra_item.csv',-1),('ada_rep.dat',1):('extra_ada.csv',1)}
TOKEN=re.compile(r'\{[0-9a-fA-F]+(?::[0-9a-fA-F]+)?\}|<U\+[0-9a-fA-F]{4}>')
def digest(x):return hashlib.sha256(x).hexdigest()
def rows(root,name):
 p=root/'ceviri'/name;rr=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 assert all(int(r['row'])==j and r['TR'] for j,r in enumerate(rr))
 return rr
def align(n):return (n+31)&~31
def split(d):
 m,c=struct.unpack_from('>II',d);off=struct.unpack_from('>%dI'%c,d,8)
 assert off and off[0]==8+c*4 and all(x<y for x,y in zip(off,off[1:]))
 return m,[d[o:off[j+1] if j+1<c else len(d)] for j,o in enumerate(off)]
def signatures(s):return [t for t in TOKEN.findall(s) if t!='{03}']
def encode(Y,t):
 out=bytearray()
 for part in re.split(r'(<U\+[0-9a-fA-F]{4}>)',t):
  if part.startswith('<U+'):out+=struct.pack('>H',int(part[3:7],16))
  elif part:out+=Y.metin_kodla(part)
 return bytes(out)
def replace_mdt(Y,old,rr):
 m,original=split(old);assert len(original)==len(rr)
 assert Y.metin_coz(old,0,len(rr))==[r['EN'] for r in rr]
 new=[]
 for raw,r in zip(original,rr):
  assert digest(raw)==r['raw_sha256'] and signatures(r['EN'])==signatures(r['TR'])
  if r['TR']==r['EN']:new.append(raw);continue
  new.append(b'\0\0'+encode(Y,r['TR'])+b'\0\1')
 pos=8+4*len(rr);offsets=[]
 for v in new:offsets.append(pos);pos+=len(v)
 result=struct.pack('>II',m,len(rr))+struct.pack('>%dI'%len(rr),*offsets)+b''.join(new);result+=bytes(align(len(result))-len(result))
 assert Y.metin_coz(result,0,len(rr))==[r['TR'].replace(chr(39),chr(0x2019)) if r['TR']!=r['EN'] else r['TR'] for r in rr]
 return result
def patch_member(Y,old,rr,lang):
 assert all(r['source_sha256']==digest(old) for r in rr)
 if lang==-1:return replace_mdt(Y,old,rr)
 c=struct.unpack_from('>I',old)[0];assert c==6 and lang==1
 off=struct.unpack_from('>%dI'%c,old,4);assert off[0]==4+c*4
 parts=[old[o:off[j+1] if j+1<c else len(old)] for j,o in enumerate(off)]
 parts[lang]=replace_mdt(Y,parts[lang],rr);pos=4+c*4;offsets=[]
 for v in parts:offsets.append(pos);pos+=len(v)
 return struct.pack('>I',c)+struct.pack('>%dI'%c,*offsets)+b''.join(parts)
def build_extra(Y,kay,root=ROOT):
 ss=kay/'files/SS/eng';out={}
 for (name,i),(catalog,lang) in TARGETS.items():
  src=(ss/name).read_bytes()
  # Existing producer already generated the English radio patch. Add documents
  # to that output rather than re-encoding already translated radio members.
  donor=(Y.HEDEF_FILES/'SS/eng'/name).read_bytes() if name=='ss_file.dat' else src
  n,fc,rs=Y.dat_coz(donor);assert fc[i]==b'MDT\0'
  rr=rows(root,catalog);rs[i]=patch_member(Y,rs[i],rr,lang)
  new=Y.dat_yaz(fc,rs);out[name]=new
  dst=Y.HEDEF_FILES/'SS/eng'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
  print('EXTRA',name,len(rr),sum(r['TR']!=r['EN'] for r in rr),len(new))
 return out
