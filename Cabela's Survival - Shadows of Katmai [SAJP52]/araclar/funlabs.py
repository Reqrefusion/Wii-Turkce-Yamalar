"""Fun Labs ARC v512 native sector archive, source read only."""
import pathlib,struct,zlib,re,csv,hashlib
from dataclasses import dataclass
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAJP52\kaynak')
SECTOR=2048
def align(x):return (x+SECTOR-1)//SECTOR*SECTOR
@dataclass(frozen=True)
class Entry:
 name:str; sector:int; sectors:int; size:int; compressed:int; flags:int; record:int
class Arc:
 def __init__(self,path):
  self.path=pathlib.Path(path);self.size=self.path.stat().st_size
  with self.path.open('rb') as f:
   f.seek(-SECTOR,2);foot=f.read(SECTOR)
   magic,ver,idx,raw,comp,count,sec=struct.unpack_from('<4s6I',foot)
   assert magic==b'ARC\0' and ver==512 and sec==SECTOR and foot[28:]==bytes(SECTOR-28)
   self.start=idx*SECTOR;assert self.start+align(comp)+SECTOR==self.size
   f.seek(self.start);self.index=zlib.decompress(f.read(comp));assert len(self.index)==raw
  self.entries={};o=0;last=0
  while o<len(self.index):
   sig,se,cs,s,c,flag,n=struct.unpack_from('<4s6I',self.index,o)
   assert sig==b'ARCH' and flag in (0,65535) and cs==align(c)//SECTOR
   assert se>=last and (se+cs)*SECTOR<=self.start
   name=self.index[o+28:o+28+n];assert name[-1:]==b'\0';name=name[:-1].decode('ascii')
   assert name not in self.entries
   self.entries[name]=Entry(name,se,cs,s,c,flag,o);o+=28+n;last=se+cs
  assert o==len(self.index) and len(self.entries)==count==6087
 def read(self,name):
  e=self.entries[name]
  with self.path.open('rb') as f:
   f.seek(e.sector*SECTOR);b=f.read(e.compressed)
  if e.flags==65535:b=zlib.decompress(b)
  assert len(b)==e.size
  return b
 def replace(self,changed):
  assert changed and set(changed)<=set(self.entries)
  idx=bytearray(self.index);tail=bytearray()
  for name,e in self.entries.items():
   if name not in changed:continue
   b=changed[name]
   assert b!=self.read(name)
   comp=zlib.compress(b,9) if e.flags==65535 else b
   off=(self.start+len(tail))//SECTOR
   cs=align(len(comp))//SECTOR
   struct.pack_into('<4I',idx,e.record+4,off,cs,len(b),len(comp))
   tail+=comp+bytes(align(len(comp))-len(comp))
  idxsect=(self.start+len(tail))//SECTOR
  comp=zlib.compress(idx,9)
  tail+=comp+bytes(align(len(comp))-len(comp))
  tail+=struct.pack('<4s6I',b'ARC\0',512,idxsect,len(idx),len(comp),len(self.entries),SECTOR)+bytes(SECTOR-28)
  return bytes(tail)
MAIN=r'INTERFACE\TEXT\TEXTTABLE_EN.INC'
OTHER=[r'INTERFACE\SCRIPTS\GUICOMMON\COMMONTEXT_EN.INC',r'INTERFACE\SCRIPTS\GUICOMMON\SAVE\MCSTRINGS_EN.INC',r'INTERFACE\SCRIPTS\GUICOMMON\SAVE\WII\MCSTRINGS_WII_EN.DEF',r'INTERFACE\SCRIPTS\GUICOMMON\SAVE\WII\MCSTRINGS_WII_EN.INC',r'INTERFACE\SCRIPTS\GUICOMMON\SOCIALNETWORK\TEXT\FACEBOOK_EN.INC',r'INTERFACE\TEXT\LOADING_EN.INC',r'RESOURCES\INC\RESSTRINGS_EN.INC']
FIELD=re.compile(rb'\bid\s*=\s*"([^"]+)"\s*,\s*text\s*=\s*"((?:\\.|[^"\\])*)"')
SIG=lambda x:re.findall(r'\{[^}]*\}|%(?:\d+\$)?[0-9.+-]*[a-zA-Z%]|\\[nrt"\\]|\r|\n',x)
def fields(b):
 return list(FIELD.finditer(b))
def export(root=ROOT,source=SOURCE):
 arc=Arc(source/'files/Data/DATA.arc')
 groups={'texttable':[],'other':[]}
 for name in [MAIN]+OTHER:
  b=arc.read(name)
  for i,m in enumerate(fields(b)):
   key=m.group(1).decode('ascii');en=m.group(2).decode('cp1252')
   which='texttable' if name==MAIN else 'other'
   groups[which].append(dict(member=name,index=i,key=key,EN=en,TR=''))
 (root/'ceviri').mkdir(exist_ok=True)
 for k,rows in groups.items():
  f=root/'ceviri'/f'{k}.csv'
  with f.open('w',encoding='utf-8-sig',newline='') as h:
   w=csv.DictWriter(h,['member','index','key','EN','TR']);w.writeheader();w.writerows(rows)
  print(k,len(rows))
if __name__=='__main__':export()

