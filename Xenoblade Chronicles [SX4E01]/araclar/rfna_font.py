"""Native RFNA archives, compressed Nintendo Huffman sheets and existing blank glyph cells."""
import struct,re,math,collections
from PIL import Image,ImageDraw
from bdat_codec import SOURCE,ROOT,u16,u32,align,u8,FILES
TR='\u011e\u011f\u0130\u0131\u015e\u015f\u00c7\u00e7\u00d6\u00f6\u00dc\u00fc'
def huff_tree(b):
 assert b[0]==0x28
 n=int.from_bytes(b[1:4],'little');length=(b[4]+1)*2
 t=b[4:4+length];codes={}
 def walk(node,code,bits):
  v=t[node]
  for side in (0,1):
   k=(node&~1)+2*((v&63)+1)+side;c=(code<<1)|side
   if v&(0x80>>side):codes[t[k]]=(c,bits+1)
   else:walk(k,c,bits+1)
 walk(1,0,0)
 return n,t,codes
def huff_decode(b):
 n,t,codes=huff_tree(b);out=bytearray();node=1
 for pos in range(4+len(t),len(b)-3,4):
  word=int.from_bytes(b[pos:pos+4],'little')
  for i in range(31,-1,-1):
   side=(word>>i)&1;v=t[node];node=(node&~1)+2*((v&63)+1)+side
   if v&(0x80>>side):
    out.append(t[node]);node=1
    if len(out)==n:return bytes(out)
 raise ValueError('Truncated Huffman sheet')
def huff_encode(raw,orig):
 n,t,codes=huff_tree(orig);assert n==len(raw)
 out=bytearray(orig[:4]+t);v=nb=0
 for c in raw:
  code,bits=codes[c];v=(v<<bits)|code;nb+=bits
  while nb>=32:
   nb-=32;out+=((v>>nb)&0xffffffff).to_bytes(4,'little');v&=(1<<nb)-1
 if nb:out+=(v<<(32-nb)).to_bytes(4,'little')
 assert huff_decode(out)==raw
 return bytes(out)
