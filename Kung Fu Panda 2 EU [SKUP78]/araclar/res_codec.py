from pathlib import Path
import csv,re,struct,collections,hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SKUP78/kaynak/files'
PAT=re.compile(r'(?m)^([A-Za-z0-9_]+)=\s*\{\s*text\s*=\s*"((?:\\.|[^"\\])*)"')
# Strict order of real Lua escapes and runtime markup / numeric placeholders.
CTR=re.compile(r'\\.|<[^<>]*>|\{[^{}]*\}|\[[^\[\]]*\]|%(?:\d+\$)?[-+#0]*\d*(?:\.\d+)?[A-Za-z%]|[\r\n\t]')
def controls(s):return CTR.findall(s)
def load(data):
 base,logical,directory=struct.unpack_from('>III',data,12)
 assert data[:4]==b'res\n' and base==96 and directory%32==0
 assert struct.unpack_from('>I',data,44)[0]==directory
 n=struct.unpack_from('>I',data,directory)[0];assert n==2540
 arr=[struct.unpack_from('>4s5I',data,directory+8+24*i) for i in range(n)]
 assert arr[-1][1]+arr[-1][2]==logical
 assert all(o%al==0 and al==32 for _,o,l,al,rel,c in arr)
 assert all(x[1]+x[2]<=y[1] for x,y in zip(arr,arr[1:]))
 payload=[data[base+o:base+o+l] for typ,o,l,al,rel,c in arr]
 offsets={base+a[1]:i for i,a in enumerate(arr)}
 ib=base+arr[1][1];m=struct.unpack_from('>I',data,ib)[0];assert m==2538 and len(payload[1])==8+12*m
 names={}
 for j in range(m):
  a=ib+8+12*j;path,typ,off=struct.unpack_from('>i4si',data,a);path+=a
  i=offsets[a+8+off];assert arr[i][0]==typ
  names[i]=data[path:data.index(b'\0',path)].decode('ascii')
 assert set(names)==set(range(2,n))
 return base,directory,arr,payload,names
def lua_text(d):
 n,flag=struct.unpack_from('>II',d)
 assert n+8==len(d) and flag==4 and d[8:11]==b'\xef\xbb\xbf'
 return d[11:].decode('utf-8')
def lua_binary(text):
 raw=b'\xef\xbb\xbf'+text.encode('utf-8')
 return struct.pack('>II',len(raw),4)+raw
def files(data):
 _,_,arr,payload,names=load(data)
 return {names[i]:(i,lua_text(payload[i])) for i,r in enumerate(arr) if r[0]==b'lua!'}
def refs(data):
 out=collections.OrderedDict()
 for name,(i,text) in files(data).items():
  for m in PAT.finditer(text):
   out.setdefault(m[2],[]).append((name,m[1]))
 return out
def source_rows(source=SOURCE):
 raw=(source/'loc/eng.res').read_bytes();en=refs(raw)
 oth={}
 for lang in ('fre','ger'):
  data=(source/f'loc/{lang}.res').read_bytes()
  oth[lang]={(name,m[1]):m[2] for name,(_,text) in files(data).items() for m in PAT.finditer(text)}
 return [{'id':i,'adet':len(rr),'dosya':rr[0][0],'key':rr[0][1],'EN':s,'FR':oth['fre'].get(rr[0],''),'DE':oth['ger'].get(rr[0],''),'TR':''} for i,(s,rr) in enumerate(en.items())]
def export(source=SOURCE):
 r=source_rows(source);folder=ROOT/'ceviri';folder.mkdir(exist_ok=True)
 dest=folder/'metin.csv';assert not dest.exists()
 with dest.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
 print('unique',len(r),'uses',sum(x['adet'] for x in r),'empty',sum(not x['EN'].strip() for x in r))
if __name__=='__main__':export()


def repack(data,changes):
 base,di,arr,old,names=load(data)
 new=[changes.get(i,d) for i,d in enumerate(old)]
 assert not set(changes)-set(names)
 out=bytearray(data[:base]);newarr=[]
 for i,(typ,o,l,al,rel,c) in enumerate(arr):
  assert len(out)%al==0
  newarr.append((typ,len(out)-base,len(new[i]),al,rel,c))
  out.extend(new[i])
  if i<len(arr)-1:out.extend(b'\0'*(-len(out)%al))
 logical=len(out)-base
 out.extend(b'\0'*(-len(out)%32));newdi=len(out)
 # Relocate native index's per-resource relative data pointers only.
 ib=base+arr[1][1];ibnew=base+newarr[1][1]
 offsets={base+a[1]:i for i,a in enumerate(arr)}
 n=struct.unpack_from('>I',data,ib)[0]
 for j in range(n):
  a=ib+8+12*j
  oldoffset=struct.unpack_from('>i',data,a+8)[0];idx=offsets[a+8+oldoffset]
  at=ibnew+8+12*j
  struct.pack_into('>i',out,at+8,base+newarr[idx][1]-(at+8))
 # Header duplicates and directory.
 struct.pack_into('>II',out,16,logical,newdi)
 struct.pack_into('>I',out,44,newdi)
 out.extend(data[di:di+8])
 for a in newarr:out.extend(struct.pack('>4s5I',*a))
 out.extend(data[di+8+24*len(arr):])
 result=bytes(out)
 _,_,actual,pp,nn=load(result)
 assert nn==names and actual==newarr
 for i,(a,b) in enumerate(zip(old,pp)):
  if i!=1:assert b==changes.get(i,a)
 return result
def tr_map(source=SOURCE):
 canonical=source_rows(source)
 translated=[]
 for f in [ROOT/'ceviri/metin.csv']:
  translated.extend(csv.DictReader(f.open(encoding='utf-8-sig')))
 assert len(translated)==len(canonical)
 out={}
 for e,r in zip(canonical,translated):
  assert {k:str(v) for k,v in e.items() if k!='TR'}=={k:v for k,v in r.items() if k!='TR'},r['id']
  a,b=r['EN'],r['TR']
  assert bool(a.strip())==bool(b.strip()) and controls(a)==controls(b),(r['id'],a,b)
  assert not re.search(r'(?<!\\)"',b),(r['id'],b)
  out[a]=b
 return out
def text_patch(data,mapping):
 changes={}
 for name,(i,text) in files(data).items():
  def replace(m):
   original=m[2];start=m.start(2)-m.start();end=m.end(2)-m.start()
   return m[0][:start]+mapping[original]+m[0][end:]
  after=PAT.sub(replace,text)
  if after!=text:changes[i]=lua_binary(after)
 return changes

