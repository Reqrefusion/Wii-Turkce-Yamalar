"""Independent fixed-line source/byte and FST validation, all non-English data unchanged."""
from pathlib import Path
import csv,hashlib,struct,xml.etree.ElementTree as ET
from vc_system import SOURCE,PATHS,GAME

def verify(root):
 root=Path(root);xml=ET.parse(root/'S72E01.xml');nodes={x.get('external'):x for x in xml.findall('.//file') if '/vc_system/' in x.get('external','')}
 rr=list(csv.DictReader((GAME/'ceviri/vc_system.csv').open(encoding='utf8',newline='')));assert len(rr)==len(nodes)==6
 for path,offsets in PATHS.items():
  src=(SOURCE/'files'/path).read_bytes();out=bytearray(src);used=set()
  for r in rr:
   if r['path']!=path:continue
   i=int(r['copy']);o=int(r['offset'],0);assert o==offsets[i] and i not in used;used.add(i)
   data_sections=[(struct.unpack_from('>I',src,0x1c+4*j)[0],struct.unpack_from('>I',src,0xac+4*j)[0]) for j in range(11)]
   text_sections=[(struct.unpack_from('>I',src,4*j)[0],struct.unpack_from('>I',src,0x90+4*j)[0]) for j in range(7)]
   assert sum(z<=o and o+256<=z+n for z,n in data_sections if n)==1
   assert all(o+256<=z or o>=z+n for z,n in text_sections if n)
   ext='S72E01/files/vc_system/'+Path(path).stem+'_english_'+str(i)+'.bin';node=nodes[ext]
   assert node.attrib=={'disc':'/'+path,'external':ext,'offset':hex(o),'length':'0x100','resize':'false'}
   b=(root/ext).read_bytes();assert len(b)==256 and hashlib.sha256(src).hexdigest()==r['source_sha'] and hashlib.sha256(src[o:o+256]).hexdigest()==r['block_sha']
   for j in range(4):
    a=src[o+j*64:o+(j+1)*64];t=b[j*64:(j+1)*64];en,end=a.split(b'\0',1);tr,tail=t.split(b'\0',1);assert not any(end) and not any(tail) and en.decode('latin1')==r['EN'+str(j+1)] and tr.decode('latin1')==r['TR'+str(j+1)] and en!=tr
   out[o:o+256]=b
  assert used=={0,1};restored=out[:]
  for o in offsets:restored[o:o+256]=src[o:o+256]
  assert restored==src
  # The selected English arrays are followed by French and Spanish originals.
  assert b'Veuillez connecter une manette' in src[offsets[0]+256:offsets[0]+512]
  assert b'Conecta' in src[offsets[0]+512:offsets[0]+768]
 print('VC SYSTEM HATA 0: 3 DOL data-only FST targets / 6 sparse ranges / 24 fixed Latin-1 lines; all other original bytes exact')
 return len(nodes)
