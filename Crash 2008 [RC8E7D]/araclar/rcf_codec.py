from pathlib import Path
import mmap,struct,csv,collections,re
G=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RC8E7D/kaynak/files/default.rcf'
def U(b,o):return struct.unpack_from('<I',b,o)[0]
def entries(b):
 off,n=struct.unpack_from('>I',b,44)[0],struct.unpack_from('>I',b,56)[0]; assert off>=60+12*n
 pos=off+8; names=[]
 for i in range(n):
  ln=U(b,pos+12);pos+=16;assert 0<ln<300;names.append(b[pos:pos+ln].rstrip(b'\0').decode('ascii'));pos+=ln+3
 assert pos==off+struct.unpack_from('>I',b,48)[0]
 rows=sorted((o,z,k,60+i*12) for i in range(n) for k,o,z in [struct.unpack_from('>III',b,60+i*12)])
 assert all(o%2048==0 and o+z<=len(b) for o,z,k,t in rows)
 return [(name,o,z,k,t) for name,(o,z,k,t) in zip(names,rows)]
def chunks(b,o,end):
 while o<end:
  id,s,t=struct.unpack_from('<III',b,o); assert 12<=s<=t<=end-o,(hex(o),hex(id),s,t,end-o)
  yield id,o,s,t; o+=t
 assert o==end

def walk(b,o,end):
 for id,p,s,t in chunks(b,o,end):
  yield id,p,s,t
  yield from walk(b,p+s,p+t)

def language(b,o,s):
 n=b[o+12]; name=b[o+13:o+13+n].rstrip(b'\0').decode('ascii'); p=o+13+n; lang=chr(b[p]); count,mod,z=struct.unpack_from('<3I',b,p+1); q=p+13;r=q+8*count
 assert r+z==o+s and mod==65599
 hashes=struct.unpack_from('<%dI'%count,b,q); offsets=struct.unpack_from('<%dI'%count,b,q+4*count)
 data=b[r:r+z]; texts=[]
 for j,k in enumerate(offsets):
  assert k%2==0 and k<z
  l=k
  while l+2<=z and data[l:l+2]!=b'\0\0':l+=2
  assert l+2<=z
  texts.append(data[k:l].decode('utf-16-le'))
 return name,lang,hashes,offsets,texts,r,z

def all_text(b):
 rows={}; occ=[]; members=[]
 for name,o,z,key,t in entries(b):
  if not name.endswith('.p3d') or name.startswith('sound\\'):continue
  try:
   for id,p,s,c in walk(b,o,o+z):
    if id!=0x1800d:continue
    langs={}
    for ci,q,ss,tt in chunks(b,p+s,p+c):
     assert ci==0x1800e and ss==tt
     nm,lg,hs,offs,txt,r,l=language(b,q,ss); langs[lg]=(nm,hs,txt,q,ss)
    if 'E' not in langs:continue
    nm,hs,txt,q,ss=langs['E'];
    for i,(h,en) in enumerate(zip(hs,txt)):
     row=rows.setdefault(en,{'key':f'{nm}:{h:04x}','EN':en,'DE':'','FR':'','ES':'','IT':'','TR':en if not en.strip() else ''})
     for lg,k in [('G','DE'),('F','FR'),('S','ES'),('I','IT')]:
      if lg in langs:
       _,hh,tx,_,_=langs[lg]; assert hh==hs
       if not row[k]:row[k]=tx[i]
     occ.append((name,q-o,i,en))
    members.append((name,q-o,ss,len(txt)))
  except AssertionError as e:raise ValueError((name,e)) from e
 return list(rows.values()),occ,members
if __name__=='__main__':
 with SRC.open('rb') as h, mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as b: rows,occ,mem=all_text(b)
 print('ROWS',len(rows),'OCC',len(occ),'members',mem)
 print('special',collections.Counter(c for r in rows for c in r['EN'] if ord(c)>126 or ord(c)<32))
 out=G/'ceviri';out.mkdir(exist_ok=True)
 p=out/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
