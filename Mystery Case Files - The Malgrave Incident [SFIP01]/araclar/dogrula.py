"""Independent SFIP01 MSBT + bitmap font verifier; no re-use of builder/parser."""
import csv,struct,re,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SFIP01/kaynak/DATA/files'
OUT=ROOT/'yama/riivolution/SFIP01/files'
ALIAS=str.maketrans(dict(zip('ğĞıİşŞ','«™©®ª»')))
INV=set('«™©®ª»')
LANGS=('Dutch','EU_English','EU_French','EU_German','EU_Italian','EU_Spanish','JP_Japanese','US_English','US_French','US_Spanish')
def u(b,p):return struct.unpack_from('>I',b,p)[0]
def read(b):
 assert b[:10]==b'MsgStdBn\xfe\xff' and b[12]==0 and u(b,18)==len(b)
 count=struct.unpack_from('>H',b,14)[0];p=32;sections={}
 for _ in range(count):
  tag=b[p:p+4];n=u(b,p+4);z=p+16+n;end=(z+15)&~15
  assert end<=len(b) and tag not in sections
  sections[tag]=(b[p:end],b[p+16:z]);p=end
 assert p==len(b) and b'LBL1' in sections and b'TXT2' in sections
 lbl=sections[b'LBL1'][1];txt=sections[b'TXT2'][1]
 n=u(txt,0);offsets=[u(txt,4+4*i) for i in range(n)]+[len(txt)]
 assert offsets[0]==4+4*n and all(a<z for a,z in zip(offsets,offsets[1:]))
 vals=[]
 for a,z in zip(offsets,offsets[1:]):
  raw=txt[a:z];assert raw[-1:]==b'\0' and b'\0' not in raw[:-1]
  vals.append(raw[:-1].decode('utf8'))
 names=[None]*n
 for i in range(u(lbl,0)):
  num,pos=struct.unpack_from('>II',lbl,4+i*8)
  for j in range(num):
   length=lbl[pos];key=lbl[pos+1:pos+1+length].decode('ascii');idx=u(lbl,pos+1+length);pos+=5+length
   assert idx<n and names[idx] is None;names[idx]=key
 assert all(names) and len(set(names))==n
 return sections,names,vals
def signature(t):return re.findall(r'\\n|\\(?!n)|[@~*]|XX',t)
def main():
 rows=list(csv.DictReader((ROOT/'ceviri/msbt/Strings.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rows)==2425
 _,names,src=read((SOURCE/'Scripts/common/UI/Strings_US_English.msbt').read_bytes())
 assert names==[r['anahtar'] for r in rows] and src==[r['EN'] for r in rows]
 tr={r['anahtar']:r['TR'] for r in rows};assert sum(bool(r['TR']) for r in rows)==2424
 for r in rows:
  assert bool(r['TR'])==bool(r['EN']) and signature(r['TR'])==signature(r['EN']) and not INV.intersection(r['TR'])
 paths=set();total=0;original_bytes=new_bytes=0
 for l in LANGS:
  rel='Scripts/common/UI/Strings_'+l+'.msbt';a=(SOURCE/rel).read_bytes();b=(OUT/rel).read_bytes()
  A,an,av=read(a);B,bn,bv=read(b);assert an==bn and set(an)==set(tr) and list(A)==list(B)
  assert a[:18]==b[:18] and a[22:32]==b[22:32]
  for tag in A:
   if tag!=b'TXT2':assert A[tag]==B[tag]
   else:assert A[tag][0][8:16]==B[tag][0][8:16]
  assert bv==[tr[k].translate(ALIAS) if tr[k].strip() else v for k,v in zip(an,av)]
  total+=len(bv);original_bytes+=len(a);new_bytes+=len(b);paths.add(rel)
 # Source maps and rasters: only six reserved alias boxes per font may change.
 fonts=[('BeachBold_EU_01.tga','BeachBold_EU_01.bmp',[(175,18,199,63),(62,18,96,63),(106,18,146,63),(205,18,237,63),(154,18,172,63),(309,18,333,63)]),('ValleyBOLD_EU_01.tga','Valley_EU_01.bmp',[(102,12,116,31),(50,12,67,31),(70,12,80,31),(122,10,132,31),(83,12,96,31),(165,12,178,31)])]
 import os
 from font_work import glyph,info
 if os.environ.get("SFIP01_FONT_MODE")!="generated":
  for name,p in info().items():
   ta=np.array(Image.open(OUT/("GUI/Fonts/"+p["tga"])).convert("RGBA"));ba=np.array(Image.open(OUT/("GUI/Fonts/"+p["bmp"])).convert("RGB"))
   for g in p["glyphs"]:
    q,mask=glyph(name,g["text"]);l,t,r,b=q["roi"];w=q["metric_width"]
    assert np.array_equal(ta[t:b+1,l:r+1,3],mask) and np.all(ta[t:b+1,l:r+1,:3]==p["rgb"])
    assert np.all(ba[t,l:l+w]==(0,255,0)) and np.all(ba[t:b+1,l+w-1]==(0,255,0))
 for tga,bmp,boxes in fonts:
  for f,mode in [(tga,'RGBA'),(bmp,'RGB')]:
   rel='GUI/Fonts/'+f;a=np.array(Image.open(SOURCE/rel).convert(mode));b=np.array(Image.open(OUT/rel).convert(mode));assert a.shape==b.shape
   permitted=np.zeros(a.shape[:2],bool)
   for x,y,X,Y in boxes:
    assert not permitted[y:Y+1,x:X+1].any();permitted[y:Y+1,x:X+1]=True
    if mode=='RGBA':
     assert np.any(a[y:Y+1,x:X+1]!=b[y:Y+1,x:X+1]) and np.any(b[y:Y+1,x:X+1,3]>0)
    else:
     # A reused alias cell can retain its exact old width; validate its native green rectangle.
     q=b[y:Y+1,x:X+1];green=np.all(q==(0,255,0),axis=2)
     ys,xs=np.where(green);assert len(xs) and xs.min()==ys.min()==0 and ys.max()==Y-y
     end=xs.max();expected=np.zeros(green.shape,bool);expected[0,:end+1]=expected[-1,:end+1]=True;expected[:,0]=expected[:,end]=True
     assert np.array_equal(green,expected) and np.all(q[~green]==0)
   assert np.array_equal(a[~permitted],b[~permitted]);paths.add(rel)
 actual={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 assert actual==paths and len(paths)==14
 xml=ET.parse(ROOT/'yama/riivolution/SFIP01.xml')
 entries=xml.findall('.//patch/file')
 assert {(x.get('disc'),x.get('external')) for x in entries}=={('/'+p,'SFIP01/files/'+p) for p in paths}
 assert len(entries)==14
 print('HATA 0:',len(rows),'labels',total,'physical records; raw UTF-8, CTRL, all non-TXT2 sections, 12 glyph boxes, outside pixels and XML exact;',len(paths),'files;',sum((OUT/r).stat().st_size for r in paths),'bytes; MSBT source/output',original_bytes,new_bytes)
if __name__=='__main__':main()
