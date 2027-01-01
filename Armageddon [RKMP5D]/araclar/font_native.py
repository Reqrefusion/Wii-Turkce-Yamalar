"""Mortal Kombat Armageddon native 36-byte glyph metrics and GX CI8 atlases.
Turkish CP1254 positions replace unused Latin1 Icelandic glyphs in English
font bundle only. Preserve original indices/palette and all other glyphs.
"""
import struct,collections,math
from ssf_codec import entries,ROOT,S
FONT_IDS=(1,2,3,4,7,8,10,11,14,15)
CHARS="ĞİŞğışÇÖÜçöü"
BASE=dict(zip(CHARS,"GISgisCOUcou"))
def metric(m,c):
 q=0x34+(c-32)*36
 return struct.unpack_from('>9f',m,q)
def metricbox(m,c,w,h):
 r=metric(m,c);x,X,y,Y=round(r[4]*w),round(r[5]*w),round(r[6]*h),round(r[7]*h)
 return (x,y,X,Y) if X>x and Y>y else None
def dimensions(t):
 # GX texture descriptor repeats the 256-wide atlas dimensions at 0x80/0x82.
 w,h=struct.unpack_from('>HH',t,0x80)
 assert w==256 and h in (64,128,256) and len(t)==w*h+0x300
 return w,h
