"""Native CFX DefineEditText visible defaults only. Retain all other tags byte-for-byte."""
import csv,hashlib,struct,zlib,re
from pathlib import Path
from collections import defaultdict

def digest(b): return hashlib.sha256(b).hexdigest()
def rectsize(b,p):return (5+4*(b[p]>>3)+7)//8

def initial_text(q):
 p=2+rectsize(q,2);flags1,flags2=q[p:p+2];p+=2
 if flags1&1:p+=2
 if flags2&128:p=q.index(0,p)+1
 if flags1&1:p+=2
 if flags1&4:p+=4
 if flags1&2:p+=2
 if flags2&32:p+=9
 p=q.index(0,p)+1
 assert flags1&128 and q[-1]==0 and q.index(0,p)==len(q)-1
 return p,q[p:-1].decode('utf8')

def records(root):
 groups=defaultdict(dict)
 with (root/'ceviri/gfx_labels.csv').open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):
   c=int(row['character']);p=row['asset'];assert p.startswith('HUDElements/Flash/cooked/') and p.endswith('.gfx') and c not in groups[p]
   assert row['EN']!=row['TR'] and re.findall('<[^>]+>',row['EN'])==re.findall('<[^>]+>',row['TR'])
   groups[p][c]=row
 return dict(groups)

def build_gfx(root,source):
 results={}
 for name,rows in records(root).items():
  raw=(source/name).read_bytes();assert raw[:3]==b'CFX' and all(r['source_sha256']==digest(raw) for r in rows.values())
  body=zlib.decompress(raw[8:]);assert struct.unpack_from('<I',raw,4)[0]==len(body)+8
  p=rectsize(body,0)+4;out=bytearray(body[:p]);seen=set()
  while p<len(body):
   start=p;v=struct.unpack_from('<H',body,p)[0];p+=2;kind=v>>6;n=v&63;wide=n==63
   if wide:n=struct.unpack_from('<I',body,p)[0];p+=4
   q=body[p:p+n];assert len(q)==n;p+=n
   c=struct.unpack_from('<H',q,0)[0] if kind==37 else -1
   if c in rows:
    r=rows[c];assert c not in seen and digest(q)==r['tag_sha256'];seen.add(c)
    offset,old=initial_text(q);assert old==r['EN']
    from native_inputs import label_guard
    label_guard(name,c,raw,q,offset,old)
    q=q[:offset]+r['TR'].encode('utf8')+b'\0';n=len(q);wide=wide or n>=63
    out+=struct.pack('<H',(kind<<6)|(63 if wide else n))
    if wide:out+=struct.pack('<I',n)
    out+=q
   else:out+=body[start:p]
   if kind==0:break
  assert p==len(body) and seen==set(rows)
  results[name]=raw[:4]+struct.pack('<I',len(out)+8)+zlib.compress(out,9)
 return results
