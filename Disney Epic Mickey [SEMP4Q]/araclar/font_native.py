"""Scaleform CFX DefineFont3: copy exact Turkish outlines/metrics into shared font library."""
from pathlib import Path
import struct,zlib
from dict_codec import S
DIR='HUDElements/Flash/cooked/'
EN=DIR+'font_en.gfx';LIB=DIR+'gfxfontlib.gfx'
CHARS='ğĞıİşŞçÇöÖüÜ'
def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def rectsize(b,p):
 n=b[p]>>3;return (5+4*n+7)//8
def tags(d):
 assert d[:3]==b'CFX';b=zlib.decompress(d[8:]);assert len(b)+8==u32(d,4)
 off=rectsize(b,0)+4;header=b[:off];out=[]
 while off<len(b):
  h=u16(b,off);t=h>>6;l=h&63;off+=2
  if l==63:l=u32(b,off);off+=4
  x=b[off:off+l];assert len(x)==l;off+=l;out.append((t,x))
  if t==0:break
 assert off==len(b)
 return header,out
def pack(d,header,tt):
 out=bytearray(header)
 for t,x in tt:
  out.extend(struct.pack('<H',(t<<6)|min(len(x),63)))
  if len(x)>=63:out.extend(struct.pack('<I',len(x)))
  out.extend(x)
 return d[:4]+struct.pack('<I',len(out)+8)+zlib.compress(out,9)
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
def donor_font(d):
 _,ts=tags(d);return {f[1]:f for t,x in ts if t==75 for f in [font(x)]}
def patch(en,lib):
 D=donor_font(en);h,ts=tags(lib);out=[]
 for t,x in ts:
  if t!=75:out.append((t,x));continue
  header,name,metrics,glyphs,kern=font(x)
  _,_,dm,dg,dk=D[name]
  assert all(ord(c) in dg for c in CHARS)
  # Library has no indexed text records: merge exact native glyph records in Unicode order.
  missing={ord(c) for c in CHARS if ord(c) not in glyphs}
  from native_inputs import font_record
  for c in sorted(missing):glyphs[c]=font_record(en,lib,name,x,c,dg[c])
  # no replacement of original kerning; add donor pairs involving newly supplied code.
  for (a,b),k in dk.items():
   if (a in missing or b in missing) and a in glyphs and b in glyphs:
    kern.setdefault((a,b),k)
  new=packfont(header,metrics,dict(sorted(glyphs.items())),dict(sorted(kern.items())));out.append((t,new))
 return pack(lib,h,out)
def verify(en,old,new):
 D=donor_font(en);h,a=tags(old);H,b=tags(new);assert h==H and len(a)==len(b)
 total=0
 for (t,x),(T,y) in zip(a,b):
  assert t==T
  if t!=75:assert x==y;continue
  hd,name,m,g,k=font(x);HD,N,M,G,K=font(y)
  assert hd==HD and name==N and m==M and tuple(G)==tuple(sorted(G))
  assert all(v==G[c] for c,v in g.items())
  assert all(v==K[p] for p,v in k.items())
  dg=D[name][3];dk=D[name][4]
  assert set(G)-set(g)=={ord(c) for c in CHARS if ord(c) not in g}
  for c in CHARS:
   q=ord(c);assert q in G and q in dg and len(G[q][0])>2
   if q not in g:
    from native_inputs import verify_font
    verify_font(en,old,name,x,q,dg[q],G[q])
   total+=1
  for pair,v in K.items():
   if pair not in k:assert pair in dk and v==dk[pair] and any(c not in g for c in pair)
 return total
if __name__=='__main__':
 en=(S/EN).read_bytes();lib=(S/LIB).read_bytes();new=patch(en,lib)
 print('HATA0',verify(en,lib,new),'glyphs in shared fonts; English source already complete')

