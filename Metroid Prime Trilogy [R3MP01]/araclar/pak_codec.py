"""Native PAK/STRG for Metroid Prime Trilogy, local authorized sources only."""
from pathlib import Path
import struct,collections,csv,re,hashlib,lzo,zlib
ROOT=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/R3MP01/kaynak/files'
def u(b,o):return struct.unpack_from('>I',b,o)[0]
def put(b,o,v):struct.pack_into('>I',b,o,v)
def align(x,a):return (x+a-1)//a*a
def package(b):
 if b[:4]==b'\0\3\0\5':
  n=u(b,8);o=12;names={}
  for i in range(n):
   typ,key,l=struct.unpack_from('>4sII',b,o);names[(typ,key)]=b[o+12:o+12+l].decode('ascii',errors='replace');o+=12+l
  count=u(b,o);o+=4
  rows=[struct.unpack_from('>I4sIII',b,o+20*i) for i in range(count)]
  start=0;alg=32;index=o;ver=1
 else:
  assert b[:8]==b'\0\0\0\2\0\0\0@'
  assert hashlib.md5(b[64:]).digest()==b[8:24]
  assert b[64:72]==b'\0\0\0\3STRG' and b[76:80]==b'RSHD' and b[84:88]==b'DATA'
  sz,rh,ds=struct.unpack_from('>I4xI4xI',b,72);h=128+sz;start=h+rh;assert len(b)==start+ds
  n=u(b,128);o=132;names={}
  for i in range(n):
   e=b.index(0,o);name=b[o:e].decode('ascii',errors='replace');typ,key=struct.unpack_from('>4sQ',b,e+1);names[(typ,key)]=name;o=e+13
  count=u(b,h);index=h+4;rows=[struct.unpack_from('>I4sQII',b,index+24*i) for i in range(count)];alg=64;ver=3
 assert all(x[4]+x[3]==y[4] for x,y in zip(rows,rows[1:])) and start+rows[-1][4]+rows[-1][3]==len(b)
 return ver,index,start,alg,rows,names
def chunk_lzo(ch,total):
 out=bytearray();q=0
 while len(out)<total:
  s=struct.unpack_from('>h',ch,q)[0];q+=2
  if s<0:out.extend(ch[q:q-s]);q-=s
  elif s>0:out.extend(lzo.decompress(ch[q:q+s],False,min(16384,total-len(out))));q+=s
  else:raise ValueError('zero lzo block')
 assert len(out)==total
 return bytes(out),q
def decompress(data,ver):
 if ver==1:
  n=u(data,0)
  if data[4]==0x78 and ((data[4]<<8)|data[5])%31==0:
   out=zlib.decompress(data[4:]);assert len(out)==n;return out
  out,q=chunk_lzo(data[4:],n);return out
 assert data[:4]==b'CMPD';n=u(data,4);p=8+n*8;out=bytearray()
 for j in range(n):
  c,l=struct.unpack_from('>II',data,8+j*8);c&=0xffffff;ch=data[p:p+c];p+=c
  if c==l:out+=ch
  else:
   z,q=chunk_lzo(ch,l);assert q==c;out+=z
 return bytes(out)
def extract_member(b,info,i):
 ver,_,start,_,rows,_=info
 comp,typ,aid,size,off=rows[i];d=b[start+off:start+off+size]
 return decompress(d,ver) if comp else d
def pack(b,mods):
 info=package(b);ver,index,start,al,rows,names=info;first=start+rows[0][4];out=bytearray(b[:first])
 for i,r in enumerate(rows):
  comp,typ,key,size,off=r
  d=b[start+off:start+off+size] if i not in mods else mods[i]
  if i in mods:
   comp=0;d+=b'\xff'*(-len(d)%al)
  if ver==1:struct.pack_into('>I4sIII',out,index+20*i,comp,typ,key,len(d),len(out)-start)
  else:struct.pack_into('>I4sQII',out,index+24*i,comp,typ,key,len(d),len(out)-start)
  out.extend(d)
 if ver==3:
  put(out,88,len(out)-start);out[8:24]=hashlib.md5(out[64:]).digest()
 return bytes(out)
def parse_strg(d):
 assert d[:4]==b'\x87eC!';v,n,c=struct.unpack_from('>III',d,4);languages=[]
 if v in (0,1):
  step=8 if v==0 else 12;pos=16;h=pos+step*n
  if v==1:h+=8+u(d,h+4)
  for j in range(n):
   off=pos+j*step;lang=d[off:off+4].decode('ascii');q=h+u(d,off+4)
   l=u(d,q)+4 if v==0 else u(d,off+8)
   raw=d[q:q+l];z=4 if v==0 else 0;body=raw[z:];ss=[]
   for i in range(c):
    a=u(body,i*4);e=a
    assert c*4<=a<len(body)
    while e+2<=len(body) and body[e:e+2]!=b'\0\0':e+=2
    assert e+2<=len(body);ss.append(body[a:e].decode('utf-16-be'))
   languages.append((lang,ss,raw))
  return v,n,c,h,languages
 assert v==3
 size=u(d,20);p=24+size;h=p+n*4;base=h+(c+1)*4*n
 for j in range(n):
  lang=d[p+j*4:p+j*4+4].decode('ascii');q=h+j*4*(c+1);size=u(d,q);ss=[];offs=[];lengths=[]
  for i in range(c):
   o=u(d,q+4+i*4);l=u(d,base+o);z=d[base+o+4:base+o+4+l]
   assert len(z)==l and z[-1:]==b'\0';ss.append(z[:-1].decode('utf-8'));offs.append(o);lengths.append(l)
  assert size==sum(lengths)
  languages.append((lang,ss,offs))
 return v,n,c,base,languages
