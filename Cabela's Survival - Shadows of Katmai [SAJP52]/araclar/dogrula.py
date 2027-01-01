#!/usr/bin/env python3
"""Independent verifier: parse native ARC footer/index and actual Riivolution overlay."""
import pathlib,struct,zlib,csv,re,hashlib,xml.etree.ElementTree as ET,argparse,math
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAJP52\kaynak')
SEC=2048
FIELDS=re.compile(rb'\bid\s*=\s*"([^"]+)"\s*,\s*text\s*=\s*"((?:\\.|[^"\\])*)"')
SIG=lambda s:re.findall(r'\{[^}]*\}|%(?:\d+\$)?[0-9.+-]*[a-zA-Z%]|\\[nrt"\\]|\r|\n',s)
def parse_directory(index):
 pos=0;entries={}
 while pos<len(index):
  magic,off,num,usize,csize,flag,n=struct.unpack_from('<4s6I',index,pos)
  assert magic==b'ARCH' and flag in (0,65535) and num==(csize+2047)//2048
  name=index[pos+28:pos+28+n];assert name.endswith(b'\0');name=name[:-1].decode('ascii')
  assert name not in entries
  entries[name]=(off,num,usize,csize,flag,index[pos:pos+28+n]);pos+=28+n
 assert pos==len(index) and len(entries)==6087
 return entries
def footer(blob,base):
 magic,ver,idx,raw,comp,count,sec=struct.unpack_from('<4s6I',blob,len(blob)-SEC)
 assert magic==b'ARC\0' and ver==512 and sec==2048 and count==6087 and blob[-SEC+28:]==bytes(SEC-28)
 start=idx*SEC-base
 assert start>=0 and len(blob)-SEC==start+(comp+2047)//2048*2048
 assert blob[start+comp:-SEC]==bytes(len(blob)-SEC-start-comp)
 data=zlib.decompress(blob[start:start+comp]);assert len(data)==raw
 return base+start,parse_directory(data)
class Source:
 def __init__(self,path):
  self.path=path;size=path.stat().st_size
  with path.open('rb') as f:
   f.seek(-SEC,2);h=f.read(SEC);idx=struct.unpack_from('<I',h,8)[0];start=idx*SEC
   f.seek(start);data=f.read()
  self.start,self.entries=footer(data,start);assert self.start==start
  self.size=size
 def read(self,name):
  off,num,size,cs,flag,_=self.entries[name]
  with self.path.open('rb') as f:f.seek(off*SEC);b=f.read(cs)
  if flag:b=zlib.decompress(b)
  assert len(b)==size
  return b
def fst_size(b,target):
 n=struct.unpack_from('>I',b,8)[0];pool=12*n;stack=[('',n)]
 for i in range(1,n):
  tag,off,size=struct.unpack_from('>III',b,12*i)
  while i>=stack[-1][1]:stack.pop()
  a=pool+(tag&0xffffff);name=b[a:b.index(0,a)].decode('ascii');path=stack[-1][0]+'/'+name
  if tag>>24:stack.append((path,size))
  elif path==target:return size
 raise ValueError(target)
def compare_text(src,actual,rows,extra):
 ranges=[];changed=0
 matches=list(FIELDS.finditer(src));assert len(matches)==len(rows)
 for i,m in enumerate(matches):
  q=rows[i];en=m.group(2).decode('cp1252');assert q['EN']==en and m.group(1).decode()==q['key']
  tr=q['TR'];assert tr or not en
  assert SIG(en)==SIG(tr) and en.count('"')==tr.count('"')
  ranges.append((m.start(2),m.end(2),tr.encode('cp1254')))
 for q in extra:
  start=int(q['offset']);en=q['EN'].encode('cp1252')
  assert src[start:start+len(en)]==en and SIG(q['EN'])==SIG(q['TR'])
  ranges.append((start,start+len(en),q['TR'].encode('cp1254')))
 prev=0;nxt=0
 for start,end,value in sorted(ranges):
  assert start>=prev
  gap=src[prev:start]
  assert actual[nxt:nxt+len(gap)]==gap
  nxt+=len(gap);assert actual[nxt:nxt+len(value)]==value
  changed+=src[start:end]!=value;nxt+=len(value);prev=end
 assert actual[nxt:]==src[prev:]
 return len(ranges),changed
def fnt(b):
 assert b[:4]==b'FNT4' and struct.unpack_from('<I',b,20)[0]==705
 m=struct.unpack_from('<705i',b,24);num=struct.unpack_from('<I',b,0xb1c)[0];e=0xb20+40*num
 assert num==max(m)+1
 return m,[b[o:o+40] for o in range(0xb20,e,40)],b[e:]
def rect(r):
 x0,y0,x1,y1=[v*n for v,n in zip(struct.unpack_from('<4f',r),(512,256,512,256))]
 return math.floor(x0),math.floor(y0),math.ceil(x1)+1,math.ceil(y1)+1