def px_off(x,y,w,fmt):
 if fmt==2:return ((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8
 assert fmt==0;return ((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
class Font:
 def __init__(self,b):
  self.raw=bytes(b);assert b[:4]==b'RFNA' and u32(b,8)==len(b)
  self.blocks=[];p=16
  while p<len(b):
   size=u32(b,p+4);assert size>=8 and p+size<=len(b)
   self.blocks.append((b[p:p+4],p,bytes(b[p:p+size])));p+=size
  assert p==len(b)
  self.gpos,self.glgr=next((p,q) for t,p,q in self.blocks if t==b'GLGR')
  self.fpos,self.finf=next((p,q) for t,p,q in self.blocks if t==b'FINF')
  self.tpos,self.tglp=next((p,q) for t,p,q in self.blocks if t==b'TGLP')
  self.cpos,self.cwdh=next((p,q) for t,p,q in self.blocks if t==b'CWDH')
  self.cmaps=[(p,q) for t,p,q in self.blocks if t==b'CMAP']
  self.cw,self.ch,self.baseline,self.maxcw,self.ss,self.sh,fmt,self.rows,self.cols,self.w,self.h,self.ptr=struct.unpack_from('>BBBBIHHHHHHI',self.tglp,8)
  assert fmt&0x8000;self.fmt=fmt&0x7fff
  self.metrics=[struct.unpack_from('>bBB',self.cwdh,16+3*j) for j in range(u16(self.cwdh,10)+1)]
  assert u16(self.cwdh,8)==0
  self.m={}
  for _,q in self.cmaps:
   lo,hi,kind=struct.unpack_from('>HHH',q,8)
   if kind==0:self.m.update({c:u16(q,20)+c-lo for c in range(lo,hi+1)})
   elif kind==1:self.m.update({c:u16(q,20+2*(c-lo)) for c in range(lo,hi+1) if u16(q,20+2*(c-lo))!=65535})
   elif kind==2:self.m.update({u16(q,22+4*j):u16(q,24+4*j) for j in range(u16(q,20))})
   else:raise ValueError(kind)
  self.sheets=[];self.origcomp=[];pos=self.ptr
  for j in range(self.sh):
   n=u32(b,pos);q=b[pos+4:pos+4+n];self.origcomp.append(q);self.sheets.append(bytearray(huff_decode(q)));pos+=4+n
  assert pos==self.cpos and all(len(q)==self.ss for q in self.sheets)
  self.free=[g for g in range(len(self.metrics)) if g not in self.m.values() and self.metrics[g]==(0,0,0) and not any(self.glyph(g))]
  self.groupn=u16(self.glgr,14);assert u16(self.glgr,12)==self.rows*self.cols and u16(self.glgr,16)==self.sh and u16(self.glgr,18)==1 and u16(self.glgr,20)==len(self.cmaps)
  self.lenpos=align(22+2*self.groupn,4);assert [u32(self.glgr,self.lenpos+4*i) for i in range(self.sh)]==list(map(len,self.origcomp))
  self.blocklenpos=self.lenpos+4*self.sh
  assert [u32(self.glgr,self.blocklenpos+4*i) for i in range(1+len(self.cmaps))]==[len(self.cwdh),*(len(q) for _,q in self.cmaps)]
  self.maskpos=self.blocklenpos+4*(1+len(self.cmaps))
  self.groupnames=[b[u16(self.glgr,22+2*j):].split(b'\0')[0].decode('ascii') for j in range(self.groupn)]
 def loc(self,g):
  sh,j=divmod(g,self.rows*self.cols)
  return sh,1+(j%self.rows)*(self.cw+1),1+(j//self.rows)*(self.ch+1)
 def glyph(self,g):
  sh,ox,oy=self.loc(g);q=self.sheets[sh];out=[]
  for y in range(oy,oy+self.ch):
   for x in range(ox,ox+self.cw):
    v=q[px_off(x,y,self.w,self.fmt)]
    out.append((v&15) if self.fmt==2 or x%2 else v>>4)
  return bytes(out)
 def draw(self,ch):
  base={'\u011e':'G','\u011f':'g','\u0130':'I','\u0131':'i','\u015e':'S','\u015f':'s','\u00c7':'C','\u00e7':'c','\u00d6':'O','\u00f6':'o','\u00dc':'U','\u00fc':'u'}[ch]
  gid=self.m[ord(base)];metric=self.metrics[gid];im=Image.frombytes('L',(self.cw,self.ch),bytes(x*17 for x in self.glyph(gid)))
  bb=im.getbbox();assert bb
  x,y,X,Y=bb
  if ch in '\u011e\u011f\u0130\u00d6\u00f6\u00dc\u00fc' and y<3:
   # Reserve accent space in the small Japanese font by compressing the new
   # glyph outline vertically, never changing the original mapped glyph.
   occupied=im.crop((x,y,X,Y));height=min(occupied.height,self.ch-3)
   im=Image.new('L',(self.cw,self.ch));im.paste(occupied.resize((occupied.width,height),Image.Resampling.LANCZOS),(x,3))
   x,y,X,Y=im.getbbox()
  cx=(x+X)//2
  if ch=='\u0131':
   rows=[j for j in range(self.ch) if max(im.crop((0,j,self.cw,j+1)).tobytes())>51]
   gap=next((a+1 for a,b in zip(rows,rows[1:]) if b-a>1),None);gap=gap or rows[0]+3
   draw=ImageDraw.Draw(im);draw.rectangle((0,0,self.cw-1,gap),fill=0)
  else:
   draw=ImageDraw.Draw(im)
   if ch in '\u011e\u011f':
    # Draw a small curved breve in existing top margin. Do not cover original stem.
    mh=min(3,y);assert mh>=1;mw=min(7,X-x)
    if mh>=2:draw.arc((max(0,cx-mw//2),y-mh-1,min(self.cw-1,cx+mw//2),y-1),0,180,fill=255,width=1)
    else:draw.line((cx-1,y-1,cx+1,y-1),fill=255)
   elif ch=='\u0130':
    # Match lowercase i dot; copy to capital dot above baseline.
    iq=Image.frombytes('L',(self.cw,self.ch),bytes(x*17 for x in self.glyph(self.m[ord('i')])))
    rr=[j for j in range(self.ch) if max(iq.crop((0,j,self.cw,j+1)).tobytes())>51]
    first=next((a+1 for a,b in zip(rr,rr[1:]) if b-a>1),None);first=first or rr[0]+3
    dot=iq.crop((0,0,self.cw,first));dot=dot.crop(dot.getbbox())
    if dot.height>=y:dot=dot.resize((dot.width,max(1,y-1)))
    im.paste(dot,(max(0,cx-dot.width//2),max(0,y-dot.height-1)))
   elif ch in '\u015e\u015f\u00c7\u00e7':
    if ord('Ç' if ch.isupper() else 'ç') in self.m:
     donor=Image.frombytes('L',(self.cw,self.ch),bytes(x*17 for x in self.glyph(self.m[ord('Ç' if ch.isupper() else 'ç')])))
     mark=donor.crop((0,Y,self.cw,self.ch));box=mark.getbbox()
     if box:
      mark=mark.crop(box);im.paste(mark,(max(0,cx-mark.width//2),Y+box[1]))
     else:draw.line((cx,Y,cx-1,min(Y+1,self.ch-1),cx+1,min(Y+2,self.ch-1)),fill=255,width=1)
    else:draw.line((cx,Y,cx-1,min(Y+1,self.ch-1),cx+1,min(Y+2,self.ch-1)),fill=255,width=1)
   else:
    # Umlaut, preserve the native Latin outline.
    yy=max(0,y-2);draw.point((max(0,cx-2),yy),fill=255);draw.point((min(self.cw-1,cx+2),yy),fill=255)
  raw=bytes(round(v/17) for v in im.tobytes());assert any(raw) and raw!=self.glyph(gid)
  return raw,metric
 def put(self,g,pixels):
  sh,ox,oy=self.loc(g);q=self.sheets[sh];old=bytes(q);touched={}
  for y in range(self.ch):
   for x in range(self.cw):
    xx,yy=ox+x,oy+y;k=px_off(xx,yy,self.w,self.fmt);v=pixels[y*self.cw+x]
    if self.fmt==2:q[k]=v*17;touched[k]=255
    elif xx%2:q[k]=(q[k]&240)|v;touched[k]=touched.get(k,0)|15
    else:q[k]=(q[k]&15)|(v<<4);touched[k]=touched.get(k,0)|240
  _,_,code=huff_tree(self.origcomp[sh])
  # Reuse original Huffman codebook exactly. New bytes absent from the original tree
  # are quantized to the closest available intensity pair while preserving adjacent pixels.
  for k,mask in touched.items():
   if q[k] not in code:
    target=q[k];available=[c for c in code if (c&~mask)==(old[k]&~mask)]
    assert available
    q[k]=min(available,key=lambda c:((c>>4)-(target>>4))**2+((c&15)-(target&15))**2)
  assert any(self.glyph(g))
  return sh
 def patch(self,generated=False):
  missing=[c for c in TR if ord(c) not in self.m];assert len(self.free)>=len(missing)
  # Prefer free cells from the same sheet or nearest to existing Latin glyphs.
  targets=sorted(self.free,key=lambda g:(min(abs(g//(self.rows*self.cols)-self.m[ord(c)]//(self.rows*self.cols)) for c in 'GISgis'),g))
  newmap={};sheetset=set()
  for c,g in zip(missing,targets):
   if generated:pixels,metric=self.draw(c)
   else:
    from font_varliklari import rfna
    pixels,metric=rfna(self,g,c)
   sheetset.add(self.put(g,pixels));newmap[ord(c)]=g;self.metrics[g]=metric
  cwdh=bytearray(self.cwdh)
  for g,m in enumerate(self.metrics):struct.pack_into('>bBB',cwdh,16+3*g,*m)
  maps=[bytearray(q) for _,q in self.cmaps]
  left=dict(newmap)
  for q in maps:
   lo,hi,kind=struct.unpack_from('>HHH',q,8)
   if kind==1:
    for c,g in list(left.items()):
     if lo<=c<=hi:
      assert u16(q,20+2*(c-lo))==65535;struct.pack_into('>H',q,20+2*(c-lo),g);del left[c]
  q=maps[-1];assert u16(q,12)==2
  if left:
   scan={u16(q,22+4*j):u16(q,24+4*j) for j in range(u16(q,20))};scan.update(left)
   q=q[:20]+struct.pack('>H',len(scan))+b''.join(struct.pack('>HH',c,g) for c,g in sorted(scan.items()))
   q+=bytes(align(len(q),4)-len(q));q=bytearray(q);struct.pack_into('>I',q,4,len(q));maps[-1]=q
  comp=[huff_encode(bytes(raw),orig) if j in sheetset else orig for j,(raw,orig) in enumerate(zip(self.sheets,self.origcomp))]
  tglp=bytearray(self.raw[self.tpos:self.ptr]);tglp+=b''.join(struct.pack('>I',len(q))+q for q in comp);struct.pack_into('>I',tglp,4,len(tglp))
  newc=self.tpos+len(tglp);newmaps=newc+len(cwdh);pos=newmaps
  for j,q in enumerate(maps):
   struct.pack_into('>I',q,16,pos+len(q)+8 if j+1<len(maps) else 0);pos+=len(q)
  prefix=bytearray(self.raw[:self.tpos]);struct.pack_into('>III',prefix,self.fpos+16,self.tpos+8,newc+8,newmaps+8)
  for j,c in enumerate(comp):struct.pack_into('>I',prefix,self.gpos+self.lenpos+4*j,len(c))
  for j,q in enumerate([cwdh]+maps):struct.pack_into('>I',prefix,self.gpos+self.blocklenpos+4*j,len(q))
  # All existing group bits are retained; every group may address the new glyph sheets.
  words=(self.sh+31)//32
  for j in range(self.groupn):
   for k in sheetset:
    at=self.gpos+self.maskpos+4*(j*words+k//32)
    struct.pack_into('>I',prefix,at,u32(prefix,at)|(0x80000000>>(k%32)))
  out=prefix+tglp+cwdh+b''.join(maps);struct.pack_into('>I',out,8,len(out))
  z=Font(out);assert all(z.m[c]==g for c,g in {**self.m,**newmap}.items())
  return bytes(out),newmap

def font_entries(source):
 d=(source/'font.pkb').read_bytes();arc=(source/FILES[0]).read_bytes();i,o,l=u8(arc)['/font.pkh'];pkh=arc[o:o+l]
 assert len(pkh)==190 and u32(pkh,16)==5
 n=5;sizepos=len(pkh)-6*n;offsetpos=len(pkh)-4*n
 sizes=[u16(pkh,sizepos+2*j) for j in range(n)]
 offs=[u32(pkh,offsetpos+4*j) for j in range(n)]
 assert offs[0]==0 and sum(sizes)*2048==len(d)
 entries=[]
 for j,(sz,o) in enumerate(zip(sizes,offs)):
  assert o==sum(sizes[:j])
  a=o*2048;n=u32(d,a+8);assert d[a+n:a+sz*2048]==bytes(sz*2048-n)
  entries.append(Font(d[a:a+n]))
 return pkh,entries
def build_fonts(source=SOURCE):
 pkh,entries=font_entries(source);out=bytearray();newpkh=bytearray(pkh);sizepos=len(pkh)-30;offsetpos=len(pkh)-20
 for j,f in enumerate(entries):
  p,m=f.patch();print('RFNA',j,'new glyphs',len(m),'bytes',len(f.raw),'->',len(p),'groups',f.groupnames)
  size=align(len(p),2048)//2048
  struct.pack_into('>H',newpkh,sizepos+2*j,size);struct.pack_into('>I',newpkh,offsetpos+4*j,len(out)//2048)
  out+=p+bytes(size*2048-len(p))
 return bytes(out),bytes(newpkh)
