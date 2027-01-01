"""Fire Emblem Radiant Dawn native I4 font glyphs and byte encoding."""
import struct,collections
TR_MAP={'Ç':0xa7,'Ö':0xb6,'Ü':0xbc,'ç':0xc7,'ö':0xd6,'ü':0xdc,
        'Ğ':0x81ad,'İ':0x81ae,'Ş':0x81af,'ğ':0x81b1,'ı':0x81b2,'ş':0x81b3,
        'â':0xc2,'Â':0xa3,'î':0xce,'Î':0xae,'û':0xdb,'Û':0xbb,
        'à':0xc0,'á':0xc1,'ä':0xc4,'æ':0xc6,'è':0xc8,'é':0xc9,'ê':0xca,'ë':0xcb,
        'ì':0xcc,'í':0xcd,'ï':0xcf,'ñ':0xd1,'ò':0xd2,'ó':0xd3,'ô':0xd4,
        'ù':0xd9,'ú':0xda,'À':0xa1,'Á':0xa2,'Ä':0xa4,'È':0xa8,'É':0xa9,'Ê':0xaa,'Ë':0xab,
        'Ì':0xac,'Í':0xad,'Ï':0xaf,'Ñ':0xb1,'Ò':0xb2,'Ó':0xb3,'Ô':0xb4,'Ù':0xb9,'Ú':0xba}
NEW={'Ğ':('G','breve'),'İ':('I','dot'),'Ş':('S','cedilla'),'ğ':('g','breve'),'ı':('i','dotless'),'ş':('s','cedilla')}
def lz10(b):
 assert b[0]==0x10;n=int.from_bytes(b[1:4],'little');o=bytearray();i=4
 while len(o)<n:
  f=b[i];i+=1
  for k in range(8):
   if len(o)>=n:break
   if f&(0x80>>k):
    a,z=b[i:i+2];i+=2;ln=(a>>4)+3;off=((a&15)<<8|z)+1
    assert off<=len(o) and len(o)+ln<=n
    for j in range(ln):o.append(o[-off])
   else:o.append(b[i]);i+=1
 assert len(o)==n;return bytes(o)
def compress(raw):
 out=bytearray(b'\x10'+len(raw).to_bytes(3,'little'));p=0;dic=collections.defaultdict(collections.deque)
 def add(i):
  if i+2<len(raw):
   q=dic[raw[i:i+3]]
   while q and i-q[0]>4096:q.popleft()
   q.append(i)
 while p<len(raw):
  flag=0;at=len(out);out.append(0)
  for k in range(8):
   if p>=len(raw):break
   best=2;dist=0
   if p+2<len(raw):
    q=dic[raw[p:p+3]]
    while q and p-q[0]>4096:q.popleft()
    for j in list(q)[-32:][::-1]:
     lim=min(18,len(raw)-p);n=3
     while n<lim and raw[j+n]==raw[p+n]:n+=1
     if n>best:best=n;dist=p-j
     if n==lim:break
   n=best if dist and best>=3 else 1
   if n>1:
    flag|=0x80>>k;v=((n-3)<<12)|(dist-1);out+=struct.pack('>H',v)
   else:out.append(raw[p])
   for i in range(p,p+n):add(i)
   p+=n
  out[at]=flag
 out+=bytes(-len(out)%4);assert lz10(out)==raw
 return bytes(out)
def parse(raw):
 start=struct.unpack_from('>H',raw,34)[0];off=struct.unpack_from('>I',raw,36)[0]
 w,h=struct.unpack_from('>HH',raw,30);size,n=struct.unpack_from('>II',raw,20);total=struct.unpack_from('>I',raw,40)[0]
 assert start==48 and w%8==0 and h%8==0 and size==w*h//2 and total==n*size and len(raw)==off+total
 gs={};last=-1
 for i in range(start,off-15,16):
  g=struct.unpack_from('>4H2B3b3B',raw,i)
  if g[0]==0:assert raw[i:off]==bytes(off-i);break
  assert g[0]>last and g[1]<n and g[2]+g[4]<=w and g[3]+g[5]<=h;last=g[0];gs[g[0]]=g
 assert last==struct.unpack_from('>H',raw,4)[0]
 return off,w,h,size,n,gs
