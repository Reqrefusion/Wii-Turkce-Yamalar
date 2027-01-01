"""Independently validate BC1 selected blocks and Wii RGBA8 texture pixel scope."""
import csv,hashlib,struct,json
from pathlib import Path
from controls_grafik import ROOT,SOURCE,build_dds
from strap_grafik import render
def sha(b):return hashlib.sha256(b).hexdigest()
def read_csv(name):return list(csv.DictReader((ROOT/'ceviri'/name).open(encoding='utf8',newline='')))
def rectangle(row):return tuple(int(row[x]) for x in ('x0','y0','x1','y1'))
def raw_pixel_offsets(x,y):
 tile=((y//4)*160+x//4)*64+270
 p=((y%4)*4+x%4)*2
 return (tile+p,tile+p+1,tile+32+p,tile+33+p)
def verify_graphics(outroot,paths):
 baseline=json.loads((ROOT/'ceviri/controls_baseline.json').read_text(encoding='utf8'));assert len(baseline)==16
 for name,digest in baseline.items():assert sha((outroot/name).read_bytes())==digest
 totalblocks=totalpixels=0;controls=read_csv('controls_grafik.csv');strap=read_csv('strap_grafik.csv')
 for rows,kind,count in ((controls,'BC1',13),(strap,'RGBA',2)):
  names=sorted({x['path'] for x in rows});assert len(names)==4 and len(rows)==count*4
  for name in names:
   rr=[x for x in rows if x['path']==name];assert {int(x['id']) for x in rr}==set(range(count))
   a=(SOURCE/name).read_bytes();b=(outroot/'SEMP4Q/files'/name).read_bytes();assert a!=b and len(a)==len(b)
   assert all(sha(a)==x['sha256'] for x in rr)
   if kind=='BC1':
    assert len(a)==153728 and a[:128]==b[:128] and a[84:88]==b'DXT1'
    expected=build_dds(a,rr);assert b==expected
    from native_inputs import control_verify,generated
    if not generated():
     for row in rr:control_verify(a,b,row)
    blocks=set()
    for row in rr:
     x,y,X,Y=rectangle(row);assert all(v%4==0 for v in (x,y,X,Y))
     blocks.update((yy//4)*160+xx//4 for yy in range(y,Y,4) for xx in range(x,X,4))
    for i in range(160*120):
     j=128+i*8
     if a[j:j+8]!=b[j:j+8]:assert i in blocks;totalblocks+=1
   else:
    assert len(a)==1229078 and a[:270]==b[:270] and a[-8:]==b[-8:]
    assert b==render(a,rr)
    from native_inputs import strap_verify,generated
    if not generated():
     for row in rr:
      x,y,X,Y=rectangle(row);raw=bytes(b[z] for yy in range(y,Y) for xx in range(x,X) for z in raw_pixel_offsets(xx,yy)[1:]);strap_verify(a,row,raw)
    for y in range(480):
     for x in range(640):
      pp=raw_pixel_offsets(x,y);p=tuple(a[z] for z in pp);q=tuple(b[z] for z in pp)
      assert p[0]==q[0]==255
      if p!=q:
       assert any(X0<=x<X1 and Y0<=y<Y1 for X0,Y0,X1,Y1 in map(rectangle,rr));totalpixels+=1
  if kind=='RGBA':
   for n in ('A','B'):
    eu=f'Nintendo/Wii_Strap_Reminder/EU/strap{n}_English.nif_wii';us=eu.replace('/EU/','/US/')
    assert (SOURCE/eu).read_bytes()==(SOURCE/us).read_bytes() and (outroot/'SEMP4Q/files'/eu).read_bytes()==(outroot/'SEMP4Q/files'/us).read_bytes()
  else:
   assert len({sha((outroot/'SEMP4Q/files'/f'MickeySplashScreen_{n:02}.dds').read_bytes()) for n in (1,2,3)})==1
 assert paths=={'/'+x['path'] for x in controls+strap}|{'/'+name.removeprefix('SEMP4Q/files/') for name in baseline}
 print('CONTROLS HATA 0:',totalblocks,'changed BC1 blocks; 13 unique / 52 physical labels, source headers and all outside blocks exact.')
 print('STRAP HATA 0:',totalpixels,'changed RGBA pixels; 4 unique / 8 physical text rectangles, original art/alpha/headers/footer exact.')
 return totalblocks,totalpixels
