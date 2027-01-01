"""MK Armageddon native SEC and string_list codec, local source only."""
from pathlib import Path
import csv,struct,re,collections,hashlib
ROOT=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/RKMP5D/kaynak/files/art'
TARGETS={'bio_text.ssf':(0,5),'gameart.ssf':(5,),'kart.ssf':(40,),'konquest_common.ssf':(37,),'krypt.ssf':(4,),'movelist.ssf':(0,5)}
KRYPT=('kryptdata.bin','kryptdata_en.bin')
CTRL=re.compile(r'%(?:[0-9]+\$)?[-+0# .\d]*[sdifuxXc%]|[{}=+|\[\]\\~@^]|[\r\n\t]|\xa0')
def u(d,o):return struct.unpack_from('>I',d,o)[0]
def put(d,o,v):struct.pack_into('>I',d,o,v)
def align(x,a):return (x+a-1)//a*a
def entries(d):
 assert d[:4]==b'SEC ' and u(d,4)==4
 n=u(d,16)
 out=[]
 for i in range(n):
  typ,o,l,meta=struct.unpack_from('>4I',d,28+i*16)
  assert 0<=o<o+l<=len(d)
  out.append((typ,o,l,meta))
 return out
def textlist(d,encoding="cp1252"):
 assert d[:12]==bytes.fromhex('00000000000000000000000c')
 n=u(d,0x30);assert n==u(d,0x34)
 base=0x38+4*n+12;end=base+u(d,12)
 assert d[base-12:base]==b'string_list\0'
 offs=struct.unpack_from('>'+'I'*n,d,0x38)
 assert offs[0]==0 and all(a<b for a,b in zip(offs,offs[1:]))
 rows=[]
 for i,a0 in enumerate(offs):
  a=base+a0;b=base+offs[i+1] if i+1<n else end
  assert a<b<=end
  q=d.index(0,a,b);assert not any(d[q:b])
  rows.append(d[a:q].decode(encoding))
 tail=d[end:end+12+4*n]
 assert tail[:12]==bytes.fromhex('000000830104cdcd00000001')
 assert struct.unpack_from('>'+'I'*n,tail,12)==tuple(range(1,n+1))
 assert not any(d[end+len(tail):])
 return rows,base,end,tail
def pack_text(d,strings):
 old,base,end,tail=textlist(d);assert len(old)==len(strings)
 out=bytearray(d[:base]);pool=bytearray()
 for i,s in enumerate(strings):
  put(out,0x38+i*4,len(pool));pool.extend(s.encode('cp1254')+b'\0')
  pool.extend(b'\0'*(-len(pool)%4))
 put(out,12,len(pool));out.extend(pool);out.extend(tail);out.extend(b'\0'*(-len(out)%32))
 # Native decoder checks unchanged control syntax and codepage bytes via source mapping
 return bytes(out)
def krypt_rows(d,encoding="cp1252"):
 BASE=300*32;last=0;out=[]
 for i in range(300):
  r=struct.unpack_from('>8I',d,i*32);assert r[2]==i
  strings=[]
  for p in (r[4],r[7]):
   assert p==last
   end=d.index(0,BASE+p);strings.append(d[BASE+p:end].decode(encoding));last=end+1-BASE
  out.extend(strings)
 assert BASE+last==len(d)
 return out
def pack_krypt(d,ss):
 orig=krypt_rows(d);assert len(ss)==len(orig)
 out=bytearray(d[:9600]);pool=bytearray()
 for i,s in enumerate(ss):
  pos=i//2*32+(16 if i%2==0 else 28);put(out,pos,len(pool));pool.extend(s.encode('cp1254')+b'\0')
 return bytes(out)+pool
def source_rows():
 out=collections.OrderedDict()
 def add(ss,name,i):
  for j,s in enumerate(ss):
   r=out.setdefault(s,{'file':name,'member':i,'index':j,'occ':0,'EN':s,'TR':''});r['occ']+=1
 for name,ids in TARGETS.items():
  d=(S/name).read_bytes();ee=entries(d)
  for i in ids:
   t,o,l,m=ee[i];assert t==2
   add(textlist(d[o:o+l])[0],name,i)
 for name in KRYPT:add(krypt_rows((S/name).read_bytes()),name,0)
 return [{'id':i,**r} for i,r in enumerate(out.values())]
def export():
 rows=source_rows();folder=ROOT/'ceviri';folder.mkdir(exist_ok=True)
 p=folder/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print('unique',len(rows),'physical',sum(r['occ'] for r in rows))
if __name__=='__main__':export()

