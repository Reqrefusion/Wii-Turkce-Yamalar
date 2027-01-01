"""Character skill slot overlays: only English 44/46; intervening Spanish 45 byte-exact."""
import re,struct,csv,collections
from afs_text import entries,ROOT
LABEL=re.compile(r'(!F(?:&\d{3})?(?:[$%]\d|\*\d{3}))(.*)')
PAD=re.compile(r'![0-9A-F](?:&\d{3})?#<PAD=.+>')
def records(source):
 with source.open('rb') as f:
  ee=entries(f)
  for i,(name,o,z) in enumerate(ee):
   if i<2063:continue
   f.seek(o);n=int.from_bytes(f.read(4),'big')
   if n!=252:continue
   ofs=struct.unpack('>252I',f.read(252*4))+(z,)
   if not all(a<=b<=z for a,b in zip(ofs,ofs[1:])):continue
   english=[]
   for j in (44,46):
    f.seek(o+ofs[j]);q=f.read(ofs[j+1]-ofs[j]);
    if q[:2]!=b'\xff\xfe':continue
    text=q[2:].decode('utf-16le').rstrip('\0');assert '\0' not in text
    english.append((j,q,text))
   if english:
    assert len(english)==2;f.seek(o+ofs[44]);raw=f.read(ofs[47]-ofs[44]);yield i,o,ofs,raw,english

def inventory(source):
 lab={}
 for i,o,ofs,raw,english in records(source):
  for j,q,text in english:
   for line in text.splitlines():
    m=LABEL.fullmatch(line)
    if not m:assert line=='!F@' or PAD.fullmatch(line);continue
    en=m[2];r=lab.setdefault(en,dict(id=len(lab),member=i,record=j,occ=0,EN=en));r['occ']+=1
 return list(lab.values())

def tables(source):
 native=inventory(source);rows=[]
 for path in sorted((ROOT/'ceviri').glob('skill.csv')):rows.extend(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
 assert len(rows)==len(native)==518
 for a,b in zip(native,rows):
  assert all(str(v)==b[k] for k,v in a.items()) and b['TR'] and not any(c in b['TR'] for c in '\0\r\n') and b['TR'].count('<PAD=')==b['EN'].count('<PAD=')

 return {x['EN']:x['TR'] for x in rows}

def pack_slot(text,capacity,lookup):
 pieces=[];grows=[];fallback=collections.Counter()
 for i,line in enumerate(text.split('\n')):
  m=LABEL.fullmatch(line)
  if not m:assert not line or line=='!F@' or PAD.fullmatch(line);pieces.append(line);continue
  en=m[2];tr=lookup[en];pieces.append(m[1]+tr)
  delta=len(tr.encode('utf-16le'))-len(en.encode('utf-16le'))
  if delta>0:grows.append((delta,i,m[1],en))
 rendered='\n'.join(pieces);size=len(rendered.encode('utf-16le'))+4
 # Never truncate, never alter controls. If necessary revert longest positive expansion, retaining all other translated labels.
 for delta,i,prefix,en in sorted(grows,reverse=True):
  if size<=capacity:break
  pieces[i]=prefix+en;size-=delta;fallback[en]+=1
 rendered='\n'.join(pieces);b=b'\xff\xfe'+rendered.encode('utf-16le')+b'\0\0';assert len(b)<=capacity
 return b.ljust(capacity,b'\0'),fallback

def build(source):
 lookup=tables(source);ret={};loc={};count=0;fallback=collections.Counter();records_changed=0
 for i,o,ofs,raw,english in records(source):
  patch=bytearray(raw)
  for j,q,text in english:
   out,fb=pack_slot(text,len(q),lookup);patch[ofs[j]-ofs[44]:ofs[j+1]-ofs[44]]=out;fallback.update(fb);count+=1;records_changed+=out!=q
  if patch!=raw:
   rel=f'files/afs1/skill_{i:04}.bin';ret[rel]=bytes(patch);loc[rel]=('/wzs3eu1.afs',o+ofs[44],len(patch))
 assert count==1396
 print('SKILL',len(lookup),'labels',count,'physical records',records_changed,'changed slots',sum(fallback.values()),'label fallbacks',fallback.most_common(20))
 return ret,loc,fallback