def strg_patch(d,mapping):
 v,n,c,h,langs=parse_strg(d);new=[mapping.get(s,s) for lang,ss,_ in langs if lang=='ENGL' for s in ss]
 old=next(ss for lang,ss,_ in langs if lang=='ENGL')
 if new==old:return d
 if v in (0,1):
  out=bytearray(d[:h]);pos=16;step=8 if v==0 else 12
  for j,(lang,ss,orig) in enumerate(langs):
   if lang=='ENGL':
    b=bytearray(4*c)
    for i,s in enumerate(new):
     put(b,i*4,len(b));b+=s.encode('utf-16-be')+b'\0\0'
    orig=(struct.pack('>I',len(b))+b) if v==0 else bytes(b)
   put(out,pos+step*j+4,len(out)-h)
   if v==1:put(out,pos+step*j+8,len(orig))
   out+=orig
  return bytes(out)
 # V3 offsets are relative to one shared UTF-8 pool. Keep existing pool and all
 # other languages exactly; append new text records and only change English pointers.
 out=bytearray(d)
 for j,(lang,ss,offs) in enumerate(langs):
  if lang!='ENGL':continue
  q=h-(c+1)*4*n+j*(c+1)*4
  total=0
  for i,t in enumerate(new):
   enc=t.encode('utf-8')+b'\0';total+=len(enc)
   if t!=ss[i]:
    put(out,q+4+i*4,len(out)-h);out+=struct.pack('>I',len(enc))+enc
  put(out,q,total)
 return bytes(out)
def controls(s):return re.findall(r'&[^;\r\n]*;|<[^<>]*>|\{[^{}]*\}|#[0-9]+|[\[\]]|%[0-9]*[sdifuxXc%]|\\[nrt]|[\r\n\t]',s)
PAKS=(
'fe/GuiDVD.PAK','fe/GuiNAND.PAK','fe/InGameDVD.PAK','fe/InGameNAND.PAK','fe/MiscData.pak',
'MP1/GGuiSys.pak','MP1/MiscData.pak','MP1/NoARAM.pak','MP1/RS5.pak','MP1/Strings.pak',
'MP2/FrontEnd.pak','MP2/GGuiSys.pak','MP2/LogBook.pak','MP2/MiscData.pak','MP2/NoARAM.pak','MP2/RS5.PAK','MP2/Strings.pak',
'MP3/GuiDVD.PAK','MP3/GuiNAND.PAK','MP3/InGameDVD.PAK','MP3/InGameNAND.PAK','MP3/Logbook.PAK','MP3/MiscData.pak','MP3/RS5.PAK','MP3/Worlds.pak')
def paths():return list(PAKS)
def fst_paths():
 b=(S.parent/'sys/fst.bin').read_bytes();n=u(b,8);stack=[('',n)];out=set()
 for i in range(1,n):
  while i>=stack[-1][1]:stack.pop()
  a,o,z=struct.unpack_from('>III',b,i*12);q=12*n+(a&0xffffff)
  name=b[q:b.index(0,q)].decode('ascii');path=stack[-1][0]+'/'+name
  if a>>24:stack.append((path,z))
  else:out.add(path)
 return out
def catalog():
 rows=inventory();files=[ROOT/'ceviri/metin.csv'];got=[]
 for f in files:
  with f.open(encoding='utf-8-sig',newline='') as h:got.extend(csv.DictReader(h))
 assert len(got)==len(rows)
 result={}
 for old,r in zip(rows,got):
  assert {k:str(v) for k,v in old.items() if k!='TR'}=={k:v for k,v in r.items() if k!='TR'},r.get('id')
  tr=r['TR'] or r['EN'];assert controls(tr)==controls(r['EN']),r['id']
  result[r['EN']]=tr
 return result,got
def strings():
 for path in paths():
  b=(S/path).read_bytes();info=package(b);rows=info[4];names=info[5]
  for i,r in enumerate(rows):
   if r[1]!=b'STRG':continue
   d=extract_member(b,info,i)
   try: v,n,c,h,langs=parse_strg(d)
   except Exception as e:
    raise ValueError((path,i,hex(r[2]),str(e))) from e
   yield path,i,r,names.get((r[1],r[2]),''),d,langs
def inventory():
 out=collections.OrderedDict()
 for path,i,r,name,d,langs in strings():
  ll={lang:ss for lang,ss,_ in langs}
  if 'ENGL' not in ll:continue
  for j,s in enumerate(ll['ENGL']):
   row=out.setdefault(s,{'pak':path,'member':i,'asset':f'{r[2]:x}','name':name,'index':j,'occ':0,'EN':s,'FR':ll.get('FREN',['']*len(ll['ENGL']))[j],'DE':ll.get('GERM',['']*len(ll['ENGL']))[j],'TR':''})
   row['occ']+=1
 return [{'id':i,**r} for i,r in enumerate(out.values())]
def export():
 rows=inventory();folder=ROOT/'ceviri';folder.mkdir(exist_ok=True)
 f=folder/'metin.csv'
 with f.open('x',encoding='utf-8',newline='') as o:
  w=csv.DictWriter(o,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print('unique',len(rows),'uses',sum(r['occ'] for r in rows),'empty',sum(not r['EN'].strip() for r in rows))
if __name__=='__main__':export()