def address(w,x,y):return 0xa0+((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8
def pal(t,w,h):
 return struct.unpack_from('>256H',t,0xa0+w*h)
def rgba(v):
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def glyph(t,w,box):
 x,y,X,Y=box
 return [[t[address(w,a,b)] for a in range(x,X)] for b in range(y,Y)]
def merge(g,x,y,p,rgba_values):
 if 0<=y<len(g) and 0<=x<len(g[0]) and rgba_values[p][3]>rgba_values[g[y][x]][3]:
  g[y][x]=p
def bbox(g,P):
 pts=[(x,y) for y,row in enumerate(g) for x,p in enumerate(row) if P[p][3]>0]
 if not pts:return None
 return min(x for x,y in pts),min(y for x,y in pts),max(x for x,y in pts)+1,max(y for x,y in pts)+1
def make(c,m,t,w,h,P,source):
 B=metricbox(m,ord(source),w,h);g=glyph(t,w,B);W,H=len(g[0]),len(g)
 blank=min(range(256),key=lambda p:P[p][3])
 assert P[blank][3]==0
 chosen=collections.Counter(p for row in g for p in row if P[p][3]>=200).most_common(20)
 ink=max((p for p,n in chosen),key=lambda i:sum(P[i][:3])) if chosen else max(range(256),key=lambda i:P[i][3]*sum(P[i][:3]))
 add_top=0
 if c in 'Ğğ':
  n=max(3,round(H*.21));g=[[blank]*W for _ in range(n+1)]+g;add_top=n+1
  bw=max(4,round(W*.6));x0=(W-bw)//2
  for y in range(n):
   for x in range(bw):
    u=2*(x+.5)/bw-1;curve=.4+(n-.7)*(1-u*u)
    if abs(y+.5-curve)<.8:merge(g,x0+x,y,ink,P)
 elif c in 'İ':
  n=max(2,round(H*.18));g=[[blank]*W for _ in range(n+1)]+g;add_top=n+1
  dw=max(2,min(W-1,round(W*.45)))
  for y in range(n):
   for x in range((W-dw)//2,(W-dw)//2+dw):merge(g,x,y,ink,P)
 elif c in 'ı':
  # Trim the dot above the stem on lowercase fonts; uppercase-only faces
  # use the native I shape as the stylistic dotless form.
  if source=='i':
   active=[sum(P[p][3] for p in row) for row in g]
   cut=min(range(max(1,H//5),max(2,H//2)),key=lambda y:active[y])
   for y in range(cut):g[y]=[blank]*W
 elif c in 'ŞşÇç':
  ced='Ç' if source.isupper() else 'ç'
  donor=metricbox(m,ord(ced),w,h)
  plain=metricbox(m,ord('C' if source.isupper() else 'c'),w,h)
  n=max(3,round(H*.22))
  if donor and plain:
   D=glyph(t,w,donor);noneh=plain[3]-plain[1]
   cut=max(0,min(len(D)-1,noneh-1))
   D=D[cut:];bb=bbox(D,P)
   if bb:
    x,y,X,Y=bb;D=[row[x:X] for row in D[y:Y]]
    n=len(D);g.extend([[blank]*W for _ in range(n)])
    dx=(W-len(D[0]))//2
    for yy,row in enumerate(D):
     for xx,p in enumerate(row):merge(g,dx+xx,H+yy,p,P)
   else:donor=None
  if not donor:
   g.extend([[blank]*W for _ in range(n)])
   x=W//2
   for y in range(n):
    xx=x+(1 if y==1 else 0)
    merge(g,xx,H+y,ink,P)
    if y==n-1:merge(g,xx-1,H+y,ink,P)
 elif c in 'ÖöÜü':
  n=max(2,round(H*.16));g=[[blank]*W for _ in range(n+1)]+g;add_top=n+1
  for xx in (W//3,2*W//3):
   for y in range(n):
    merge(g,xx,y,ink,P);merge(g,xx-1,y,ink,P)
 return g,add_top

def apply_face(m,t):
 from native_assets import face_apply
 return face_apply(m,t)

def apply_face_procedural(m,t):
 w,h=dimensions(t);P=list(map(rgba,pal(t,w,h)))
 existing={c:metricbox(m,c,w,h) for c in range(32,256) if metricbox(m,c,w,h)}
 targets={c:c.encode('cp1254')[0] for c in CHARS}
 upper_only=ord('g') not in existing
 need=[c for c in CHARS if c in 'ĞİŞğış' or targets[c] not in existing]
 real=[c for c in need if not upper_only or c.isupper()]
 aliases=[c for c in need if c not in real]
 # donor slots (Icelandic letters) are explicitly reserved for the CP1254 patch.
 donor_codes={targets[c] for c in 'ĞİŞğış'}
 mask=[[0]*w for _ in range(h)]
 for c,(x,y,X,Y) in existing.items():
  if c not in donor_codes:
   for yy in range(y,Y):mask[yy][x:X]=[1]*(X-x)
 # non-glyph stray pixels are protected; donor rectangles may be reused.
 donor_boxes=[v for c,v in existing.items() if c in donor_codes]
 def donor(x,y):return any(a<=x<A and b<=y<B for a,b,A,B in donor_boxes)
 for y in range(h):
  for x in range(w):
   if not mask[y][x] and P[t[address(w,x,y)]][3] and not donor(x,y):mask[y][x]=1
 def allocate(W,H):
  S=[[0]*(w+1) for _ in range(h+1)]
  for y,row in enumerate(mask):
   run=0
   for x,v in enumerate(row):
    run+=v;S[y+1][x+1]=S[y][x+1]+run
  for y in range(h-H+1):
   for x in range(w-W+1):
    X=x+W;Y=y+H
    if S[Y][X]-S[y][X]-S[Y][x]+S[y][x]==0:
     for yy in range(y,Y):mask[yy][x:X]=[1]*W
     return x,y,X,Y
  return None
 outm=bytearray(m);outt=bytearray(t);changes={}
 work=[]
 for c in real:
  source=BASE[c.upper()] if upper_only else BASE[c]
  g,top=make(c,m,t,w,h,P,source)
  work.append((c,source,g,top))
 for c,source,g,top in sorted(work,key=lambda x:len(x[2])*len(x[2][0]),reverse=True):
  W,H=len(g[0]),len(g);box=allocate(W,H)
  if box is None:
   # tightly packed face: fit the new glyph in a reserved donor rectangle
   # or an empty region without changing atlas dimensions or other glyphs.
   for dh in range(H-1,max(5,H//2)-1,-1):
    dw=max(2,round(W*dh/H))
    box=allocate(dw,dh)
    if box:
     g=[[g[min(H-1,int(y*H/dh))][min(W-1,int(x*W/dw))] for x in range(dw)] for y in range(dh)]
     top=round(top*dh/H);W,H=dw,dh;break
  assert box is not None,('font atlas full',m[:32],c)
  x,y,X,Y=box
  for yy,row in enumerate(g):
   for xx,v in enumerate(row):outt[address(w,x+xx,y+yy)]=v
  r=list(metric(m,ord(source)));r[0]=float(W);r[1]=float(H);r[3]+=top;r[4:8]=[x/w,X/w,y/h,Y/h]
  cp=targets[c];struct.pack_into('>9f',outm,0x34+(cp-32)*36,*r)
  changes[cp]=box
 for c in aliases:
  src=ord('I') if c=='ı' else targets[c.upper()];assert metricbox(outm,src,w,h)
  q0=0x34+(src-32)*36;q=0x34+(targets[c]-32)*36
  outm[q:q+36]=outm[q0:q0+36]
  changes[targets[c]]=metricbox(outm,targets[c],w,h)
 return bytes(outm),bytes(outt),changes

def patch_fonts(d):
 outer=entries(d);_,o,l,_=outer[0];b=d[o:o+l];inner=entries(b)
 out=bytearray(d);count=0
 for j in FONT_IDS:
  _,a,n,_=inner[j];_,x,k,_=inner[j+20]
  m,t,ch=apply_face(b[a:a+n],b[x:x+k])
  out[o+a:o+a+n]=m;out[o+x:o+x+k]=t;count+=len(ch)
 return bytes(out),count
def verify_fonts(old,new):
 outer=entries(old);assert entries(new)==outer
 _,o,l,_=outer[0];b=old[o:o+l];n=new[o:o+l]
 inner=entries(b);assert entries(n)==inner
 allowed=set();total=0
 for j in FONT_IDS:
  _,a,k,_=inner[j];_,x,q,_=inner[j+20]
  m,t,nm,nt=b[a:a+k],b[x:x+q],n[a:a+k],n[x:x+q]
  w,h=dimensions(t);assert dimensions(nt)==(w,h)
  P=list(map(rgba,pal(t,w,h)));assert pal(nt,w,h)==pal(t,w,h)
  donor={c.encode('cp1254')[0] for c in 'ĞİŞğış'}
  changed=set(c for c in range(32,256) if metric(m,c)!=metric(nm,c))
  assert changed<=set(c.encode('cp1254')[0] for c in CHARS)
  for c in CHARS:
   cp=c.encode('cp1254')[0];box=metricbox(nm,cp,w,h);assert box is not None,(j,c)
   assert bbox(glyph(nt,w,box),P),(j,c)
   total+=1
  for cp in changed:
   q0=0x34+(cp-32)*36
   allowed.update(range(o+a+q0,o+a+q0+36))
   box=metricbox(nm,cp,w,h);xx,yy,X,Y=box
   for y in range(yy,Y):
    for x0 in range(xx,X):allowed.add(o+x+address(w,x0,y))
  for cp in range(32,256):
   r=metricbox(m,cp,w,h)
   if r and cp not in donor and cp not in changed:assert glyph(t,w,r)==glyph(nt,w,r)
 assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(old,new)))
 return total
if __name__=='__main__':
 d=(S/'gameart.ssf').read_bytes();p,n=patch_fonts(d);print('HATA0',verify_fonts(d,p), 'glyphs,',n,'new/rebound metrics')

