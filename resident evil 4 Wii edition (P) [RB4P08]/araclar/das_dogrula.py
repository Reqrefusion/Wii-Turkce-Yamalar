"""Independent DAS fixed-slot verifier. Reconstruct both patched source files in memory."""
import csv
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
import extra_dogrula as D

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={("core.das",6):(1530460,8832,186),("core.das",17):(1675292,11936,272),
 ("core.das",23):(1758204,1824,10),("core.das",24):(1768892,3424,14),("memcard.das",1):(25116,15200,61)}

def sha(b):return hashlib.sha256(b).hexdigest()
def uint(b,i):return int.from_bytes(b[i:i+4],"big")

def parse(b,member):
 assert b[:32]==b"\xca\xb6\xbe\x20"*8
 off=uint(b,44)
 length=uint(b,36)
 assert off==1024 and off+length<=len(b)
 block=b[off:off+length]
 n=uint(block,0)
 assert member<n and block[4:16]==bytes(12)
 offsets=[uint(block,16+4*j) for j in range(n)]
 fcc=[block[16+4*n+4*j:20+4*n+4*j] for j in range(n)]
 assert fcc[member]==b"MDT\0" and offsets[0]==(16+8*n+31)&~31
 assert all(a<b for a,b in zip(offsets,offsets[1:])) and offsets[-1]<len(block)
 a=offsets[member]
 z=block[a:offsets[member+1] if member+1<n else len(block)]
 assert uint(z,0)==6
 lo=[uint(z,4+4*j) for j in range(6)]
 assert lo[0]==28 and all(a<b for a,b in zip(lo,lo[1:])) and lo[-1]<len(z)
 langs=[z[o:lo[j+1] if j<5 else len(z)] for j,o in enumerate(lo)]
 return off+a+lo[1],langs,(offsets,fcc,lo)

def verify(Y,kay,root=ROOT):
 import das_native as N
 src=N.source_dir(kay)
 originals={name:(src/name).read_bytes() for name,_ in EXPECTED}
 rr=list(csv.DictReader((root/"ceviri/das_ui.csv").open(encoding="utf-8-sig",newline="")))
 assert len(rr)==543
 groups={}
 for row in rr:groups.setdefault((row["file"],int(row["member"])),[]).append(row)
 assert set(groups)==set(EXPECTED)
 xml=ET.parse(Y.YAMA.parent/(Y.ID6+".xml")).getroot()
 nodes=[e for e in xml.iter("file") if e.get("disc","").startswith("/Etc/")]
 assert len(nodes)==5
 source_paths=Y.riivolution_xml.disk_envanteri(Y.ID6)
 spans={n:[] for n in originals}
 seen=set()
 changed=preserved=payload=changed_bytes=0
 unique=set()
 unique_changed=set()
 for e in nodes:
  name=e.get("disc").rsplit("/",1)[1]
  assert source_paths[e.get("disc").casefold()]==e.get("disc")
  old=originals[name]
  off=int(e.get("offset"),0)
  n=int(e.get("length"),0)
  key=next(k for k,t in EXPECTED.items() if k[0]==name and t[:2]==(off,n))
  assert key not in seen
  seen.add(key)
  i=key[1]
  assert e.attrib=={"disc":f"/Etc/{name}","external":f"{Y.ID6}/overlays/{name}.m{i}.en.bin","offset":hex(off),"length":hex(n),"resize":"false"}
  slot_off,langs,table=parse(old,i)
  assert slot_off==off and len(langs[1])==n
  original=langs[1]
  data=(Y.YAMA/"overlays"/f"{name}.m{i}.en.bin").read_bytes()
  assert len(data)==n
  oldmagic,a=D.mdt(original,Y)
  newmagic,b=D.mdt(data,Y)
  rows_=groups[key]
  assert oldmagic==newmagic and len(a)==len(b)==len(rows_)==EXPECTED[key][2]
  assert [r["EN"] for r in rows_]==Y.metin_coz(original,0,len(a))
  newtext=Y.metin_coz(data,0,len(a))
  for j,(r,(ar,aw),(br,bw)) in enumerate(zip(rows_,a,b)):
   assert int(r["row"])==j and r["source_sha256"]==sha(old) and r["slot_sha256"]==sha(original) and r["raw_sha256"]==sha(ar)
   assert D.nonline(r["EN"])==D.nonline(r["TR"]) and r["TR"]
   unique.add(r["EN"])
   if r["EN"]==r["TR"]:
    assert bw==aw and br.startswith(ar) and not any(br[len(ar):])
    preserved+=1
   else:
    assert bw==D.expected(Y,r["TR"]) and newtext[j]==r["TR"].replace("'",chr(0x2019))
    changed+=1
    unique_changed.add(r["EN"])
  spans[name].append((off,n,i,data,langs,table))
  changed_bytes+=sum(a!=b for a,b in zip(original,data))
  payload+=n
  print("DAS HATA 0",name,i,len(rows_),"rows; exact source metadata")
 assert seen==set(EXPECTED)
 for name,parts in spans.items():
  original=originals[name]
  cursor=0
  rebuilt=bytearray(original)
  for off,n,i,data,oldlangs,table in sorted(parts):
   assert cursor<=off and off+n<=len(original)
   rebuilt[off:off+n]=data
   cursor=off+n
  rebuilt=bytes(rebuilt)
  assert len(rebuilt)==len(original)
  cursor=0
  for off,n,i,data,oldlangs,table in sorted(parts):
   assert rebuilt[cursor:off]==original[cursor:off]
   assert rebuilt[off:off+n]==data
   noff,langs,ntable=parse(rebuilt,i)
   assert noff==off and ntable==table and all(a==b for j,(a,b) in enumerate(zip(oldlangs,langs)) if j!=1)
   cursor=off+n
  assert rebuilt[cursor:]==original[cursor:]
 assert changed==450 and preserved==93 and payload==41216
 return dict(physical_records=543,unique_records=len(unique),changed=changed,unique_changed=len(unique_changed),raw_preserved=preserved,overlay_bytes=payload,changed_bytes=changed_bytes)
