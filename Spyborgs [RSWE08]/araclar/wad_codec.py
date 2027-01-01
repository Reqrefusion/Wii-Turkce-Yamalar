"""Spyborgs native WAD v3: aligned members and absolute debug-name index."""
import struct
def read_wad(raw):
 assert raw[:8]==bytes.fromhex('0000000000030000')
 n=struct.unpack_from('>I',raw,0x98)[0];tail=struct.unpack_from('>I',raw,0x1c)[0];count=struct.unpack_from('>I',raw,0x20)[0]
 assert count==n+3 and struct.unpack_from('>I',raw,0x24)[0]==tail
 entries=[struct.unpack_from('>3I',raw,0xa0+12*i) for i in range(n)]
 pointers=[struct.unpack_from('>II',raw,tail+8*i) for i in range(count)]
 assert [h for h,_ in pointers[3:]]==[h for h,_,_ in entries]
 names={h:raw[o:raw.index(0,o)] for h,o in pointers}
 assert all(tail+8*count<=o<len(raw) for h,o in pointers)
 return entries,tail,pointers,names
def repack(raw,replacements):
 rows,tail,pt,names=read_wad(raw);assert set(replacements)<=set(h for h,_,_ in rows)
 assert all(l>0 and o>=0xa0+12*len(rows) for h,l,o in rows)
 head=rows[0][2];out=bytearray(raw[:head])
 for i,(h,l,o) in enumerate(rows):
  assert o>=head and o+l<=tail
  end=rows[i+1][2] if i+1<len(rows) else tail
  assert end>=o+l and end-o-l<32 and raw[o+l:end]==b'\0'*(end-o-l)
  data=replacements.get(h,raw[o:o+l]);new_o=len(out);out+=data;out+=b'\0'*(-len(out)%32)
  struct.pack_into('>III',out,0xa0+12*i,h,len(data),new_o)
 newtail=len(out);struct.pack_into('>I',out,0x1c,newtail);struct.pack_into('>I',out,0x24,newtail)
 for h,o in pt:out+=struct.pack('>II',h,o+newtail-tail)
 out+=raw[tail+8*len(pt):]
 return bytes(out)
