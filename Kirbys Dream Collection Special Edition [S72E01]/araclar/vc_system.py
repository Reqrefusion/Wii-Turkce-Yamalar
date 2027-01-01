"""Three VC emulators' native 64-byte NUL-padded UI line arrays, no code/ROM edits."""
from pathlib import Path
import csv,hashlib,struct,xml.etree.ElementTree as ET,subprocess
HERE=Path(__file__).resolve().parent;GAME=HERE.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/dot_vc_sys'
PATHS={'vc/FC_yume/FC_yume.dol':(0x1e0fe0,0x1e12e0),'vc/SF_kby3/SF_kby3.dol':(0x5079e8,0x507ce8),'vc/SF_sdx/SF_sdx.dol':(0x504c50,0x504f50)}
EN=('Connect the Classic Controller','to the P1 Wii Remote or','press the A Button to return','to the Wii Menu.')
def sha(b):return hashlib.sha256(b).hexdigest()
def acquire():
 if all((SOURCE/'files'/n).is_file() for n in PATHS):return
 from yama_uret import WIT,WBFS
 SOURCE.mkdir(parents=True,exist_ok=True)
 cmd=[str(WIT),'extract',str(WBFS),'--dest',str(SOURCE),'--overwrite','--psel','DATA']
 for n in PATHS:cmd+=['--files','+*'+n]
 subprocess.run(cmd,check=True)
 assert all((SOURCE/'files'/n).is_file() for n in PATHS)
def rows():
 rr=list(csv.DictReader((GAME/'ceviri/vc_system.csv').open(encoding='utf-8-sig',newline='')));assert len(rr)==6 and {(r['path'],int(r['copy'])) for r in rr}=={(n,i) for n in PATHS for i in range(2)}
 return rr
def slot(t):
 assert '\0' not in t and '\n' not in t and '\r' not in t
 b=t.encode('latin1');assert 0<len(b)<64
 return b.ljust(64,b'\0')
def external(r):return 'S72E01/files/vc_system/'+Path(r['path']).stem+'_english_'+r['copy']+'.bin'
def payload(r):
 path=r['path'];o=int(r['offset'],0);assert o==PATHS[path][int(r['copy'])]
 data=(SOURCE/'files'/path).read_bytes();assert sha(data)==r['source_sha']
 secs=list(zip(struct.unpack_from('>11I',data,0x1c),struct.unpack_from('>11I',data,0x64),struct.unpack_from('>11I',data,0xac)))
 assert any(a<=o and o+256<=a+s for a,v,s in secs if s)
 en=tuple(r['EN'+str(i)] for i in range(1,5));assert en==EN;old=data[o:o+256];assert old==b''.join(slot(t) for t in en) and sha(old)==r['block_sha']
 return b''.join(slot(r['TR'+str(i)]) for i in range(1,5))
def build(yama,xml):
 acquire();root=yama/'riivolution';tree=ET.parse(xml);patch=tree.getroot().find('patch');assert patch is not None
 for r in rows():
  rel=external(r);p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);data=payload(r);p.write_bytes(data);ET.SubElement(patch,'file',disc='/'+r['path'],external=rel,offset=hex(int(r['offset'],0)),length=hex(len(data)),resize='false')
 ET.indent(tree);tree.write(xml,encoding='utf-8',xml_declaration=True)
