"""RMVE69 source-native LOCH/LOCI/LOCL repacker; no media access."""
from pathlib import Path
import struct,csv,json,hashlib,re
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMVE69/loc_source/files/data'
GUARD=ROOT/'ceviri/loc_guard.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def controls(s):return re.findall(r"%[0-9]+|\\n|\n|\r",s)
def parse(b):
 assert b[:4]==b'LOCH' and struct.unpack_from('<I',b,4)[0]==20
 mode,one,l=struct.unpack_from('<III',b,8);assert one==1 and mode in (0,1)
 if mode:
  assert b[20:24]==b'LOCI'; size,count,res=struct.unpack_from('<III',b,24);assert size==16+4*count and l==20+size and res==0
  ids=[struct.unpack_from('<HH',b,36+4*i) for i in range(count)]; assert len({x[0] for x in ids})==count
 else:assert l==20;ids=[]
 assert b[l:l+4]==b'LOCL';size,res,n=struct.unpack_from('<III',b,l+4);assert size==len(b)-l and res==0 and size%4==0
 offsets=struct.unpack_from('<'+str(n)+'I',b,l+16);assert tuple(sorted(set(offsets)))==offsets and offsets[0]==16+4*n
 if ids:assert count==n and [x[1] for x in ids]==list(range(n))
 values=[];cursor=offsets[0]
 for x in offsets:
  assert x==cursor;start=l+x;end=start
  while b[end:end+2]!=b'\0\0':assert end+2<=len(b);end+=2
  s=b[start:end].decode('utf-16-le',errors='strict');assert s.encode('utf-16-le')==b[start:end]
  cursor=end+2+2*bool(s)-l;assert not any(b[end:cursor+l]);values.append(s)
 assert len(b)-l-cursor in (0,2) and not any(b[l+cursor:]);return b[:l],values

def build(prefix,values):
 l=len(prefix);cursor=16+4*len(values);offsets=[];data=bytearray()
 for s in values:
  assert '\0' not in s;offsets.append(cursor);q=s.encode('utf-16-le')+b'\0\0'+(b'\0\0' if s else b'');data+=q;cursor+=len(q)
 data+=bytes((-cursor)%4);return prefix+b'LOCL'+struct.pack('<III',cursor+(-cursor)%4,0,len(values))+struct.pack('<'+str(len(values))+'I',*offsets)+data

def outputs(src=SOURCE):
 spec=json.loads(GUARD.read_text(encoding='utf8'));rows={}
 with (ROOT/'ceviri/loc_tr.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   key=(r['file'],int(r['index']));assert key not in rows;rows[key]=r
 out={}
 for name,h in spec['sources'].items():
  b=(src/name).read_bytes();assert sha(b)==h;prefix,en=parse(b);assert build(prefix,en)==b;tr=[]
  for i,s in enumerate(en):
   r=rows.pop((name,i));assert r['EN']==s;v=r['TR'];assert controls(s)==controls(v) and bool(s)==bool(v)
   if r['status']!='translated':assert v==s
   tr.append(v)
  out[name]=build(prefix,tr)
 assert not rows;return out
