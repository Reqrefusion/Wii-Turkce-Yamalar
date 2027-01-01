"""Extended FCO auxiliary style and ruby records; used for additional local text."""
from sonic_one import *
import struct
def fco_full(b):
 o=0
 def u():
  nonlocal o
  v=be(b,o);o+=4;assert o<=len(b);return v
 def string():
  nonlocal o
  n=u();assert n<256 and o+n<=len(b)
  s=b[o:o+n].decode('ascii');o+=align(n,4);return s
 assert (u(),u())==(4,0)
 groups=[]
 for _ in range(u()):
  g=string();cells=[]
  for _ in range(u()):
   name=string();ids=[u() for _ in range(u())];st=[[u() for _ in range(4)] for _ in range(u())]
   aux=[[u() for _ in range(4)] for _ in range(u())]
   ruby=[]
   for _ in range(u()):
    a,z,count=u(),u(),u();ruby.append([a,z,[u() for _ in range(count)]])
   cells.append([name,ids,st,aux,ruby])
  groups.append([g,cells])
 assert o==len(b),(o,len(b))
 return groups
def pack_full(groups):
 out=bytearray(struct.pack('>3I',4,0,len(groups)))
 def u(v):out.extend(struct.pack('>I',v))
 def st(s):
  z=s.encode('ascii');u(len(z));out.extend(z+b'@'*((-len(z))%4))
 for g,cells in groups:
  st(g);u(len(cells))
  for name,ids,styles,aux,ruby in cells:
   st(name);u(len(ids))
   for i in ids:u(i)
   for table in [styles,aux]:
    u(len(table))
    for row in table:
     for i in row:u(i)
   u(len(ruby))
   for a,z,ids in ruby:
    u(a);u(z);u(len(ids))
    for i in ids:u(i)
 return bytes(out)

