"""Read-only native P2DFont width bound, both original bigFont geometry callers."""
import struct,hashlib
from functools import lru_cache
from gameplay_inventory import S
@lru_cache(None)
def source():
 b=(S/'bigFont.bti').read_bytes()
 assert hashlib.sha256(b).hexdigest()=='f5a72c9ca35853217ba96d7cb4e5104af8574b0598a9ec8a19864edcf01260d6'
 d=(S.parents[3]/'sys/main.dol').read_bytes()
 assert hashlib.sha256(d).hexdigest()=='277b920c85b5266c6f607a80543696a1d09d9f702e730acd04d889f61eaa3dcd'
 assert b[0]==2 and struct.unpack_from('>HH',b,2)==(504,1008) and len(b)==32+504*1008
 return b
@lru_cache(None)
def metric(ch,rows):
 assert 32<=ord(ch)<127 and rows in (36,42)
 data=source();gid=ord(ch)-32;cw=24;chh=1008//rows;x=gid%21*cw;y=gid//21*chh
 def p(i,j):
  X=x+i;Y=y+j
  return data[32+((Y//4)*63+X//8)*32+(Y%4)*8+X%8]&240
 # PPC 0x800bc604..0x800bc7c0: side blanks and marker-row advance/bearing.
 left=0
 for i in range(cw):
  if all(p(i,j)==0 for j in range(chh-1)):left+=1
  else:break
 right=0
 for i in range(cw-1,-1,-1):
  if all(p(i,j)==0 for j in range(chh-1)):right+=1
  else:break
 l=-1;r=cw
 for i in range(cw):
  v=p(i,chh-1)
  if l<0:
   if v==0:l=i
  elif v:r=i;break
 return r-l,max(0,cw-left-right),l-left
def width_bound(text,fx,gap):
 bounds=[]
 for rows in (36,42):
  pen=lo=hi=0
  for ch in text:
   advance,draw,bearing=metric(ch,rows)
   lo=min(lo,pen-bearing);hi=max(hi,pen-bearing+draw,pen+advance);pen+=advance
  bounds.append((hi-lo)*max(1,fx/24)+max(0,gap)*max(0,len(text)-1))
 return max(bounds)
