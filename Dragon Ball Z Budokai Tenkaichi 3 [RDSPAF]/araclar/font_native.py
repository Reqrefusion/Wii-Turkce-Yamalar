"""Fnt5WII: 4-bit GX tiled texture packs two independent 2-bit glyph planes."""
from pathlib import Path
import struct,csv,hashlib
from PIL import Image
import native_editable as E
from afs_text import entries, CTRL

def pak(raw):
 n=struct.unpack_from('<I',raw)[0];assert n==53
 offs=struct.unpack_from('<'+'I'*n,raw,4)+(len(raw),);assert offs[0]==256 and all(a%64==b%64==0 and a<=b for a,b in zip(offs,offs[1:]))
 return offs,[raw[a:b] for a,b in zip(offs,offs[1:])]

def parse_font(f):
 assert f[:8]==b'Fnt5WII '
 off,n=struct.unpack_from('>II',f,0x14);w=1<<f[0x69];h=1<<f[0x68];assert (w,h) in [(512,128),(512,256)] and off==0x4a0+w*h//2
 data=f[0xa0:0xa0+w*h//2];rows=[struct.unpack_from('>HBBBB',f,off+i*6) for i in range(n)]
 assert all(a[0]<=b[0] for a,b in zip(rows,rows[1:])) and all(x*4+20<=w and y*4+20<=h for _,x,_,y,_ in rows)
 return off,n,w,h,data,rows

def nibble(data,w,x,y):
 o=((y//8)*(w//8)+x//8)*32+(y%8)*4+x%8//2;return (data[o]>>(0 if x%2 else 4))&15

def putpixel(data,w,x,y,v):
 o=((y//8)*(w//8)+x//8)*32+(y%8)*4+x%8//2;shift=0 if x%2 else 4;data[o]=(data[o]&~(15<<shift))|(v<<shift)

def glyph(data,w,row):
 _,x,m,y,_=row;return [[(nibble(data,w,x*4+i,y*4+j)>>(2*(m&1)))&3 for i in range(20)] for j in range(20)]

def native_glyphs(f):
 off,n,w,h,data,rows=parse_font(f);cmap={chr(r[0]):r for r in rows};missing=set('ÇĞİÖŞÜçğıöşü')-set(cmap);assert missing==set('Ğİğış')
 symbols={};
 for new,base in [('Ğ','G'),('ğ','g'),('İ','I'),('ı','i'),('ş','s')]:
  g=glyph(data,w,cmap[base]);xvals=[x for y in range(20) for x in range(20) if g[y][x]];center=(min(xvals)+max(xvals))//2
  if new in 'Ğğ':
   y0=1 if new=='Ğ' else 4
   for dy,line in enumerate([(2,0,0,0,2),(2,3,0,3,2),(0,2,3,2,0)]):
    for dx,v in enumerate(line):g[y0+dy][center-2+dx]=max(g[y0+dy][center-2+dx],v)
  elif new=='İ':
   for y in (1,2):
    for x in (center,center+1):g[y][x]=3
  elif new=='ı':
   for y in range(7):g[y]=[0]*20
  else:
   g=g[1:]+[[0]*20];ced=glyph(data,w,cmap['ç']);
   for y in (16,17,18):
    for x,v in enumerate(ced[y]):
     if v:g[y+1][x]=max(g[y+1][x],v)
  def render():
   im=Image.new('L',(20,20));im.putdata([v*85 for row in g for v in row]);return im
  im=E.get('resident_glyph',{'source_sha256':E.sha(f),'code':ord(new),'donor':list(cmap[base]),'metric':[cmap[base][2]|1,40 if ord(new)==0x15f else cmap[base][4]]},render)
  values=list(im.getdata());assert all(x%85==0 for x in values);g=[[x//85 for x in values[j:j+20]] for j in range(0,400,20)]
  symbols[new]=(g,cmap[base][2]|1,40 if new=='ş' else cmap[base][4])
 return symbols

def expand(f):
 off,n,w,h,data,rows=parse_font(f);symbols=native_glyphs(f);used={(x,y,m&1) for _,x,m,y,_ in rows};out=bytearray(data);new=[]
 for c,(g,m,v) in symbols.items():
  x,y=next((x,y) for y in range(0,h//4-4,5) for x in range(0,w//4-4,5) if (x,y,1) not in used and all(nibble(out,w,x*4+i,y*4+j)<4 for j in range(20) for i in range(20)))
  used.add((x,y,1));r=(ord(c),x,m,y,v);new.append(r)
  for j in range(20):
   for i in range(20):putpixel(out,w,x*4+i,y*4+j,(nibble(out,w,x*4+i,y*4+j)&3)|(g[j][i]<<2))
  assert glyph(out,w,r)==g
 result=bytearray(f[:off]);result[0xa0:0xa0+len(data)]=out;allrows=sorted(rows+new,key=lambda r:r[0]);struct.pack_into('>I',result,0x18,len(allrows));result.extend(b''.join(struct.pack('>HBBBB',*r) for r in allrows));result.extend(b'\0'*(-len(result)%64));return bytes(result)

def patch_resident(raw,root):
 offs,parts=pak(raw);rows=list(csv.DictReader((root/'ceviri/resident.csv').open(encoding='utf-8-sig',newline='')));assert len(rows)==9;parts[0]=expand(parts[0])
 for r in rows:
  i=int(r['index']);orig=parts[i];en=orig[2:].decode('utf-16le').rstrip('\0');tr=r['TR'];assert en==r['EN'] and hashlib.sha256(orig).hexdigest()==r['sha256'] and CTRL.findall(en)==CTRL.findall(tr);data=b'\xff\xfe'+tr.encode('utf-16le')+b'\0\0';assert len(data)<=len(orig);parts[i]=data.ljust(len(orig),b'\0')
 out=bytearray(raw[:offs[0]]);pos=offs[0]
 for i,part in enumerate(parts):struct.pack_into('<I',out,4+i*4,pos);out.extend(part);pos+=len(part)
 assert len(out)==len(raw)+64;return bytes(out)