def pixel(b,x,y):return b[64+((y//4)*64+x//8)*32+(y%4)*8+x%8]
def verify_font(oldf,newf,oldg,newg):
 assert oldf[:24]==newf[:24] and oldg[:64]==newg[:64] and oldg[64+131072:]==newg[64+131072:]
 om,orr,ot=fnt(oldf);nm,nrr,nt=fnt(newf);assert len(orr)==196 and len(nrr)==202 and orr==nrr[:196] and ot==nt
 extra=set('ĞğİıŞş'.encode('cp1254'))|{ord(c) for c in 'ĞğİıŞş'}
 for i,(o,n) in enumerate(zip(om,nm)):
  if i in extra:assert o==-1 and 196<=n<202
  else:assert o==n
 for c in 'ÇĞİÖŞÜçğıöşü':assert nm[c.encode('cp1254')[0]]>=0 and nm[ord(c)]>=0
 oldareas=[rect(r) for r in orr if struct.unpack_from('<I',r,36)[0]==0]
 newareas=[];pixels=0
 for r in nrr[196:]:
  x0,y0,x1,y1=rect(r);assert 0<=x0<x1<=512 and 0<=y0<y1<=256 and struct.unpack_from('<I',r,36)[0]==0
  for X0,Y0,X1,Y1 in oldareas+newareas:assert x1<=X0 or X1<=x0 or y1<=Y0 or Y1<=y0
  newareas.append((x0,y0,x1,y1));assert any(pixel(newg,x,y)!=0 for y in range(y0,y1) for x in range(x0,x1))
 for y in range(256):
  for x in range(512):
   o,n=pixel(oldg,x,y),pixel(newg,x,y)
   if o==n:continue
   assert o==0 and any(a<=x<b and c<=y<d for a,c,b,d in newareas),(x,y)
   pixels+=1
 assert pixels>100
 return 12,6,pixels
def verify(root=ROOT,source=SOURCE,home=True):
 src=Source(source/'files/Data/DATA.arc')
 assert fst_size((source/'sys/fst.bin').read_bytes(),'/Data/DATA.arc')==src.size
 base=root/'yama/riivolution';xml=ET.parse(base/'SAJP52.xml')
 assert xml.find('id').attrib=={'game':'SAJP','developer':'52'}
 elems=xml.findall('.//file');assert len(elems)==1
 e=elems[0];assert e.attrib['disc']=='/Data/DATA.arc' and e.get('resize')=='true'
 start=int(e.attrib['offset'],16);assert start==src.start
 path=base/e.get('external');tail=path.read_bytes();assert len(tail)==int(e.attrib['length'],16)
 idx,ne=footer(tail,start);assert ne.keys()==src.entries.keys()
 changed={};ranges=[]
 for name,old in src.entries.items():
  new=ne[name]
  if old[-1]==new[-1]:continue
  off,num,size,cs,flags,_=new;a=off*SEC-start;b=a+num*SEC
  assert flags==old[4] and 0<=a<a+cs<=b<=idx-start
  comp=tail[a:a+cs];assert tail[a+cs:b]==bytes(b-a-cs)
  data=zlib.decompress(comp) if flags else comp;assert len(data)==size
  assert data!=src.read(name);changed[name]=data;ranges.append((a,b))
 last=0
 for a,b in sorted(ranges):assert a==last;last=b
 assert last==idx-start
 by={}
 for fn in ['texttable.csv','other.csv']:
  with (root/'ceviri'/fn).open(encoding='utf-8-sig',newline='') as h:
   for q in csv.DictReader(h):
    d=by.setdefault(q['member'],{});i=int(q['index']);assert i not in d;d[i]=q
 with (root/'ceviri/extra.csv').open(encoding='utf-8-sig',newline='') as h:ex=list(csv.DictReader(h))
 n=c=0
 for name,rows in by.items():
  a,b=compare_text(src.read(name),changed[name],rows,[q for q in ex if q['member']==name]);n+=a;c+=b
 assert n==709 and c==685
 fonts=[r'INTERFACE\SKIN\FONTS\FONT01',r'INTERFACE\SKIN\FONTS\FONT02']
 pixels=0;expected=set(by)
 for name in fonts:
  f,g=name+'.FNT',name+'.GCT'
  a,b,np=verify_font(src.read(f),changed[f],src.read(g),changed[g]);pixels+=np;expected|={f,g}
  from font_varliklari import verify_fnt
  assert verify_fnt(src.read(f),changed[f],src.read(g),changed[g])==6
 assert pixels>200
 if home:
  from home_dogrula import verify_home
  expected|={r'INTERFACE\WIIHBM\HOME.CSV',r'INTERFACE\WIIHBM\HOME_NOSAVE.CSV',r'INTERFACE\WIIHBM\HOMEBTN_ENG.DAT'}
  verify_home(root,src,changed)
 from strap_dogrula import verify_strap
 expected|=verify_strap(root,src,changed)
 assert set(changed)==expected,(set(changed)-expected,expected-set(changed))
 print('HATA 0:',n,'metin/degisken;',c,'degisen;',len(changed),'ARCH member;',6087-len(changed),'untouched;',2,'FNT4 12/12;',12,'new glyphs;',pixels,'new atlas pixels;',len(tail),'B;',hashlib.sha256(tail).hexdigest())
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=pathlib.Path,default=SOURCE);ap.add_argument('--home-haric',action='store_true');a=ap.parse_args();verify(source=a.kaynak,home=not a.home_haric)

