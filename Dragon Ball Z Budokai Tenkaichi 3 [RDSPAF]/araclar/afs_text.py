from pathlib import Path
import struct,csv,collections,hashlib,re
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RDSPAF/kaynak/files/wzs3eu1.afs'
CTRL=re.compile(r"[\r\n\t♪\u3000]|%(?:[0-9]+\$)?[-+0#.\d]*[sdifuxXc%]")
def entries(f):
 f.seek(0);magic,n=struct.unpack('<4sI',f.read(8));assert magic==b'AFS\0' and n==4039
 raw=f.read((n+1)*8);o,l=struct.unpack_from('<II',raw,n*8);assert l==n*48;f.seek(o);info=f.read(l);out=[]
 for i in range(n):
  a,z=struct.unpack_from('<II',raw,i*8);name=info[48*i:48*i+32].split(b'\0')[0].decode('ascii','replace');out.append((name,a,z))
 return out

def bank(raw):
 n=struct.unpack_from('<I',raw)[0];assert n==300;offsets=struct.unpack_from('<'+'I'*n,raw,4)+(len(raw),);assert offsets[0]==1216 and all(b>a and a%64==0 and b%64==0 for a,b in zip(offsets,offsets[1:]))
 for i,(a,b) in enumerate(zip(offsets,offsets[1:])):
  s=raw[a:b];assert s[:2]==b'\xff\xfe';txt=s[2:].decode('utf-16le').rstrip('\0');assert '\0' not in txt and s[2+len(txt.encode('utf-16le')):]==bytes(b-a-2-len(txt.encode('utf-16le'))) and len(txt.encode('utf-16le'))<=b-a-4
  yield i,a,b,txt

def source_rows(path=SOURCE):
 out=collections.OrderedDict()
 with path.open('rb') as f:
  ee=entries(f)
  for m in range(655,705):
   name,o,z=ee[m];assert name==f'TXT-UK-B-{m-655:02}-0';f.seek(o);raw=f.read(z)
   for j,a,b,txt in bank(raw):
    if not txt:continue
    r=out.setdefault(txt,dict(member=m,record=j,count=0,max_chars=(b-a-4)//2,EN=txt,TR=''));r['count']+=1;r['max_chars']=min(r['max_chars'],(b-a-4)//2)
 return [dict(id=i,**r) for i,r in enumerate(out.values())]

def export():
 rows=source_rows()
 p=ROOT/'ceviri/metin.csv';assert not p.exists()
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(len(rows),sum(r['count'] for r in rows))
if __name__=='__main__':export()
