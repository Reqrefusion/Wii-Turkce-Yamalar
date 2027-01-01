"""Independent native scene validation: prove only specified texture payloads change."""
from format import GAME,chunks
import csv,hashlib
import font
IDS={0x37c4721b,0x8956964d}
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(h,old,new):
 with (GAME/'ceviri/scene_ui.csv').open(encoding='utf-8-sig',newline='') as f:
  spec={int(r['texture'],16):r for r in csv.DictReader(f) if int(r['entry'],16)==h}
 assert h in IDS and len(old)==len(new);o=list(chunks(old));n=list(chunks(new));assert [(t,p,len(v)) for t,p,v in o]==[(t,p,len(v)) for t,p,v in n]
 reconstructed=bytearray(old);seen=set()
 for (tag,pos,src),(_,_,dst) in zip(o,n):
  if tag!=b'PTEX':assert src==dst;continue
  a,b=font.parse_tex(src),font.parse_tex(dst);assert a.keys()==b.keys()
  for k,(x,raw) in a.items():
   y,target=b[k];assert x==y and len(raw)==len(target)
   if k not in spec:assert raw==target;continue
   r=spec[k];assert sha(raw)==r['source_sha256'] and x[1]==2 and x[2:4]==(int(r['width']),int(r['height'])) and target!=raw
   w,hh=x[2:4];before=font.decode_atlas(x,raw).crop((0,0,w,hh));after=font.decode_atlas(y,target).crop((0,0,w,hh))
   assert before.tobytes()!=after.tobytes() and after.getchannel('A').getbbox() and len(set(after.getchannel('A').getdata()))>1
   from scene_ui import render
   assert render(x,raw,r)==target
   at=pos+16+x[6];reconstructed[at:at+len(raw)]=target;seen.add(k)
 assert seen==set(spec) and bytes(reconstructed)==new
 return len(seen)
