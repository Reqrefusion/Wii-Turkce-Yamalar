import struct,collections,functools
def blocks(b):
 n,l=struct.unpack_from('>II',b);p=8;end=p+l;total=0
 while p<end:
  a=p;L=list(range(256));R=[0]*256;i=0
  while i<256:
   c=b[p];p+=1
   if c>127:i+=c-127;c=0
   if i==256:break
   for _ in range(c+1):
    L[i]=b[p];p+=1
    if L[i]!=i:R[i]=b[p];p+=1
    i+=1
  tbl=b[a:p];k=int.from_bytes(b[p:p+2],'big');p+=2
  @functools.lru_cache(None)
  def exp(c):return bytes([c]) if L[c]==c else exp(L[c])+exp(R[c])
  V=[exp(i) for i in range(256)];raw=b''.join(V[i] for i in b[p:p+k]);p+=k;total+=len(raw)
  yield b[a:p],raw,tbl,V
 assert p==end and total==n
def table(L,R):
 # Dynamic programming shortest admissible encoding (literal entries or identity skip followed by entry).
 dp=[None]*257;dp[256]=b''
 for i in range(255,-1,-1):
  best=None;v=bytearray()
  for k in range(1,min(128,256-i)+1):
   j=i+k-1;v.append(L[j])
   if L[j]!=j:v.append(R[j])
   q=bytes([k-1])+v+dp[i+k]
   if best is None or len(q)<len(best):best=q
  for k in range(1,min(128,256-i)+1):
   if L[i+k-1]!=i+k-1:break
   j=i+k
   q=bytes([127+k])+(b'' if j==256 else bytes([L[j]])+(bytes([R[j]]) if L[j]!=j else b'')+dp[j+1])
   if len(q)<len(best):best=q
  dp[i]=best
 return dp[0]
def fresh(raw):
 L=list(range(256));R=[0]*256;unused=[i for i in range(255,-1,-1) if i not in set(raw)];s=raw
 for c in unused:
  ct=collections.Counter(zip(s,s[1:]));(a,b),k=ct.most_common(1)[0] if ct else ((0,0),0)
  if k<4:break
  new=s.replace(bytes([a,b]),bytes([c]))
  if len(s)-len(new)<3:break
  s=new;L[c]=a;R[c]=b
 return table(L,R)+len(s).to_bytes(2,'big')+s
def old_dict(raw,tbl,V):
 lookup={}
 for i,v in enumerate(V):lookup.setdefault(v[0],[]).append((v,i))
 for v in lookup.values():v.sort(key=lambda z:-len(z[0]))
 out=bytearray();i=0
 while i<len(raw):
  for v,j in lookup.get(raw[i],[]):
   if raw.startswith(v,i):out.append(j);i+=len(v);break
  else:return None
 return tbl+len(out).to_bytes(2,'big')+out
def compress(old,new):
 out=bytearray();at=0;changed=0
 for enc,raw,tbl,V in blocks(old):
  cur=new[at:at+len(raw)];at+=len(raw)
  if cur==raw:out.extend(enc);continue
  changed+=1;x=old_dict(cur,tbl,V);y=fresh(cur);out.extend(min([v for v in (x,y) if v is not None],key=len))
 assert at==len(new)
 result=struct.pack('>II',len(new),len(out))+out
 assert b''.join(r for _,r,_,_ in blocks(result))==new
 print('BPE blocks changed',changed,'compressed',len(result),'old',len(old))
 return result
