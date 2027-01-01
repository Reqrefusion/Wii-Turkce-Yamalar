"""Native font table, C4 palette/texture edits and FONTSTLB repacking."""
import re,struct as s,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from riders_codec import story
TR='ÇçĞğİıÖöŞşÜü'
def align(n,a=32):return (n+a-1)//a*a
class Font:
 def __init__(self,raw):
  self.raw=raw;self.a,self.g,self.b,self.end,self.mp,self.lines=story(raw)
  self.hdr=bytearray(raw[self.a:self.a+0x38]);self.records={}
  for i in range(len(self.mp)):
   meta=s.unpack_from('>iiiHH',raw,self.a+0x38+i*16);x,w,z,code,gid=meta
   assert self.mp[gid]==chr(code)
   self.records[chr(code)]=(x,w,z,gid)
  self.W,self.H,self.W2,self.H2,self.cols,self.rows,self.cw,self.ch,self.pw,self.ph=s.unpack_from('>10H',self.hdr,26)
  assert self.W==self.W2 and self.H==self.H2
  self.v=raw.index(b'GVRT',self.g,self.b);assert self.v==self.g+s.unpack_from('>I',raw,self.g+4)[0]+16
  self.texhdr=bytearray(raw[self.g:self.v+48]);self.data=bytearray(raw[self.v+48:self.b])
  assert len(self.data)==self.W*self.H//2 and s.unpack_from('>HH',raw,self.v+12)==(self.W,self.H)
  assert raw[self.v+10:self.v+12]==b'\x28\x08'
 def _addr(self,x,y):
  assert 0<=x<self.W and 0<=y<self.H
  return ((y//8)*(self.W//8)+x//8)*32+(y%8)*4+(x%8)//2
 def pixel(self,x,y):
  v=self.data[self._addr(x,y)];return v&15 if x%2 else v>>4
 def set_pixel(self,x,y,v):
  a=self._addr(x,y);z=self.data[a];self.data[a]=(z&0xf0)|v if x%2 else (z&15)|(v<<4)
 def cell(self,gid):
  x0,y0=(gid%self.cols)*self.pw,(gid//self.cols)*self.ph
  return bytes(self.pixel(x0+x,y0+y) for y in range(self.ph) for x in range(self.pw))
 def write_cell(self,gid,values):
  assert len(values)==self.pw*self.ph
  x0,y0=(gid%self.cols)*self.pw,(gid//self.cols)*self.ph
  for y in range(self.ph):
   for x in range(self.pw):self.set_pixel(x0+x,y0+y,values[y*self.pw+x])
 def expand(self,count):
  need=(count+self.cols-1)//self.cols
  if need<=self.rows:return
  height=self.H
  while height<need*self.ph:height*=2
  assert height<=1024
  self.data+=bytes(self.W*(height-self.H)//2);self.H=height;self.rows=height//self.ph
  s.pack_into('>II',self.hdr,16,len(self.records),self.cols*self.rows)
  s.pack_into('>H',self.hdr,28,height);s.pack_into('>H',self.hdr,32,height);s.pack_into('>H',self.hdr,36,self.rows)
  s.pack_into('<I',self.texhdr,self.v-self.g+4,len(self.data)+40);s.pack_into('>H',self.texhdr,self.v-self.g+14,height)
 def build(self,translations,library):
  required=set(TR);texts=[]
  for en,ctrl in self.lines:
   tr=translations.get(en,en);assert re.findall(r'\n|\[[A-F0-9]{8}\]',tr)==re.findall(r'\n|\[[A-F0-9]{8}\]',en)
   texts.append(tr)
   required.update(c for c in re.sub(r'\[[A-F0-9]{8}\]|\n','',tr))
  missing=sorted(required-set(self.records))
  from native_work import font_lookup
  saved=font_lookup(self,missing)
  self.expand(max(self.mp,default=-1)+1+len(missing))
  rendered=0;copied=0
  for ch in missing:
   gid=max((r[3] for r in self.records.values()),default=-1)+1
   (x,w,z),vals,saved_gid=saved[ch]
   assert gid==saved_gid
   if library.get((self.pw,self.ph,ch)) is None:rendered+=1
   else:copied+=1
   assert not any(self.cell(gid)),('nonempty spare cell',gid)
   self.records[ch]=(x,w,z,gid);self.write_cell(gid,vals)
  s.pack_into('>I',self.hdr,16,len(self.records))
  rec=bytearray(self.hdr)
  for ch,(x,w,z,gid) in sorted(self.records.items()):rec+=s.pack('>iiiHH',x,w,z,ord(ch),gid)
  rec+=bytes(align(len(rec))-len(rec));texture=bytes(self.texhdr)+bytes(self.data)
  st=bytearray(self.raw[self.b:self.b+20]);st+=bytes(len(texts)*4)
  for i,t in enumerate(texts):
   s.pack_into('>I',st,20+i*4,len(st))
   for tok in re.findall(r'\[[A-F0-9]{8}\]|\n|.',t):
    code=0x1000002 if tok=='\n' else int(tok[1:-1],16) if len(tok)==10 and tok.startswith('[') else self.records[tok][3]
    st+=s.pack('>I',code)
   st+=s.pack('>I',0x1000000)
  st+=bytes(align(len(st))-len(st));a=self.a;g=a+len(rec);b=g+len(texture);end=b+len(st)
  hdr=bytearray(self.raw[:a]);s.pack_into('>IIII',hdr,16,a,g,b,end);new=bytes(hdr+rec+texture+st)
  newfont=Font(new)
  assert [v for v,c in newfont.lines]==texts
  return new,rendered,copied
