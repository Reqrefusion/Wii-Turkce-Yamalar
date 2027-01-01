"""DefineFont3 glyph outlines/advance/bounds for source-matched Scaleform fonts."""
import struct,zlib
CHARS='ğĞıİşŞçÇöÖüÜ'
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def rectsize(b,p):
 n=b[p]>>3;return (5+4*n+7)//8
def font(x):
 assert x[2]&0x8c==0x8c
 p=5+x[4];name=x[5:p];n=u16(x,p);base=p+2
 offs=struct.unpack_from('<'+'I'*(n+1),x,base)
 assert offs[0]==4*(n+1) and all(a<b for a,b in zip(offs,offs[1:]))
 c=base+offs[-1];codes=struct.unpack_from('<'+'H'*n,x,c)
 assert len(set(codes))==n
 shapes=[x[base+a:base+b] for a,b in zip(offs,offs[1:])]
 p=c+2*n;metrics=x[p:p+6];p+=6
 advances=[x[p+2*i:p+2*i+2] for i in range(n)];p+=2*n
 bounds=[]
 for i in range(n):
  k=rectsize(x,p);bounds.append(x[p:p+k]);p+=k
 count=u16(x,p);kern=x[p+2:];assert len(kern)==count*6
 pairs={}
 for i in range(count):
  a,b,k=struct.unpack_from('<HHh',kern,i*6);pairs[(a,b)]=k
 return x[:base-2],name,metrics,dict(zip(codes,zip(shapes,advances,bounds))),pairs
def packfont(header,metrics,glyphs,kern):
 n=len(glyphs);sh=bytearray();offsets=[];adv=[];bounds=[]
 for c,(s,a,b) in glyphs.items():
  offsets.append(4*(n+1)+len(sh));sh.extend(s);adv.append(a);bounds.append(b)
 offsets.append(4*(n+1)+len(sh))
 return header+struct.pack('<H',n)+struct.pack('<'+'I'*(n+1),*offsets)+sh+struct.pack('<'+'H'*n,*glyphs)+metrics+b''.join(adv)+b''.join(bounds)+struct.pack('<H',len(kern))+b''.join(struct.pack('<HHh',a,b,k) for (a,b),k in kern.items())