def crop(raw,g):
 off,w,h,size,n,_=parse_header(raw);code,page,x,y,gw,gh,*_=g;rows=[]
 for iy in range(y,y+gh):
  row=[]
  for ix in range(x,x+gw):
   at=off+page*size+((iy//8)*(w//8)+ix//8)*32+(iy%8)*4+(ix%8)//2;p=raw[at];row.append(p>>4 if ix%2==0 else p&15)
  rows.append(row)
 return rows
def parse_header(raw):
 return struct.unpack_from('>I',raw,36)[0],*struct.unpack_from('>HH',raw,30),*struct.unpack_from('>II',raw,20),None
def clean(a):
 ys=[i for i,r in enumerate(a) if any(r)]
 if not ys:return []
 xs=[i for r in a for i,x in enumerate(r) if x]
 return [r[min(xs):max(xs)+1] for r in a[min(ys):max(ys)+1]]
def stamp(mask,accent,top):
 w=len(mask[0]);aw=len(accent[0]);pad=max(0,(w-aw)//2);a=[[0]*w for _ in accent]
 for y,row in enumerate(accent):
  for x,v in enumerate(row[:w-pad]):a[y][pad+x]=v
 return a+[[0]*w]+mask if top else mask+a
def accent(h,w,kind):
 stroke=max(1,h//10)
 if kind=='breve':
  aw=min(w,max(3,h//3));ah=max(2,h//6);a=[[0]*aw for _ in range(ah)]
  for x in range(aw):
   y=round((ah-1)*(1-((2*x-(aw-1))/max(1,aw-1))**2));a[y][x]=15
   if stroke>1 and ah>3 and y>0:a[y-1][x]=12
  return a
 if kind=='dot':return [[15]*min(w,stroke+1) for _ in range(stroke+1)]
 aw=min(w,max(2,h//3));ah=max(3,h//5);a=[[0]*aw for _ in range(ah)]
 for y in range(ah):
  x=round((aw-1)*(1-abs(2*y/max(1,ah-1)-1)));a[y][x]=15
  if x and stroke>1:a[y][x-1]=12
 return a
def extend(raw,rel):
 from font_varliklari import records
 off,w,h,size,n,gs=parse(raw);original=dict(gs);page=bytearray(size);new={}
 spec=[(ord(ch),TR_MAP[ch],ord(base)) for ch,(base,kind) in NEW.items()]
 for g,a in records(raw,rel,(off,w,h,size,n),original,spec):
  code,gn,x,y,gw,gh,*metrics=g
  for yy in range(gh):
   for xx in range(gw):
    py=y+yy;px=x+xx;v=a[yy*gw+xx];at=((py//8)*(w//8)+px//8)*32+(py%8)*4+(px%8)//2
    if px%2:page[at]=(page[at]&0xf0)|v
    else:page[at]=(page[at]&0x0f)|(v<<4)
  new[code]=g
 gs.update(new);table=b''.join(struct.pack('>4H2B3b3B',*gs[c]) for c in sorted(gs));new_off=(48+len(table)+31)//32*32
 head=bytearray(raw[:48]);struct.pack_into('>H',head,4,max(gs));struct.pack_into('>I',head,24,n+1);struct.pack_into('>II',head,36,new_off,(n+1)*size)
 out=bytes(head)+table+bytes(new_off-48-len(table))+raw[off:]+page
 _,_,_,_,_,verify=parse(out);assert {k:v for k,v in verify.items() if k not in new}=={k:v for k,v in original.items() if k not in new}
 return out,new
def encode_text(t):
 d=bytearray()
 for c in t:
  if c in TR_MAP:d+=TR_MAP[c].to_bytes(1 if TR_MAP[c]<256 else 2,'big')
  elif ord(c)<128:d.append(ord(c))
  elif c in '’‘':d.append(39)
  elif c in '“”':d.append(34)
  elif c=='…':d+=b'...'
  elif c in '–—':d.append(45)
  elif c=='\xa0':d.append(32)
  elif c in '°©®':d.append(ord(c)) # explicit native symbols already present, only if source asks
  else:raise ValueError(f'unsupported character {c!r} in {t!r}')
 return bytes(d)

