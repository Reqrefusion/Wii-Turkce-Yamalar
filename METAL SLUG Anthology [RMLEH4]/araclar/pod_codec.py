from pathlib import Path
import struct,zlib,mmap
G=Path(__file__).resolve().parents[1];T=Path.home()/'AppData/Local/Temp/opencode/wii/RMLEH4';ART=T/'kaynak/DATA/files';SRC=T/'select/DATA/files';MAIN=T/'select/DATA/sys/main.dol'
REV=bytes(int(f'{x:08b}'[::-1],2) for x in range(256))
def crc(data):return int.from_bytes((zlib.crc32(data.translate(REV))^0xffffffff).to_bytes(4,'little').translate(REV),'big')
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def pod(b):
 assert b[:4]==b'POD3' and u32(b,4)==crc(b[8:0x120]);n=u32(b,0x58);off=u32(b,0x108);sz=u32(b,0x110);base=off+20*n;end=base+sz
 assert end<=len(b) and u32(b,0x10c)==crc(b[off:end]) and u32(b,0x11c)==crc(b[end:]);rows=[]
 for i in range(n):
  p=off+20*i;k,z,o,t,c=struct.unpack_from('<5I',b,p);assert k<sz and o+z<=off and o%32==0
  p2=b.find(b'\0',base+k,end);assert p2>=0
  name=b[base+k:p2].decode('ascii');rows.append((name,k,z,o,t,c,p))
 assert len({r[0] for r in rows})==n
 return rows,off,base,end

def rebuild_pod(b,updates):
 rows,off,base,end=pod(b);assert set(updates)<=set(r[0] for r in rows)
 dir=bytearray(b[off:end]); ext=bytearray();append=(len(b)+31)//32*32
 for name,k,z,o,t,c,p in rows:
  if name not in updates:continue
  assert crc(b[o:o+z])==c;new=updates[name];np=append+len(ext);ext+=new;ext+=bytes((-len(ext))%32);struct.pack_into('<5I',dir,p-off,k,len(new),np,t,crc(new))
 no=append+len(ext);ext+=dir;ext+=b[end:];header=bytearray(b[:0x120]);struct.pack_into('<II',header,0x108,no,crc(dir));struct.pack_into('<I',header,4,crc(header[8:]));return [(0,bytes(header),False),(append,bytes(ext),True)]

def dol_sections(b):
 out=[]
 for i in range(18):
  o,a,z=[struct.unpack_from('>I',b,k+4*i)[0] for k in [0,0x48,0x90]]
  if z:assert o+z<=len(b);out.append((o,a,z))
 return out

def memory(b,o,size):
 for p,a,z in dol_sections(b):
  if p<=o and o+size<=p+z:return a+o-p
 raise ValueError(hex(o))
