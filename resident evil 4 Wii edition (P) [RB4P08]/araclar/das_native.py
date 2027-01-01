"""Fixed-size English MDT slices in native RE4 DAS wrappers."""
from __future__ import annotations
from pathlib import Path
import csv
import hashlib
import os
import struct
import extra_native as N

ROOT=Path(__file__).resolve().parents[1]
# File guards: full size and full SHA256, embedded DAT size, table count.
SOURCES={
 "core.das":(2653536,"a1d5a03d5e519b7ba85f71d3e97f93afde623c54981a72c9dcc880b8839ab5f2",2424032,38),
 "memcard.das":(108416,"772407227a674d14d7040809f41b1db09663bf2c711d09a6c9fdc736df63254b",106368,2),
}
# Actual member start, member size, English slot start, capacity, rows, member SHA, slot SHA.
TARGETS={
 ("core.das",6):(1524416,54048,1530460,8832,186,"72510364b51b822bcbdcab00d47854865a5eb99df5c502d18189e43c13125f87","0ba0630bbb5c22f310af389e36f4830921b2dd1be6ba7db5792940d633d36236"),
 ("core.das",17):(1667584,71296,1675292,11936,272,"5ac4f13ffbe4220862389fb4d642d203e30edb52fd3457e6496dc5e9e28a2384","fde5f392dd88726cd76fc70f99ad56a380ade1c0f48a1e0ec3c793b864dc9e27"),
 ("core.das",23):(1757120,10976,1758204,1824,10,"191d6cfa6107384011d910ba89278a2319fe80aa6e8973e849d07a35d73dbe30","5563bb56e66b0fe23014ad514a4dc280f7d100f7eb8230af9b5b7d1b25df1ade"),
 ("core.das",24):(1768096,15936,1768892,3424,14,"0a9af65feb3ad195e5701bb2a273cda8a8ceba7880956778c27cbc6ec6e49991","0f8a1a8b47e312fdc54abac7b34bf428cc35db02577f77d6743743b99253090d"),
 ("memcard.das",1):(16672,90720,25116,15200,61,"fa2a1811510cd0efd494c21999520fe561620da992e08c88f211be13b7cab153","9bfcafb3b3fecc5fe44b7ef6080f947c5ee430eb05ec10604bec4bba2bb0f9b2"),
}

def sha(b):return hashlib.sha256(b).hexdigest()
def source_dir(kay):
 d=[kay/"files/Etc",kay.parent.parent/"etc_sample/files/Etc",Path.home()/"AppData/Local/Temp/opencode/wii/RB4P08/etc_sample/files/Etc"]
 if os.getenv("RB4P08_DAS_SOURCE"):
  d.insert(0,Path(os.environ["RB4P08_DAS_SOURCE"]))
 for p in d:
  if all((p/n).is_file() for n in SOURCES):return p
 raise FileNotFoundError("Extract RB4P08 core.das and memcard.das originals (README).")

def filename(key):
 return f"{key[0]}.m{key[1]}.en.bin"

def slot(Y,key,b):
 name,i=key
 size,source_sha,dat_size,count=SOURCES[name]; m_off,m_len,off,n,c,m_sha,s_sha=TARGETS[key]
 assert len(b)==size and sha(b)==source_sha
 assert b[:32]==b"\xca\xb6\xbe\x20"*8
 assert struct.unpack_from(">I",b,0x24)[0]==dat_size and struct.unpack_from(">I",b,0x2c)[0]==1024
 x=b[1024:1024+dat_size]
 nres,fc,rs=Y.dat_coz(x)
 assert nres==count and fc[i]==b"MDT\0"
 offsets=struct.unpack_from(">%dI"%count,x,16)
 assert 1024+offsets[i]==m_off
 y=rs[i]
 assert len(y)==m_len and sha(y)==m_sha and struct.unpack_from(">I",y)[0]==6
 langs=struct.unpack_from(">6I",y,4)
 assert langs[0]==28 and all(a<b for a,b in zip(langs,langs[1:])) and langs[-1]<len(y)
 assert m_off+langs[1]==off and langs[2]-langs[1]==n
 z=y[langs[1]:langs[2]]
 assert sha(z)==s_sha and struct.unpack_from(">I",z,4)[0]==c
 return z

def rows(root):
 rr=list(csv.DictReader((root/"ceviri/das_ui.csv").open(encoding="utf-8-sig",newline="")))
 groups={}
 for r in rr:groups.setdefault((r["file"],int(r["member"])),[]).append(r)
 assert len(rr)==543 and set(groups)==set(TARGETS)
 return groups

def build(Y,kay,root=ROOT):
 src=source_dir(kay)
 rr=rows(root)
 full={n:(src/n).read_bytes() for n in SOURCES}
 patches={}
 for key,t in TARGETS.items():
  z=slot(Y,key,full[key[0]])
  rows_=rr[key]
  assert len(rows_)==t[4] and all(int(r["row"])==j and r["source_sha256"]==sha(full[key[0]]) and r["slot_sha256"]==sha(z) and r["TR"] for j,r in enumerate(rows_))
  new=N.replace_mdt(Y,z,rows_)
  assert len(new)<=len(z),key
  new+=bytes(len(z)-len(new))
  patches[key]=new
 for key,b in patches.items():
  path=Y.YAMA/"overlays"/filename(key)
  path.parent.mkdir(parents=True,exist_ok=True)
  path.write_bytes(b)
  print("DAS",key,len(rr[key]),"changed",sum(r["EN"]!=r["TR"] for r in rr[key]),"overlay",len(b))
 return patches
