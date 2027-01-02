"""Independent additional English MDT verification at exact native byte boundaries."""
from pathlib import Path
import csv,hashlib,struct,re
import ss_inventory_dogrula
ROOT=Path(__file__).resolve().parents[1]
TARGETS={('ss_file.dat',1):('extra_docs.csv',-1),('ss_item.dat',0):('extra_item.csv',-1),('ss_cap.dat',0):('extra_item.csv',-1),('ss_pzzl.dat',400):('extra_item.csv',-1),('omk_pzzl.dat',400):('extra_item.csv',-1),('ada_rep.dat',1):('extra_ada.csv',1)}
def sha(x):return hashlib.sha256(x).hexdigest()
def dat(b):
 n=int.from_bytes(b[:4],'big');assert b[4:16]==bytes(12)
 offs=[int.from_bytes(b[16+4*i:20+4*i],'big') for i in range(n)]
 assert offs[0]==(16+8*n+31)&~31 and all(x%32==0 for x in offs) and all(x<=y for x,y in zip(offs,offs[1:]))
 typ=[b[16+4*n+4*i:20+4*n+4*i] for i in range(n)]
 return typ,[b[o:offs[i+1] if i+1<n else len(b)] for i,o in enumerate(offs)]
def langparts(b):
 n=int.from_bytes(b[:4],'big');assert n==6
 off=[int.from_bytes(b[4+i*4:8+i*4],'big') for i in range(n)]
 assert off[0]==28 and all(x<y for x,y in zip(off,off[1:]))
 return [b[o:off[i+1] if i+1<n else len(b)] for i,o in enumerate(off)]
def mdt(b,Y):
 magic,c=struct.unpack_from('>II',b);offs=[int.from_bytes(b[8+i*4:12+i*4],'big') for i in range(c)]
 assert offs[0]==8+c*4 and all(x<y for x,y in zip(offs,offs[1:]))
 parts=[]
 for j,o in enumerate(offs):
  end=offs[j+1] if j+1<c else len(b)
  raw=b[o:end];v=[int.from_bytes(raw[k:k+2],'big') for k in range(0,len(raw),2)];assert v[0]==0
  i=1
  while i<len(v) and v[i]!=1:i+=2 if v[i] in Y.CTRL else 1
  assert i<len(v) and v[i]==1 and all(x==0 for x in v[i+1:])
  parts.append((raw,v[:i+1]))
 return magic,parts
def expected(Y,text):
 words=[0];p=0
 while p<len(text):
  s=text[p:]
  if s.startswith('<U+'):
   assert re.match(r'<U\+[0-9a-fA-F]{4}>',s)
   words.append(int(s[3:7],16));p+=8
  elif s.startswith('{'):
   m=re.match(r'\{([0-9a-fA-F]+)(?::([0-9a-fA-F]+))?\}',s);assert m
   words.append(int(m[1],16))
   if m[2] is not None:words.append(int(m[2],16))
   p+=len(m[0])
  else:
   assert text[p] in Y.KOD;words.append(Y.KOD[text[p]]);p+=1
 words.append(1);return words
def nonline(s):return [x for x in re.findall(r'\{[0-9a-fA-F]+(?::[0-9a-fA-F]+)?\}|<U\+[0-9A-Fa-f]{4}>',s) if x!='{03}']
def verify_extra(Y,kay,root=ROOT):
 import etiket_el
 ss=kay/'files/SS/eng';total=changed=invariant=0;item_hash=set()
 for (name,i),(catalog,lang) in TARGETS.items():
  src=(ss/name).read_bytes();dst=(Y.HEDEF_FILES/'SS/eng'/name).read_bytes()
  ft,a=dat(src);gt,b=dat(dst);assert ft==gt and ft[i]==b'MDT\0'
  for j in range(len(a)):
   # Original radio groups are separately verified by dogrula.py
   if (name,j) in ss_inventory_dogrula.TARGETS:
    assert ss_inventory_dogrula.verify_member(src,dst,name,j,root)
   elif j!=i and not (name=='ss_file.dat' and 6<=j<=29):assert a[j]==b[j] or etiket_el.yalniz_etiket(a[j],b[j]),(name,j)
  old,new=a[i],b[i];rr=list(csv.DictReader((root/'ceviri'/catalog).open(encoding='utf-8-sig',newline='')))
  assert all(r['source_sha256']==sha(old) and int(r['row'])==j for j,r in enumerate(rr))
  if lang>=0:
   A=langparts(old);B=langparts(new)
   assert all(x==y for j,(x,y) in enumerate(zip(A,B)) if j!=lang)
   old,new=A[lang],B[lang]
  ma,ra=mdt(old,Y);mb,rb=mdt(new,Y);assert ma==mb and len(ra)==len(rb)==len(rr)
  assert Y.metin_coz(old,0,len(rr))==[r['EN'] for r in rr]
  newtext=Y.metin_coz(new,0,len(rr))
  for j,(r,(ar,aw),(br,bw)) in enumerate(zip(rr,ra,rb)):
   assert r['TR'] and sha(ar)==r['raw_sha256'] and nonline(r['EN'])==nonline(r['TR'])
   if r['TR']==r['EN']:
    assert aw==bw and br.startswith(ar) and all(x==0 for x in br[len(ar):]);invariant+=1
   else:
    assert bw==expected(Y,r['TR']) and newtext[j]==r['TR'].replace(chr(39),chr(0x2019));changed+=1
   total+=1
  if catalog=='extra_item.csv':item_hash.add(sha(new))
  print('EXTRA HATA 0',name,'rows',len(rr),'changed',sum(r['TR']!=r['EN'] for r in rr),'source exact',sum(r['TR']==r['EN'] for r in rr))
 assert len(item_hash)==1
 return dict(physical_records=total,changed=changed,raw_preserved=invariant,unique_records=164+272+25)
