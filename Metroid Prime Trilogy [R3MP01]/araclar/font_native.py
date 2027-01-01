"""Retro FONT/TXTR: add Turkish glyphs in a new aligned atlas strip.
Native packed C4 font planes, pre-existing pixel bytes and kerning are preserved.
"""
import struct,math,collections
from pak_codec import package,extract_member,paths,u
TARGET={'ğ':('g','breve'),'Ğ':('G','breve'),'ı':('i','dotless'),'İ':('I','dot'),'ş':('s','cedilla'),'Ş':('S','cedilla'),'ç':('c','cedilla'),'Ç':('C','cedilla'),'ö':('o','dia'),'Ö':('O','dia'),'ü':('u','dia'),'Ü':('U','dia'),'â':('a','circ'),'Â':('A','circ'),'î':('i','circ')}
def parse(f,t):
 assert f[:4]==b'FONT' and t[:4]==b'\0\0\0\4'
 v=u(f,4);end=f.index(0,34);w={4:4,5:8}[v];p=end+1+w+8
 aid=int.from_bytes(f[end+1:end+1+w],'big');fmt=u(f,p-8);n=u(f,p-4);assert fmt in (1,2,3,4)
 rows=[struct.unpack_from('>H4f9B',f,p+i*27) for i in range(n)];assert [x[0] for x in rows]==sorted(set(x[0] for x in rows))
 tail=f[p+27*n:];nk=u(tail,0);assert len(tail)>=4+8*nk and all(v==255 for v in tail[4+8*nk:])
 W,H=struct.unpack_from('>HH',t,4);assert W%8==H%8==0 and u(t,8)==1 and len(t)==52+W*H//2
 assert t[12:20]==bytes.fromhex('0000000200010010')
 return p,fmt,rows,tail[:4+8*nk],aid,W,H
