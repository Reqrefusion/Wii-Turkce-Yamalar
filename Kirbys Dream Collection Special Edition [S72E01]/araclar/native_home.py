"""Native launcher and separate VC emulator HOME; no ROM changes."""
import csv,io,struct,json,subprocess,hashlib
from pathlib import Path
from home_codec import render,u8_patch,sha,ROOT
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/native_ui'
def tables(name):
 return list(csv.DictReader((ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='')))
def inventory():
 return json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
def acquire():
 if all((SOURCE/'files'/p).is_file() for p in inventory()) and (SOURCE/'sys/fst.bin').is_file():return
 SOURCE.mkdir(parents=True,exist_ok=True)
 import yama_uret as Y
 cmd=[str(Y.WIT),'extract',str(Y.WBFS),'--dest',str(SOURCE),'--overwrite','--files','+/sys/fst.bin']
 for p in inventory():cmd+=['--files','+/files/'+p]
 subprocess.run(cmd,check=True)
def decode10(b):
 assert b[0]==16
 length=int.from_bytes(b[1:4],'little'); out=bytearray();i=4
 while len(out)<length:
  flags=b[i];i+=1
  for j in range(8):
   if len(out)==length:break
   if flags&(128>>j):
    x=int.from_bytes(b[i:i+2],'big');i+=2;n=(x>>12)+3;dist=(x&4095)+1
    assert dist<=len(out) and len(out)+n<=length
    for _ in range(n):out.append(out[-dist])
   else:out.append(b[i]);i+=1
 assert not any(b[i:])
 return bytes(out)
def encode10(b):
 out=bytearray(bytes([16])+len(b).to_bytes(3,'little'));i=0;cache={}
 while i<len(b):
  flags=0;chunk=bytearray()
  for j in range(8):
   if i==len(b):break
   at=cache.get(b[i:i+3],-10000); n=0
   if len(b)-i>=3 and i-at<=4096:
    while n<min(18,len(b)-i) and b[at+n]==b[i+n]:n+=1
   if n>=3:
    flags|=128>>j;chunk+=((n-3)<<12|i-at-1).to_bytes(2,'big')
   else:n=1;chunk.append(b[i])
   for k in range(i,i+n):cache[b[k:k+3]]=k
   i+=n
  out.append(flags);out+=chunk
 out+=b'\0'*(-len(out)%4);return bytes(out)
def csvrows(b):
 assert b[:2]==b'\xfe\xff'
 return list(csv.reader(io.StringIO(b[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def csv_update(path,b):
 rows=csvrows(b);text=b[2:].decode('utf-16be');spec=[r for r in tables('home.csv') if r['path']==path]
 assert len(rows)==len(spec)
 for row,r in zip(rows,spec):
  en,tr=r['EN'],r['TR'];assert row[1]==en and en.count('\r\n')==tr.count('\r\n')
  needle='"'+en+'"';assert needle in text;text=text.replace(needle,'"'+tr+'"',1);row[1]=tr
 result=b'\xfe\xff'+text.encode('utf-16be');assert csvrows(result)==rows
 return result
def arc_update(path,b):
 spec={r['member']:r for r in tables('home_grafik.csv') if r['path']==path}
 root=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,root+8)[0];names=root+n*12
 out=bytearray(b);seen=set()
 for i in range(1,n):
  t,o,l=struct.unpack_from('>III',b,root+i*12)
  if t>>24:continue
  pos=names+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii')
  if name not in spec:continue
  r=spec[name];raw=b[o:o+l];assert sha(raw)==r['sha']
  out[o:o+l]=render(raw,r['TR']);seen.add(name)
 assert seen==spec.keys()
 return u8_patch(bytes(out),''.join(r['TR'] for r in tables('home.csv')))
def build(yama):
 acquire()
 for path,digest in inventory().items():
  b=(SOURCE/'files'/path).read_bytes();assert sha(b)==digest
  if path.endswith('.csv'):out=csv_update(path,b)
  elif 'LZ77_' in path:
   raw=arc_update(path,decode10(b));out=encode10(raw);assert decode10(out)==raw
  else:out=arc_update(path,b)
  dest=yama/'riivolution/S72E01/files'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out)
