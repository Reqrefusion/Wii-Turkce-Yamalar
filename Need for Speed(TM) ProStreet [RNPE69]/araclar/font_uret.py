"""SAV-safe ProStreet native FNTG/I4 bitmap glyph extension.
Only modifies known English UI font resources; never changes audio data."""
import struct, math, collections
NEEDED='ĞğİıŞş'
def round_up(n,a): return (n+a-1)//a*a
def glyphs(q):
 assert q[:4]==b'FNTG'
 n=struct.unpack_from('>H',q,10)[0]
 s,e=struct.unpack_from('>2I',q,20)
 assert s==128 and e==s+16*n
 g={struct.unpack_from('>H',q,i)[0]:q[i:i+16] for i in range(s,e,16)}
 assert len(g)==n and list(g)==sorted(g)
 return s,e,g
class Atlas:
 def __init__(self,b,w,h):
  assert len(b)==w*h//2 and w%8==h%8==0
  self.b=bytearray(b);self.w=w;self.h=h
  self.bg=collections.Counter(b[-1024:]).most_common(1)[0][0]>>4
  assert self.bg in (11,15)
 def coords(self,x,y):
  assert 0<=x<self.w and 0<=y<self.h
  return (y//8*(self.w//8)+x//8)*32+(y%8)*4+(x%8)//2,4 if x%2==0 else 0
 def get(self,x,y):
  o,s=self.coords(x,y);return (self.b[o]>>s)&15
 def put(self,x,y,v):
  o,s=self.coords(x,y);self.b[o]=(self.b[o]&~(15<<s))|(v<<s)
 def image(self,r,scale):
  x,y=struct.unpack_from('>2H',r,4)
  w,h=r[2:4]
  return [[self.get(i,j) for i in range(x//scale,math.ceil((x+w)/scale))] for j in range(y//scale,math.ceil((y+h)/scale))]
def center(row,w,bg):
 # Crop/pad centered, retaining the mark's central pixels.
 if len(row)>w:
  i=(len(row)-w)//2;return row[i:i+w]
 a=(w-len(row))//2;return [bg]*a+list(row)+[bg]*(w-len(row)-a)
def build_glyph(cp,g,a,scale):
 c=chr(cp)
 bases={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}
 base=bases[c];r=bytearray(g[ord(base)]);img=a.image(r,scale);w=len(img[0]);bg=a.bg
 dy=0
 if c in 'Şş':
  mark='Ç' if c=='Ş' else 'ç'
  m=a.image(g[ord(mark)],scale);b=a.image(g[ord('C' if c=='Ş' else 'c')],scale)
  extra=max(2,len(m)-len(b))
  tail=m[-extra:];img=img+[center(row,w,bg) for row in tail]
 elif c=='İ':
  mark=a.image(g[ord('Ż')],scale)
  plain=a.image(g[ord('Z')],scale)
  extra=max(2,len(mark)-len(plain))
  top=mark[:extra];img=[center(row,w,bg) for row in top]+img;dy=-len(top)*scale
 elif c in 'Ğğ':
  ring='Å' if c=='Ğ' else 'å'
  m=a.image(g[ord(ring)],scale);b=a.image(g[ord('A' if c=='Ğ' else 'a')],scale)
  extra=max(2,len(m)-len(b))
  # Lower half of the existing ring is a rounded breve; keep its curved
  # bottom and remove the upper half. Source pixels retain native SDF style.
  top=m[:extra];cut=max(1,len(top)//3)
  arc=top[cut:]
  if not arc or all(all(v==bg for v in row) for row in arc):
   arc=top
  # For very small fonts accent needs at least 2 physical rows.
  if len(arc)<2:arc=top[-2:]
  arc=[center(row,w,bg) for row in arc]
  img=arc+[[bg]*w]+img;dy=-(len(arc)+1)*scale
 elif c=='ı':
  # The mixed-case body font has a detached dot. Remove rows above stem
  # by locating the first separator row (all background).
  cut=0
  for i,row in enumerate(img[:max(2,len(img)//2)]):
   if i>0 and all(abs(v-bg)<=1 for v in row):
    cut=i+1;break
  assert cut>0
  img=img[cut:];dy=cut*scale
 assert len(img)>0 and all(len(row)==w for row in img)
 assert any(v!=bg for row in img for v in row)
 struct.pack_into('>H',r,0,cp)
 assert w*scale<256 and len(img)*scale<256
 r[2]=w*scale;r[3]=len(img)*scale
 bearing=struct.unpack_from('>h',r,10)[0]
 struct.pack_into('>h',r,10,bearing+dy*256)
 return r,img
def _synthesize_font_chunk(chunk,atlas,scale):
 assert struct.unpack_from('<I',chunk)[0]==0x30201
 q=chunk[8+512:]
 s,e,g=glyphs(q)
 specs=[cp for cp in map(ord,NEEDED) if cp not in g]
 for c in 'ÇçÖöÜü':assert ord(c) in g
 # Place glyphs strictly below the original occupied rows. Preserve atlas
 # dimensions, all original glyph records and all occupied pixels.
 ymax=max(math.ceil((struct.unpack_from('>H',v,6)[0]+v[3])/scale) for v in g.values())
 y=ymax+1;x=1
 new=dict(g);placements=[]
 for cp in specs:
  r,img=build_glyph(cp,g,atlas,scale)
  h,w=len(img),len(img[0])
  assert y+h<atlas.h and x+w<atlas.w
  for j,row in enumerate(img):
   for i,v in enumerate(row):
    # Existing glyphs are all in rows before this region; padding may
    # have non-background texels, not sampled by any original glyph.
    atlas.put(x+i,y+j,v)
  struct.pack_into('>2H',r,4,x*scale,y*scale);new[cp]=bytes(r)
  placements.append((cp,x,y,w,h));x+=w+2
 footer=struct.unpack_from('>I',q,48)[0]
 assert e<=footer<len(q) and footer+32<=len(q)
 delta=round_up(16*len(specs),128)
 # Grow the whole font chunk by a 128-byte aligned amount, preserving
 # relative layout of the opaque kerning/name/texture footer data.
 body=bytearray(q[:s]);struct.pack_into('>H',body,10,len(new))
 struct.pack_into('>I',body,24,e+16*len(specs))
 struct.pack_into('>I',body,48,footer+delta)
 body.extend(b''.join(new[k] for k in sorted(new)))
 body.extend(q[e:footer]);body.extend(bytes(delta-16*len(specs)));body.extend(q[footer:])
 assert len(body)==len(q)+delta
 out=chunk[:4]+struct.pack('<I',len(chunk)-8+delta)+chunk[8:8+512]+body
 assert len(out)==len(chunk)+delta
 _,_,check=glyphs(out[520:])
 assert all(check[k]==v for k,v in g.items())
 assert set(map(ord,'ÇçĞğİıÖöŞşÜü')).issubset(check)
 return out,placements
def patch_font_chunk(chunk,atlas,scale):
 from font_work import apply
 return apply(chunk,atlas,scale)

def patch_bundle(b,kind):
 if kind=='global':
  # Known TPK data region + offsets validated against resource metadata.
  specs=[(0xa9a00,0xaae78,0x4c500+0x11780,256,256,1,'menu'),
         (0xaae80,0xac2f8,0x4c500+0x1bb80,512,256,2,'fx'),
         (0xac300,0xad778,0x4c500+0x1780,512,256,1,'title')]
 elif kind=='boot':
  specs=[(0xa780,0xbd78,0x780+0x1a00,256,256,1,'body')]
 else:raise ValueError(kind)
 out=bytearray(b);chunks={};placements={}
 for start,end,tex,w,h,scale,name in specs:
  q=b[start:end];assert len(q)==struct.unpack_from('<I',q,4)[0]+8
  assert q[8:8+len('font_nfs_'+name)]==('font_nfs_'+name).encode()
  atlas=Atlas(b[tex:tex+w*h//2],w,h)
  result,pp=patch_font_chunk(q,atlas,scale)
  out[tex:tex+w*h//2]=atlas.b;chunks[name]=result;placements[name]=pp
 for start,end,tex,w,h,scale,name in reversed(specs):
  out[start:end]=chunks[name]
 return bytes(out),chunks,placements
