"""Independent native tile-coordinate and alpha/region validation for training layers."""
import csv,struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WORK=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SOURCE=WORK/'tls_1230/DATA/files'
ALT=WORK/'grade_team_locale/files/csd/textures'
PATH='csd/textures/GradeTeamus.tls'
def rows(root):
 with (root/'ceviri/grade_team.csv').open(encoding='utf8',newline='') as f:rr=list(csv.DictReader(f))
 assert [int(r['texture']) for r in rr]==[8,9,10,11] and all(r['path']==PATH for r in rr)
 assert [(r['EN'],r['TR']) for r in rr[::2]]==[(rr[1]['EN'],rr[1]['TR']),(rr[3]['EN'],rr[3]['TR'])]
 return {PATH:rr}
def unpack(raw,i):
 magic,n,table=struct.unpack_from('>III',raw);assert (magic,n,table)==(0x20af30,13,12)
 head,palhead=struct.unpack_from('>II',raw,table+i*8);h,w,fmt,base=struct.unpack_from('>HHII',raw,head)
 assert (w,h)==((544,64) if i%2==0 else (272,32)) and fmt in (2,5,9)
 pal=[]
 if fmt==9:
  n,_,_,kind,pos=struct.unpack_from('>HBBII',raw,palhead);assert (n,kind)==(256,2);pal=[int.from_bytes(raw[pos+2*j:pos+2*j+2],'big') for j in range(256)]
 else:assert not palhead
 tile=4 if fmt==5 else 8;stride=2 if fmt==5 else 1;coords={}
 for k in range((w//tile)*(h//4)):
  for j in range(tile*4):
   x,y=k%(w//tile)*tile+j%tile,k//(w//tile)*4+j//tile;coords[x,y]=base+k*32+j*stride
 return fmt,pal,stride,coords
def rgba(raw,fmt,pal,stride,pos):
 v=int.from_bytes(raw[pos:pos+stride],'big')
 if fmt==2:return ((v%16)*17,)*3+((v//16)*17,)
 if fmt==9:v=pal[v]
 if v>=32768:return tuple((v//(2**s)%32)*255//31 for s in (10,5,0))+(255,)
 return tuple((v//(2**s)%16)*17 for s in (8,4,0))+((v//4096%8)*255//7,)
def bounds(raw,layout):
 fmt,pal,stride,coords=layout;xy=[xy for xy,pos in coords.items() if rgba(raw,fmt,pal,stride,pos)[3]];return min(x for x,y in xy),min(y for x,y in xy),max(x for x,y in xy)+1,max(y for x,y in xy)+1
def verify(path,src,new,rr):
 assert path==PATH and len(src)==len(new)==289920 and len(rr)==4;allowed=set();changed=0
 for r in rr:
  i=int(r['texture']);assert r['source_sha']==hashlib.sha256(src).hexdigest() and r['EN']!=r['TR'];layout=unpack(src,i);fmt,pal,stride,coords=layout;assert fmt=={8:5,9:2,10:9,11:2}[i] and unpack(new,i)==layout
  x0,y0,x1,y1=bounds(src,layout);assert (x0,y0,x1,y1)==tuple(map(int,r['box'].split(',')))
  for l in ('fr','ge','it'):
   a=(ALT/f'GradeTeam{l}.tls').read_bytes();assert hashlib.sha256(a).hexdigest()==r[l+'_sha'] and bounds(a,unpack(a,i))==tuple(map(int,r[l+'_box'].split(',')))
  q=bounds(new,layout);assert x0<=q[0]<q[2]<=x1 and y0<=q[1]<q[3]<=y1
  n=0;opaque=0
  for (x,y),j in coords.items():
   if x0<=x<x1 and y0<=y<y1:
    allowed.update(range(j,j+stride));a=rgba(src,fmt,pal,stride,j);b=rgba(new,fmt,pal,stride,j)
    if src[j:j+stride]!=new[j:j+stride]:assert a[3] or b[3];n+=1
    if b[3]:
     opaque+=1
     if fmt==2:assert b[:3]==(255,255,255)
  assert n>100 and opaque>100;changed+=n
 assert all(a==b or j in allowed for j,(a,b) in enumerate(zip(src,new)))
 return len(rr),changed
