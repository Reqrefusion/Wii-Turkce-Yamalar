"""Independent N64 ST10 embedded English-bank structure, source-bound proof."""
from pathlib import Path
import csv,hashlib,struct,re,xml.etree.ElementTree as ET
from n64_vc import GAME,SOURCE,DISC,BANKS,SHA

def native(block,lang):
 assert block[:4]==b'ST10' and block[10:28]==b'Japanese (Shift-JI' and block[28:30]==lang.encode();n=int.from_bytes(block[8:10],'big');assert n==35
 pos=32+16*n;records={}
 for i in range(n):
  j=32+16*i;k,o,oo,z,zz=struct.unpack_from('>IIIHH',block,j);assert k not in records and o==oo==pos and z==zz and o%4==0
  end=o+z;assert end<len(block) and block[end]==0;pos=(end+4)//4*4;assert block[end+1:pos]==bytes([187])*(pos-end-1)
  raw=block[o:end];records[k]=raw
 assert not any(block[pos:]);return block[:32],records,pos

def verify(root):
 root=Path(root);src=(SOURCE/'files'/DISC).read_bytes();assert hashlib.sha256(src).hexdigest()==SHA
 rows=list(csv.DictReader((GAME/'ceviri/vc_errors/n64_st10.csv').open(encoding='utf8',newline='')));assert len(rows)==64 and len({(r['bank'],r['ID']) for r in rows})==64
 xml=ET.parse(root/'S72E01.xml');nodes={x.get('external'):x for x in xml.findall('.//file') if '/n64_vc/' in x.get('external','')};assert len(nodes)==2
 sections=[(int.from_bytes(src[0x1c+4*j:0x20+4*j],'big'),int.from_bytes(src[0xac+4*j:0xb0+4*j],'big')) for j in range(11)]
 code=[(int.from_bytes(src[4*j:4*j+4],'big'),int.from_bytes(src[0x90+4*j:0x94+4*j],'big')) for j in range(7)]
 overlay=bytearray(src);changed=unchanged=fallbacks=0
 for lang,(o,n) in BANKS.items():
  assert sum(a<=o and o+n<=a+s for a,s in sections if s)==1 and all(o+n<=a or o>=a+s for a,s in code if s)
  ext=f'S72E01/files/n64_vc/{lang}_st10.bin';assert nodes[ext].attrib=={'disc':'/'+DISC,'external':ext,'offset':hex(o),'length':hex(n),'resize':'false'}
  a=src[o:o+n];b=(root/ext).read_bytes();assert len(b)==n
  h,x,u=native(a,lang);H,y,v=native(b,lang);assert h==H and list(x)==list(y) and u==n and v<=u
  selected={int(r['ID'],16):r for r in rows if r['bank']==lang};assert len(selected)==32 and selected.keys()<=x.keys()
  for k,old in x.items():
   if k not in selected:assert y[k]==old;unchanged+=1;continue
   r=selected[k];en=old.decode('shift_jis');expected=r['TR'].translate(str.maketrans('ÇçĞğİıÖöŞşÜü','CcGgIiOoSsUu'));assert en==r['EN'] and expected==r['RENDER_TR'] and expected.count('\n')==en.count('\n') and expected.isascii() and re.findall(r'%ld',en)==re.findall(r'%ld',expected) and max(map(len,expected.split('\n')))<=max(48,max(map(len,en.split('\n')))) and expected.encode('shift_jis')==y[k] and old!=y[k]
   changed+=1;fallbacks+=sum(a!=b for a,b in zip(r['TR'],expected))
  overlay[o:o+n]=b
 restored=overlay[:]
 for o,n in BANKS.values():restored[o:o+n]=src[o:o+n]
 assert restored==src and changed==64 and unchanged==6
 # Other eight source ST10 language banks and all ROM/code/data outside the two ranges retain their original bytes.
 print(f'N64 VC ST10 HATA 0: 2 English banks, 64 changed / {unchanged} unchanged records, {fallbacks} Shift-JIS display fallback occurrences, {sum(n for o,n in BANKS.values())} bytes; other native data/code exact')
 return len(nodes),fallbacks
