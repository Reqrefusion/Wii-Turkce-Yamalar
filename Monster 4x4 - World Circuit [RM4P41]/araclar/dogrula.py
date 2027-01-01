#!/usr/bin/env python3
"""Independent source row, native encoding/CRLF, glyph and FST verifier."""
import argparse,csv,hashlib,re,struct,collections
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RM4P41\kaynak\files\data')
FST=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RM4P41\audit_fst\sys\fst.bin')
PATCH=ROOT/'yama/riivolution'
FONT_SHA='97dd84dadea01dc2ba74053156500ceb90c89fb985db3228ef623f3343efd5b4'
FST_SHA='e62484cfca0bfd7fabc42eab012d60877ab11da067f089e2000ce77f3639945c'
INV={0x83:'ğ',0x88:'Ğ',0x8a:'ı',0x8b:'İ',0x8c:'ş',0x8e:'Ş'}
MARKER=re.compile(r'%[-+0# .\d]*[sdifuxXc%]|<-|->|\+|\*|×|Ø|\[.*?\]|\{.*?\}')
def sha(x):return hashlib.sha256(x).hexdigest()
def load(name):
 with (ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def native_decode(data):
 return ''.join(INV[i] if i in INV else bytes([i]).decode('cp1252') for i in data)
def fst_paths(data):
 n=struct.unpack_from('>I',data,8)[0];assert n>0 and 12*n<len(data)
 pool=data[12*n:];stack=[(n,'')];out={}
 for i in range(1,n):
  while i>=stack[-1][0]:stack.pop()
  word,offset,size=struct.unpack_from('>III',data,12*i);namepool=word&0xffffff;end=pool.index(0,namepool)
  name=pool[namepool:end].decode('ascii');path=stack[-1][1]+'/'+name
  if word>>24:assert i<size<=n;stack.append((size,path))
  else:assert path not in out;out[path]=size
 return out
def validate(source,fst):
 manifest=load('kaynaklar.csv');rows=load('sozluk.csv');assert len(manifest)==16 and len(rows)==2727
 groups=collections.defaultdict(list)
 for r in rows:groups[r['file']].append(r)
 assert {m['path'] for m in manifest}==set(groups)=={f.relative_to(source).as_posix() for f in (source/'others/dict').rglob('*.txt')}
 target=PATCH/'RM4P41/files/data';paths={'font2.raw',*groups};assert {f.relative_to(target).as_posix() for f in target.rglob('*') if f.is_file()}==paths
 alias_count=changed=0
 for f in manifest:
  rel=f['path'];original=(source/rel).read_bytes();patched=(target/rel).read_bytes()
  assert sha(original)==f['sha256'] and len(original)==int(f['bytes'])
  old=original.decode('cp1252').splitlines();assert patched.endswith(b'\r\n');new=patched[:-2].split(b'\r\n')
  assert len(old)==len(new)==int(f['rows'])==len(groups[rel])
  for k,(a,b,r) in enumerate(zip(old,new,groups[rel])):
   assert int(r['line'])==k and r['file']==rel
   assert b'\r' not in b and b'\n' not in b and b'\0' not in b
   if ' ' not in a:
    assert r['kind']=='literal' and r['id']=='' and a==r['SRC']==r['TR'] and b==a.encode('cp1252');continue
   aid,atext=a.split(' ',1);bid,btext=b.split(b' ',1)
   assert r['kind']=='text' and aid==r['id']==bid.decode('ascii') and atext==r['SRC']
   translated=native_decode(btext);assert r['TR']==translated
   assert MARKER.findall(atext)==MARKER.findall(translated),(rel,k,atext,translated)
   alias_count+=sum(c in INV for c in btext);changed+=translated!=atext
 # Verify exact native font file/source dimensions; outside the six cells compare every byte.
 old=(source/'font2.raw').read_bytes();new=(target/'font2.raw').read_bytes()
 assert len(old)==len(new)==65536 and sha(old)==FONT_SHA
 from font_work import verify_saved
 assert verify_saved(source,new)==6
 allowed=set();counts=[]
 for slot,char in INV.items():
  row,col=divmod(slot-32,16);x,y=col*16,row*32
  actual=bytes(new[(y+j)*256+x+i] for j in range(32) for i in range(16));assert any(v<255 for v in actual)
  pos={y0*256+x0 for y0 in range(y,y+32) for x0 in range(x,x+16)};assert not allowed&pos;allowed|=pos
  counts.append(sum(old[k]!=new[k] for k in pos))
 assert all(a==b or k in allowed for k,(a,b) in enumerate(zip(old,new))) and all(counts)
 # FST disc path inventory and sizes; no non-patchable resource included.
 fst_data=fst.read_bytes();assert sha(fst_data)==FST_SHA;inventory=fst_paths(fst_data)
 xml=ET.parse(PATCH/'RM4P41.xml').getroot()
 assert xml.tag=='wiidisc' and xml.find('id').attrib=={'game':'RM4P'}
 entries=xml.findall('./patch/file');assert len(entries)==len(paths)==17
 found=set()
 for entry in entries:
  disc=entry.attrib['disc'];assert disc.startswith('/data/') and disc in inventory and disc not in found
  rel=disc[len('/data/'):];assert rel in paths and entry.attrib['external']=='RM4P41/files/data/'+rel
  assert (PATCH/entry.attrib['external']).is_file() and inventory[disc]==(source/rel).stat().st_size
  found.add(disc)
 assert found=={'/data/'+r for r in paths}
 print('HATA 0 |',len(rows),'physical lines',changed,'changed text rows',alias_count,'native alias glyphs',sum(counts),'changed font pixels',len(entries),'FST targets',sum((target/r).stat().st_size for r in paths),'bytes')
 print('Control markers: all exact, including the restored French +, numerical placeholders, buttons and arrows.')
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--fst',type=Path,default=FST);a=p.parse_args();validate(a.source,a.fst)
if __name__=='__main__':main()
