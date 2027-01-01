"""Independent CFX audit: every raw tag frame and non-text field is compared."""
from collections import defaultdict
import csv,hashlib,struct,zlib,re

def sha(x):return hashlib.sha256(x).hexdigest()
def frame(b):
 assert b[:3]==b'CFX';x=zlib.decompress(b[8:]);assert len(x)+8==int.from_bytes(b[4:8],'little')
 p=(5+4*(x[0]//8)+7)//8+4;h=x[:p];out=[]
 while p<len(x):
  begin=p;v=int.from_bytes(x[p:p+2],'little');p+=2;k=v//64;n=v%64
  if n==63:n=int.from_bytes(x[p:p+4],'little');p+=4
  q=x[p:p+n];p+=n;assert len(q)==n;out.append((k,q,x[begin:p]))
  if k==0:break
 assert p==len(x);return h,out

def field(q):
 # Independently unpack SWF flag bits in network bit order.
 p=2+(5+4*(q[2]>>3)+7)//8;bits=int.from_bytes(q[p:p+2],'big');p+=2
 if bits&(1<<8):p+=2
 if bits&(1<<7):p=q.index(0,p)+1
 if bits&(1<<8):p+=2
 if bits&(1<<10):p+=4
 if bits&(1<<9):p+=2
 if bits&(1<<5):p+=9
 end=q.index(0,p);offset=end+1
 assert bits&(1<<15) and q.index(0,offset)==len(q)-1
 return q[:offset],q[offset:-1].decode('utf8')

def verify_gfx(root,source,outputs):
 rows=defaultdict(dict)
 with (root/'ceviri/gfx_labels.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   k=int(r['character']);assert k not in rows[r['asset']];rows[r['asset']][k]=r
 assert set(outputs)==set(rows);count=0;untouched=0
 for name,targets in rows.items():
  a=(source/name).read_bytes();b=outputs[name];assert a[:4]==b[:4]
  h,old=frame(a);H,new=frame(b);assert h==H and len(old)==len(new);seen=set()
  for (k,q,raw),(K,Q,Raw) in zip(old,new):
   assert k==K
   cid=int.from_bytes(q[:2],'little') if k==37 else -1
   if cid not in targets:assert raw==Raw;untouched+=1;continue
   r=targets[cid];assert sha(a)==r['source_sha256'] and sha(q)==r['tag_sha256'] and cid not in seen;seen.add(cid)
   p,txt=field(q);P,Txt=field(Q);assert p==P and txt==r['EN'] and Txt==r['TR'] and txt!=Txt
   from native_inputs import label_verify
   label_verify(name,cid,a,q,p,txt,Q,Txt)
   assert re.findall('<[^>]+>',txt)==re.findall('<[^>]+>',Txt);count+=1
  assert seen==set(targets)
 assert count==38 and len(rows)==8
 print('GFX HATA 0:',count,'visible DefineEditText defaults,',len(rows),'files,',untouched,'unchanged raw tags; layout, font IDs, ActionScript, lookup keys and art exact.')
 return count
