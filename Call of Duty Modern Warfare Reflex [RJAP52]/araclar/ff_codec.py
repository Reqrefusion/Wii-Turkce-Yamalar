"""Modern Warfare Wii FastFile 0x1A2: native localize asset run parser and exact-capacity encoding."""
from pathlib import Path
import struct,zlib,itertools,re,collections,csv,json,hashlib
G=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RJAP52/kaynak/files/english'
KEY=re.compile(rb'[A-Za-z_][A-Za-z_0-9./ -]{1,200}\Z');MAGIC=b'IWffu100\x00\x00\x01\xa2';TRC=dict(zip('ğĞıİşŞ',[0xcb,0xd5,0xcc,0xcd,0xe0,0xc3]));TOKEN=re.compile(r'⟦([0-9A-F]{2})⟧');CTR=re.compile(r'⟦[0-9A-F]{2}⟧|\r\n|\r|\n|\t|&&\d+|\^[0-9]|%(?:\d+\$)?[-+0 #]*\d*(?:\.\d+)?[a-zA-Z%]|\[(?:Press\{\[)?(?:anim|limit|Press)?\{[^}]+\}\]')
def unpack(b):
 assert b[:12]==MAGIC;d=zlib.decompressobj();z=d.decompress(b[12:])+d.flush();assert d.eof and not any(d.unused_data) and len(b)%32==0;assert struct.unpack_from('>I',z,0)[0]+40==len(z);return z

def pack(z):
 b=MAGIC+zlib.compress(z,9);return b+bytes((-len(b))%32)

def asset_runs(z):
 n,a=struct.unpack_from('>I',z,40)[0],struct.unpack_from('>I',z,48)[0];q=56+4*n
 for x in struct.unpack_from(f'>{n}I',z,56):
  assert x in (0,0xffffffff)
  if x==0xffffffff:q=z.index(b'\0',q)+1
 t=[]
 for i in range(a):
  k,v=struct.unpack_from('>II',z,q+i*8);assert (v==0xffffffff or v&0xe0000000==0x80000000) and k<128;t.append(k)
 return q+a*8,[len(list(v)) for k,v in itertools.groupby(t) if k==23],t

def rec(z,p):
 if p<0 or p+8>len(z):return None
 a,b=struct.unpack_from('>II',z,p);q=p+8;v=None;k=None;vo=None
 if a==0xffffffff:
  e=z.find(b'\0',q,q+65536)
  if e<0:return None
  v=z[q:e];vo=q;q=e+1
 elif a&0xe0000000!=0x80000000 and a!=0:return None
 if b==0xffffffff:
  e=z.find(b'\0',q,q+201)
  if e<0 or not KEY.fullmatch(z[q:e]):return None
  k=z[q:e].decode('ascii');q=e+1
 elif b&0xe0000000!=0x80000000:return None
 return q,k,v,a,b,p,vo

def locate(z):
 start,expected,t=asset_runs(z);pos=start;found=[];rs=[]
 while pos<len(z) and len(found)<len(expected):
  h=z.find(b'\xff'*4,pos)
  if h<0:break
  for q in (max(start,h-4),h):
   r=rec(z,q)
   if r and (r[1] or r[2] is not None):break
  else:pos=h+1;continue
  st=q;recs=[]
  while r:recs.append(r);q=r[0];r=rec(z,q)
  want=expected[len(found)]
  # Native length anchors: a zero-row/zero-column string table immediately before the final MP run can look like a localize record.
  if len(recs)==want+1 and recs[0][1]=='mp/challengetable_tier17.csv' and recs[0][2] is None and z[st-8:st]==b'\xff'*4+b'\0'*4:
   recs=recs[1:];st=recs[0][5]
  # Following type 24 non-localize asset in common_mp starts with a fake binary value; count from type table is authoritative.
  if len(recs)==want+1 and recs[-1][1] is None and recs[-1][2]==b'\x80\x01%\xb9':recs=recs[:-1]
  if len(recs)==want:
   found.append((st,len(recs)));rs+=recs
  pos=max(h+1,q)
 assert len(found)==len(expected),(expected,found)
 assert sum(expected)==len(rs)
 return found,rs

def decode(v):
 # Button/control byte escapes are human-readable, carriage returns and line feeds remain literal.
 return ''.join(f'⟦{x:02X}⟧' if (x<32 and x not in (9,10,13)) or 127<=x<160 or x==255 else chr(x) for x in v)
def encode(s):
 out=bytearray();p=0
 for m in TOKEN.finditer(s):
  out.extend(enc_text(s[p:m.start()]));out.append(int(m[1],16));p=m.end()
 return bytes(out)+enc_text(s[p:])
def enc_text(s):
 out=bytearray()
 for c in s:
  if c in TRC:out.append(TRC[c])
  else:
   assert 0<ord(c)<256,(c,hex(ord(c)))
   out.append(ord(c))
 return bytes(out)

def inventory():
 records=[];files={}
 rank=lambda p: (0 if p.name=='code_post_gfx.ff' else 1 if p.name=='code_post_gfx_mp.ff' else 2 if p.name=='common_mp.ff' else 3,p.name)
 for p in sorted(SRC.glob('*.ff'),key=rank):
  b=p.read_bytes();z=unpack(b);runs,rs=locate(z)
  if not runs:continue
  files[p.name]={'sha256':hashlib.sha256(b).hexdigest(),'runs':runs,'assets':len(rs)}
  for end,key,v,a,k,st,vo in rs:
   if v is not None:records.append((p.name,vo,key if key is not None else f'@NAME_{k:08X}',v))
  print(p.name,len(rs),sum(x[2] is not None for x in rs),flush=True)
 return files,records

def dedup(records):
 out={}
 for fn,vo,key,v in records:
  text=decode(v);assert encode(text)==v
  if text not in out:out[text]={'key':key,'EN':text,'max_bytes':len(v),'occ':0,'file':fn,'TR':''}
  r=out[text];r['occ']+=1
  if not re.search(r'[A-Za-z]',text) or 'do not translate' in text.lower() or re.fullmatch(r'(?:&&\d+|\^[0-9]|⟦[0-9A-F]{2}⟧|[^A-Za-z])+',text):r['TR']=text
 return list(out.values())
if __name__=='__main__':
 files,records=inventory();rows=dedup(records);p=G/'ceviri';p.mkdir(exist_ok=True)
 print('TOTAL',len(files),sum(x['assets'] for x in files.values()),len(records),len(rows),'prefill',sum(bool(x['TR']) or not x['EN'] for x in rows),flush=True)
 print('Controls',collections.Counter(m for r in rows for m in CTR.findall(r['EN'])).most_common(40))
 (p/'manifest.json').write_text(json.dumps(files,indent=2),encoding='utf8')
 f=p/'metin.csv';assert not f.exists()
 with f.open('w',encoding='utf-8-sig',newline='') as h:w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
