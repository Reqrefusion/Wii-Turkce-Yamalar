"""N64 emulation: two embedded English Shift-JIS ST10 system banks, data only."""
from pathlib import Path
import csv,hashlib,struct,subprocess,re,xml.etree.ElementTree as ET
GAME=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/dot_vc_sys'
DISC='vc/64_k64/64_k64.dol'
BANKS={'en':(0x17c9a0,0xfec),'eu':(0x17ea60,0xf90)}
SHA='4437b5e6d27c434d6c09c929fcba3f7206f36d5b98d5665f2fe5fadb91519165'
FALLBACK=str.maketrans('ÇçĞğİıÖöŞşÜü','CcGgIiOoSsUu')
IDS={0x1786067e,0x25d38bc6,0x2f8dcdd7,0x3a1f93a8,0x57d16861,0x7527596c,0x80e449bf,0xbb628dd1,0x341cfaa,0x6f936365,0xe1347c92,0x522bec0,0x19c2f27e,0xfb9476ce,0x27a3ccc2,0x5d3a795b,0xc0192ea3,0xb35aba8b,0xb4ac5276,0xecc5f9d8,0x98314f7,0x14a5b6e2,0x24b1085e,0x4016043d,0x92fbdc3e,0xb93dc9ea,0xc10f76f7,0xd6e8882d,0xe136b8c3,0xebb077f2,0xf6c5198f,0xfbb27b1c}
def sha(b):return hashlib.sha256(b).hexdigest()
def source():
 src=SOURCE/'files'/DISC
 if not src.is_file():
  from yama_uret import WIT,WBFS
  SOURCE.mkdir(parents=True,exist_ok=True)
  subprocess.run([str(WIT),'extract',str(WBFS),'--dest',str(SOURCE),'--overwrite','--psel','DATA','--files','+*'+DISC],check=True)
 b=src.read_bytes();assert sha(b)==SHA;return b

def parse(raw,lang):
 assert raw[:4]==b'ST10' and raw[10:28]==b'Japanese (Shift-JI' and raw[28:30]==lang.encode()
 count=struct.unpack_from('>H',raw,8)[0];assert count==35
 pos=32+count*16;entries=[]
 for i in range(count):
  k,o,o2,size,size2=struct.unpack_from('>IIIHH',raw,32+i*16);assert o==o2==pos and size==size2 and o%4==0
  end=o+size;assert raw[end]==0;pos=(end+4)//4*4;assert raw[end+1:pos]==b'\xbb'*(pos-end-1)
  entries.append((k,raw[o:end].decode('shift_jis')))
 assert len(set(k for k,v in entries))==count and not any(raw[pos:]);return raw[:32],entries,pos

def table():
 rr=list(csv.DictReader((GAME/'ceviri/vc_errors/n64_st10.csv').open(encoding='utf8',newline='')));assert len(rr)==64
 out={b:{} for b in BANKS}
 for r in rr:
  k=int(r['ID'],16);assert r['bank'] in out and k in IDS and k not in out[r['bank']];out[r['bank']][k]=r
 assert all(set(v)==IDS for v in out.values());return out

def pack(raw,lang,rr):
 header,entries,used=parse(raw,lang);assert used==len(raw)
 new=bytearray();records=bytearray();pos=32+16*len(entries)
 for k,en in entries:
  if k in rr:
   r=rr[k];assert r['EN']==en and r['TR'].translate(FALLBACK)==r['RENDER_TR'] and r['TR'].count('\n')==en.count('\n')
   text=r['RENDER_TR'];assert max(map(len,text.split('\n')))<=max(48,max(map(len,en.split('\n')))) and text.isascii() and re.findall(r'%ld',en)==re.findall(r'%ld',text)
  else:text=en
  d=text.encode('shift_jis');off=pos+len(new);records+=struct.pack('>IIIHH',k,off,off,len(d),len(d));new+=d+b'\0';new+=b'\xbb'*(-len(new)%4)
 result=header+records+new;assert len(result)<=len(raw);result+=bytes(len(raw)-len(result));assert parse(result,lang)[1]==[(k,rr[k]['RENDER_TR'] if k in rr else en) for k,en in entries];return bytes(result)

def build(yama,xml):
 b=source();rr=table();root=Path(yama)/'riivolution';tree=ET.parse(xml);pt=tree.getroot().find('patch');assert pt is not None
 for lang,(o,n) in BANKS.items():
  secs=list(zip(struct.unpack_from('>11I',b,0x1c),struct.unpack_from('>11I',b,0xac)));assert any(a<=o and o+n<=a+s for a,s in secs if s)
  result=pack(b[o:o+n],lang,rr[lang]);ext=f'S72E01/files/n64_vc/{lang}_st10.bin';dst=root/ext;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(result)
  ET.SubElement(pt,'file',disc='/'+DISC,external=ext,offset=hex(o),length=hex(n),resize='false')
 ET.indent(tree);tree.write(xml,encoding='utf-8',xml_declaration=True)