def field(t,W,x,y):
 q=t[52+((y//8)*(W//8)+x//8)*32+(y%8)*4+x%8//2];return (q&15) if x%2 else q>>4
def bounds(row,W,H):
 x,y,X,Y=map(round,(row[1]*W,row[2]*H,row[3]*W,row[4]*H))
 assert 0<=x<X<=W and 0<=y<Y<=H,(row,W,H)
 return x,y,X,Y
def plane(t,W,H,fmt,row):
 x,y,X,Y=bounds(row,W,H);shift=row[5] if fmt==2 else row[5]*2
 mask=1 if fmt==2 else (15 if fmt==1 else 3)
 return [[(field(t,W,xx,yy)>>shift)&mask for xx in range(x,X)] for yy in range(y,Y)]
def has_real(t,W,H,fmt,row):
 b=plane(t,W,H,fmt,row);return len(b)>1 and len(b[0])>1 and any(map(any,b))
def ink(v,fmt):return (v&1)!=0 if fmt in (1,3) else v!=0
def rows_ink(b,fmt):return [any(ink(v,fmt) for v in r) for r in b]
def dotless(b,fmt):
 # Remove an isolated top dot; some all-caps fonts intentionally use dotless lowercase.
 a=rows_ink(b,fmt);start=next((i for i,x in enumerate(a) if x),len(a));e=start
 while e<len(a) and a[e]:e+=1
 q=e
 while q<len(a) and not a[q]:q+=1
 if q<len(a) and e-start<=max(6,len(a)//3) and q-e>=1 and start<len(a)//3:
  # also remove outline pixels immediately surrounding the dot, excluding stem
  k=max(0,q-1)
  return [[0]*len(b[0]) if i<k else list(r) for i,r in enumerate(b)]
 return [list(r) for r in b]
def stroke_width(b,fmt):
 widths=[]
 for r in b:
  q=0
  for v in r+[0]:
   if ink(v,fmt):q+=1
   elif q:widths.append(q);q=0
 return max(1,min(4,sorted(widths)[max(0,len(widths)//3)] if widths else 1))
def decorate_mask(mask,fmt):
 h,w=len(mask),len(mask[0]);out=[[0]*w for _ in range(h)]
 for y in range(h):
  for x in range(w):
   if mask[y][x]:out[y][x]=1 if fmt in (1,2,3) else 3
   elif fmt in (1,3) and any(mask[yy][xx] for yy in range(max(0,y-1),min(h,y+2)) for xx in range(max(0,x-1),min(w,x+2))):out[y][x]=2
 return out
def mark(width,base_h,stroke,kind,fmt):
 # Glyph accent designed on the native bitmap grid, not a substitute external font.
 h=max(3,min(7,round(base_h*.25)))+2;w=width;mask=[[False]*w for _ in range(h)]
 cx=(w-1)/2;radius=max(1,min((w-2)/2,base_h*.19));st=max(1,min(stroke,2))
 def dot(x,y):
  for yy in range(max(1,y),min(h-1,y+st)):
   for xx in range(max(0,x),min(w,x+st)):mask[yy][xx]=True
 if kind=='dot':dot(round(cx-(st-1)/2),1)
 elif kind=='dia':
  spread=max(1,min(round(w/4),max(1,(w-st)//2)))
  dot(round(cx-spread-(st-1)/2),1);dot(round(cx+spread-(st-1)/2),1)
 elif kind in ('breve','circ'):
  # stepped cap shaped to the font's native grid
  R=max(1,round(radius));depth=max(1,min(3,h-3))
  for x in range(max(0,round(cx-R)),min(w,round(cx+R)+1)):
   d=min(1,abs(x-cx)/R);y=1+round(depth*((1-d) if kind=='breve' else d))
   dot(x,y)
 elif kind=='cedilla':
  y=1
  for dx,dy in [(0,0),(0,1),(1,1),(1,2),(0,3),(-1,3)]:
   dot(round(cx)+dx,y+dy)
 else:raise ValueError(kind)
 assert any(map(any,mask))
 return decorate_mask(mask,fmt)
def combine(t,W,H,fmt,row,m,kind,base_char):
 b=plane(t,W,H,fmt,row)
 if kind=='dotless':return dotless(b,fmt),0
 if kind=='circ' and base_char=='i':b=dotless(b,fmt)
 w=len(b[0]);h=len(b);stroke=stroke_width(b,fmt);below=kind=='cedilla'
 a=None
 # Exact native cedilla tail when a real Ç/ç donor exists.
 if below:
  c='Ç' if base_char.isupper() else 'ç';don=m.get(ord(c));plain=m.get(ord('C' if c=='Ç' else 'c'))
  if don and plain and has_real(t,W,H,fmt,don):
   db=plane(t,W,H,fmt,don);pb=plane(t,W,H,fmt,plain);extra=len(db)-len(pb)
   if extra>0:
    tail=db[-extra:];a=[[0]*w for _ in tail];start=(w-len(tail[0]))//2
    for yy,rr in enumerate(tail):
     for xx,v in enumerate(rr):
      if 0<=xx+start<w:a[yy][xx+start]=v
    if not any(map(any,a)):a=None
 # Derive native dot/diaeresis from the real umlaut or i when dimensions allow.
 if a is None and kind in ('dot','dia'):
  c='Ö' if base_char.isupper() else 'ö';don=m.get(ord(c));plain=m.get(ord('O' if c=='Ö' else 'o'))
  if don and plain and has_real(t,W,H,fmt,don):
   db=plane(t,W,H,fmt,don);pb=plane(t,W,H,fmt,plain);extra=len(db)-len(pb)
   if extra>0 and kind=='dia':
    a=[[0]*w for _ in range(extra)];start=(w-len(db[0]))//2
    for yy,rr in enumerate(db[:extra]):
     for xx,v in enumerate(rr):
      if 0<=xx+start<w:a[yy][xx+start]=v
    if not any(map(any,a)):a=None
 if a is None:a=mark(w,h,stroke,kind,fmt)
 return (b+a,0) if below else (a+b,len(a))
def make(f,t):
 p,fmt,rows,tail,aid,W,H=parse(f,t);m={r[0]:r for r in rows}
 if len(rows)<20:return f,t,{}
 todo={ord(k):(base,kind) for k,(base,kind) in TARGET.items() if ord(k) not in m or not has_real(t,W,H,fmt,m[ord(k)])}
 if not todo:return f,t,{}
 entries=[];x=1;y=H+1;maxh=0
 for cp,(base,kind) in sorted(todo.items()):
  row=m[ord(base)];assert has_real(t,W,H,fmt,row)
  mat,above=combine(t,W,H,fmt,row,m,kind,base)
  h,w=len(mat),len(mat[0]);assert w+2<=W and h<=255
  if x+w+1>W:x=1;y+=maxh+2;maxh=0
  entries.append((cp,row,mat,above,x,y));x+=w+2;maxh=max(maxh,h)
 newH=(y+maxh+1+7)//8*8;assert newH<=1024
 newtex=bytearray(t)+bytes(W*(newH-H)//2);struct.pack_into('>H',newtex,6,newH)
 def putpx(x,y,v):
  k=52+((y//8)*(W//8)+x//8)*32+(y%8)*4+x%8//2
  if x%2:newtex[k]=(newtex[k]&240)|v
  else:newtex[k]=(newtex[k]&15)|(v<<4)
 nr={}
 for row in rows:
  if row[0] in todo:continue
  q=list(row);q[2]=row[2]*H/newH;q[4]=row[4]*H/newH;nr[row[0]]=q
 for cp,row,mat,above,x,y in entries:
  h,w=len(mat),len(mat[0])
  for j,rr in enumerate(mat):
   for i,v in enumerate(rr):putpx(x+i,y+j,v)
  # Layer 0 in the newly zero-initialized atlas; native width and advance preserved.
  q=list(row);q[:5]=[cp,x/W,y/newH,(x+w)/W,(y+h)/newH];q[5]=0;q[10]=h;q[11]=row[11]+above
  nk=u(tail,0);q[12]=nk>>8;q[13]=nk&255;nr[cp]=q
 out=bytearray(f[:p]);struct.pack_into('>I',out,p-4,len(nr));out+=b''.join(struct.pack('>H4f9B',*nr[k]) for k in sorted(nr));out+=tail
 from font_varliklari import apply
 F,T=apply(f,t,bytes(out),bytes(newtex),todo)
 return F,T,todo
def build_fonts(root,source):
 changes={};seen=0;glyphs=0
 for path in paths():
  b=(source/path).read_bytes();info=package(b);mods={}
  for i,r in enumerate(info[4]):
   if r[1]!=b'FONT':continue
   f=extract_member(b,info,i);t=extract_member(b,info,i-1)
   _,fmt,rows,tail,aid,W,H=parse(f,t);assert info[4][i-1][1:3]==(b'TXTR',aid)
   F,T,todo=make(f,t)
   if not todo:continue
   mods[i]=F;mods[i-1]=T;seen+=1;glyphs+=len(todo)
  if mods:changes[path]=mods
 print('native FONT',seen,'new/replaced Turkish glyphs',glyphs)
 return changes
def verify_fonts(root,source,outputs):
 total=count=0
 for path,mods in outputs.items():
  b=(source/path).read_bytes();info=package(b)
  fonts={i for i in mods if info[4][i][1]==b'FONT'};assert set(mods)==fonts|{i-1 for i in fonts}
  for i in fonts:
   old=extract_member(b,info,i);ot=extract_member(b,info,i-1);new=mods[i];nt=mods[i-1]
   p,fmt,rows,tail,aid,W,H=parse(old,ot);P,FMT,nrows,TAIL,AID,NW,NH=parse(new,nt[:52+W*struct.unpack_from('>H',nt,6)[0]//2])
   assert (p,fmt,tail,aid,W)==(P,FMT,TAIL,AID,NW) and NH>=H
   assert ot[:6]==nt[:6] and ot[8:]==nt[8:len(ot)]
   a={r[0]:r for r in rows};z={r[0]:r for r in nrows}
   assert a.keys()<=z.keys() and set(map(ord,TARGET))<=z.keys()
   # Every original real mapped glyph retains its native plane, rectangle dimensions and metrics.
   for cp,r in a.items():
    if cp in map(ord,TARGET) and not has_real(ot,W,H,fmt,r):continue
    rr=z[cp];assert r[5:]==rr[5:] and bounds(r,W,H)==bounds(rr,W,NH),(path,i,cp)
    assert plane(ot,W,H,fmt,r)==plane(nt,W,NH,fmt,rr),(path,i,cp)
   for ch in TARGET:
    cp=ord(ch);rr=z[cp];assert has_real(nt,W,NH,fmt,rr),(path,i,ch)
    if cp not in a or not has_real(ot,W,H,fmt,a[cp]):
     assert bounds(rr,W,NH)[1]>=H and rr[5]==0;total+=1
   from font_varliklari import verify as verify_assets
   assert verify_assets(old,ot,new,nt,required=True)>0
   count+=1
 print('FONT HATA 0:',count,'font pairs,',total,'native Turkish bitmap glyphs; original atlas bytes, all real glyph pixels and kerning preserved')
 return {'fonts':count,'glyphs':total}
