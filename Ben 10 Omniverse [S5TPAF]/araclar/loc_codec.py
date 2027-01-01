"""Vicious Cycle Wii LOC: chunked raw/LZF and fixed-size UTF16BE localized records."""
from pathlib import Path
import struct,re,collections,csv,hashlib,sys
GAME=Path(__file__).resolve().parents[1]
ROOT=Path.home()/'AppData/Local/Temp/opencode/wii/S5TPAF/kaynak'
MAGIC=bytes.fromhex('2fa9c056cd332e57')
MARK=bytes.fromhex('00000087bbbbbbbb')
CONTROL=re.compile(r'\{[^}]*\}|<[^>]*>|\r\n|\r|\n|¡+|%[a-zA-Z]')

# UTF16 text uses native font_tr additions; no transliteration.
def lzf(b):
 o=bytearray();i=0
 while i<len(b):
  c=b[i];i+=1
  if c<32:
   n=c+1;assert i+n<=len(b);o.extend(b[i:i+n]);i+=n
  else:
   n=c>>5;off=(c&31)<<8
   if n==7:n+=b[i];i+=1
   off+=b[i]+1;i+=1
   assert off<=len(o)
   for j in range(n+2):o.append(o[-off])
 return bytes(o)
def chunks(b):
 assert b[:8]==MAGIC
 size,n=struct.unpack_from('>2I',b,8);offs=struct.unpack_from('>'+str(n)+'I',b,16)
 assert offs[0]&0x7fffffff==16+4*n and offs[-1]==len(b)
 out=[]
 for a,z in zip(offs,offs[1:]):
  raw=b[a&0x7fffffff:z&0x7fffffff];d=raw if a&0x80000000 else lzf(raw)
  assert len(d)==min(32768,size-len(out)*32768)
  out.append((d,raw,bool(a&0x80000000)))
 assert sum(len(x[0]) for x in out)==size
 return out
def unpack(b):return b''.join(c[0] for c in chunks(b))
def compress(d):
 """Greedy LZF encoder; literal runs 1-32, matches 3-264, distance 1-8192."""
 out=bytearray();pending=bytearray();recent={};i=0
 def flush():
  if pending:out.append(len(pending)-1);out.extend(pending);pending.clear()
 def put(k):
  if k+3<=len(d):recent[d[k:k+3]]=k
 while i<len(d):
  j=recent.get(d[i:i+3],-1);n=0
  if j>=0 and 0<i-j<=8192:
   n=3
   while n<264 and i+n<len(d) and d[i+n]==d[j+n]:n+=1
  if n>=3:
   flush();dist=i-j-1;m=n-2;out.append((min(m,7)<<5)|(dist>>8))
   if m>=7:out.append(m-7)
   out.append(dist&255)
   for k in range(i,i+n):put(k)
   i+=n
  else:
   pending.append(d[i]);put(i);i+=1
   if len(pending)==32:flush()
 flush()
 b=bytes(out);assert lzf(b)==d
 return b
def pack(original,data):
 cc=chunks(original);assert len(data)==sum(len(c[0]) for c in cc)
 off=16+4*(len(cc)+1);offsets=[];out=[]
 for i,(old,raw,flag) in enumerate(cc):
  new=bytes(data[i*32768:(i+1)*32768])
  if new!=old:
   encoded=compress(new)
   # Native .gam confirms raw-block flag when compression is not useful.
   raw,flag=(encoded,False) if len(encoded)<len(new) else (new,True)
  offsets.append(off|(0x80000000 if flag else 0));out.append(raw);off+=len(raw)
 offsets.append(off)
 b=MAGIC+struct.pack('>II',len(data),len(offsets))+struct.pack('>'+str(len(offsets))+'I',*offsets)+b''.join(out)
 assert unpack(b)==data
 return b
def records(d):
 assert d[:4]==bytes.fromhex('faaff aaf'.replace(' ',''))
 for m in re.finditer(re.escape(MARK),d):
  i=m.start();end,typ,n=struct.unpack_from('>3I',d,i+8);start=i+20;stop=start+2*n
  if n==0:continue
  assert typ==5 and n>=1 and start<=stop<=end<=len(d) and d[stop-2:stop]==b'\0\0' and d[end:end+4]==b'\xbe'*4
  s=d[start:stop-2].decode('utf-16be');assert '\0' not in s
  yield start,stop-2,s

# Native short regular UI records have 24 bytes of metadata plus 0 or
# 2 alignment padding bytes. The four retail PAL locales give independent
# examples of longer strings using the same metadata and a zero-byte pad.
SHORT_META=bytes.fromhex("ffffffff00000000ffffffff0000000000000000")
def tail_record(d,a,z):
 end=struct.unpack_from(">I",d,a-12)[0]
 tail=d[z+2:end]
 if len(tail) not in (24,26) or tail[4:24]!=SHORT_META or tail[24:]!=b"\0"*(len(tail)-24):
  return None
 return end,tail[:24],len(tail)-24

def pad_proven(file,d,a,z,t):
 info=tail_record(d,a,z)
 if info is None or info[2]!=2: return False
 _,meta,_=info
 original=(z-a)//2
 # A retail locale matching the *entire* 24 byte metadata (including hash
 # and ordinal) has one or more additional UTF16 units with no pad.
 for lang in ("fre","ger","ita","spa"):
  alt=file.parent.parent/lang/file.name
  data=unpack(alt.read_bytes())
  for x,y,_ in records(data):
   q=tail_record(data,x,y)
   if q and q[1]==meta and q[2]==0 and (y-x)//2>original:return True
 return False

def files():return sorted(ROOT.glob('files/**/eng/*.loc'))
def export_rows():
 unique={};counts=collections.Counter()
 for p in files():
  rel=p.relative_to(ROOT).as_posix()
  for a,z,s in records(unpack(p.read_bytes())):
   if s not in unique:unique[s]={'dosya':rel,'offset':a,'max_chars':(z-a)//2,'adet':0,'EN':s,'TR':''}
   unique[s]['adet']+=1
   counts[s]+=1
 return [{'id':i,**r} for i,r in enumerate(unique.values())]
def export():
 rows=export_rows();out=GAME/'ceviri';out.mkdir(exist_ok=True)
 path=out/'metin.csv';assert not path.exists()
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 print('unique',len(rows),'physical',sum(r['adet'] for r in rows))
if __name__=='__main__':export()

