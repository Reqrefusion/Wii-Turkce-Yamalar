"""Independent CI8 surface reader verifies native index and exact permitted pixel scope."""
import struct,hashlib,csv
from legal_native import ROOT,SOURCE,SHA,PATH,render
from pathlib import Path
def unpack(q):
 assert len(q)==262336
 out=bytearray(512*512);pos=192
 for y in range(0,512,4):
  for x in range(0,512,8):
   for row in range(4):
    dst=(511-(y+row))*512+x
    out[dst:dst+8]=q[pos:pos+8];pos+=8
 assert pos==len(q) and max(out)==63
 return out
def verify_legal(out):
 original=SOURCE.read_bytes();assert hashlib.sha256(original).hexdigest()==SHA and len(original)==len(out)
 base,logical,di=struct.unpack_from('>III',original,12);assert base==96 and len(out)==525088
 n=struct.unpack_from('>I',original,di)[0];assert n==4
 rows=list(csv.DictReader((ROOT/'ceviri/legal.csv').open(encoding='utf8',newline='')))
 assert len(rows)==2 and {int(r['member']) for r in rows}=={2,3}
 expected=bytearray(original);count=0
 for row in rows:
  idx=int(row['member']);tag,o,l,al,rel,ptr=struct.unpack_from('>4s5I',original,di+8+idx*24)
  assert tag==b'surf' and o%32==0
  a=original[base+o:base+o+l];b=out[base+o:base+o+l]
  assert hashlib.sha256(a).hexdigest()==row['sha256'] and a[:192]==b[:192] and a!=b and b==render(a,row)
  u,v=unpack(a),unpack(b);x,y,X,Y=map(int,(row['x0'],row['y0'],row['x1'],row['y1']))
  for k,(aa,bb) in enumerate(zip(u,v)):
   if aa!=bb:
    py,px=divmod(k,512);assert x<=px<X and y<=py<Y;count+=1
  expected[base+o:base+o+l]=b
 assert expected==out
 print('LEGAL HATA 0: 2 native CI8 paragraphs,',count,'changed indices; original palettes/headers/logos/non-text pixels and all archive metadata exact.')
