"""Independent byte/outline verifier for RES/CFX. No producer import."""
import struct,zlib
import numpy as np
TR='ÇĞİÖŞÜçğıöşüâîÂ';BASE='CGIOSUcgiosuaiA'
def u(b,p,n=4):return int.from_bytes(b[p:p+n],'big')
def le(b,p,n=4):return int.from_bytes(b[p:p+n],'little')
def i32(b,p):return int.from_bytes(b[p:p+4],'big',signed=True)
def res(b):
 base,stop,dr=(u(b,i) for i in (12,16,20));n=u(b,dr);assert n==6 and u(b,44)==dr and dr%32==0
 r=[];idx=[]
 for i in range(n):
  p=dr+8+24*i;tag=b[p:p+4];off,l,a,rel,c=(u(b,p+j) for j in (4,8,12,16,20));r.append(b[base+off:base+off+l]);idx.append((tag,off,l,a,rel,c))
 assert stop==idx[-1][1]+idx[-1][2]
 return base,dr,idx,r
def gmap(b):
 n=u(b,24);out={};p=32+12*n
 for i in range(n):
  j=32+i*12;c=u(b,j,2);n=u(b,j+4);pos=j+8+u(b,j+8);assert pos==p
  for k in range(n):out[c+k]=b[pos+32*k:pos+32*(k+1)]
  p=pos+32*n
 assert p==len(b)
 return out
def bbox(g):
 a,b,c,d=struct.unpack_from('>ffff',g);return round(a*256),round((1-d)*256),round(c*256),round((1-b)*256)
def pix(q,x,y):
 y=255-y;v=q[96+((y//8)*32+x//8)*32+(y%8)*4+x%8//2];return (v&15) if x%2 else (v>>4)
def check_res(old,new):
 B,D,I,R=res(old);b,d,i,r=res(new);assert B==b;assert old[D+8+24*6:]==new[d+8+24*6:]
 h=bytearray(old[:B]);H=new[:b]
 for p in (16,20,44):h[p:p+4]=H[p:p+4]
 assert h==H
 for a,c in zip(I,i):assert a[0]==c[0] and a[3:]==c[3:]
 assert R[0]==r[0]
 idx=bytearray(R[1]);idx[16:20]=r[1][16:20];idx[28:32]=r[1][28:32];assert idx==r[1]
 added=0
 for k in range(2):
  si=2+2*k;fi=si+1;assert b+i[1][1]+16+12*k+i32(r[1],16+12*k)==b+i[fi][1]
  assert b+i[fi][1]+i32(r[fi],0)==b+i[si][1]
  assert b+i[si][1]+4+i32(r[si],4)==B+I[si][1]+4+i32(R[si],4)
  assert R[fi][4:24]==r[fi][4:24] and R[fi][28:32]==r[fi][28:32]
  g,G=gmap(R[fi]),gmap(r[fi]);assert all(G[c]==v for c,v in g.items());assert set(G)-set(g)==set(ord(c) for c in 'ĞİŞğış')
  s,S=R[si],r[si];assert s[:4]==S[:4] and s[8:96]==S[8:96]
  allow=set()
  for c,base in zip('ĞİŞğış','GISgis'):
   orig=g[ord(base)];newg=G[ord(c)];assert orig[16:]==newg[16:]
   x,y,X,Y=bbox(newg);ox,oy,OX,OY=bbox(orig);assert (X-x,Y-y)==(OX-ox,OY-oy) and y>=229
   before=[];after=[]
   for yy in range(y,Y):
    for xx in range(x,X):
     assert pix(s,xx,yy)==0 and (xx,yy) not in allow;allow.add((xx,yy));after.append(pix(S,xx,yy));before.append(pix(s,xx-x+ox,yy-y+oy))
   assert any(after) and before!=after and max(after)<=5
   added+=1
  for y in range(256):
   for x in range(256):
    if (x,y) not in allow:assert pix(s,x,y)==pix(S,x,y)
  for c in TR:
   x,y,X,Y=bbox(G[ord(c)]);assert any(pix(S,xx,yy) for yy in range(y,Y) for xx in range(x,X))
 assert added==12
 print('RES FONT HATA 0: 12 genuine palette glyphs, all source glyphs/metrics/non-target pixels unchanged')
def tags(b):
 assert b[:3]==b'CFX';d=zlib.decompress(b[8:]);assert len(d)+8==le(b,4)
 p=(5+4*(d[0]>>3)+7)//8+4;head=d[:p];result=[]
 while p<len(d):
  v=le(d,p,2);p+=2;tag=v>>6;l=v&63
  if l==63:l=le(d,p);p+=4
  assert p+l<=len(d);result.append((tag,d[p:p+l]));p+=l
 return head,result
def fnt(q):
 fid=le(q,0,2);flags=q[2];lang=q[3];ln=q[4];name=q[5:5+ln];n=le(q,5+ln,2);base=7+ln;w=4 if flags&8 else 2
 offs=[le(q,base+w*i,w) for i in range(n+1)];assert offs[0]==w*(n+1)
 p=base+offs[-1];codes=[le(q,p+2*i,2) for i in range(n)];p+=2*n;metric=q[p:p+6];p+=6;adv=[q[p+2*i:p+2*i+2] for i in range(n)];p+=2*n;bounds=[]
 for _ in range(n):
  ln=(5+4*(q[p]>>3)+7)//8;bounds.append(q[p:p+ln]);p+=ln
 assert len(q)-p==2+6*le(q,p,2)
 return fid,flags,lang,name,metric,{c:(q[base+offs[j]:base+offs[j+1]],adv[j],bounds[j]) for j,c in enumerate(codes)},q[p:]
def outlines(b):
 # Read native SHAPE records independently and normalize all moves/edges.
 pos=0
 def get(n,s=False):
  nonlocal pos
  a=0
  for j in range(n):a=(a<<1)|((b[pos//8]>>(7-pos%8))&1);pos+=1
  return a-(1<<n) if s and n and a&(1<<(n-1)) else a
 nf,nl=get(4),get(4);assert nf==1 and nl==0;paths=[];fill0=fill1=0;p=None
 while True:
  if get(1):
   straight=get(1);n=get(4)+2
   if straight:
    if get(1):dx,dy=get(n,True),get(n,True)
    elif get(1):dx,dy=0,get(n,True)
    else:dx,dy=get(n,True),0
    p[1].append(('L',dx,dy))
   else:p[1].append(('Q',*(get(n,True) for _ in range(4))))
  else:
   f=get(5)
   if not f:break
   assert not f&16
   if f&1:
    n=get(5);p=[(get(n,True),get(n,True)),[],None];paths.append(p)
   if f&2:fill0=get(nf)
   if f&4:fill1=get(nf)
   if f&8:assert nl==0
   if p is not None:p[2]=(fill0,fill1)
 assert all(p[1] and p[2] for p in paths)
 return paths
def verify_fonts(root,source,outputs):
 check_res((source/'fonts_embedded.res').read_bytes(),outputs['fonts_embedded.res'])
 full={}
 for code,q in tags((source/'scaleform/fonts_eng_p.gfx').read_bytes())[1]:
  if code==75:
   f=fnt(q);assert all(ord(c) in f[5] and outlines(f[5][ord(c)][0]) for c in TR);full[f[3]]=f
 added=0
 for name in ['fonts_eng_ptemp.gfx','gfxfontlib.gfx']:
  p='scaleform/'+name;old,new=(source/p).read_bytes(),outputs[p];h,t=tags(old);H,T=tags(new);assert h==H and len(t)==len(T)
  for (code,q),(C,Q) in zip(t,T):
   assert code==C
   if code!=75:assert q==Q;continue
   f,F=fnt(q),fnt(Q);assert f[0]==F[0] and f[1]&~8==F[1]&~8 and f[2:5]==F[2:5] and f[6]==F[6];g,G=f[5],F[5];assert all(G[c]==v for c,v in g.items())
   expected={ord(c) for c in TR if ord(c) not in g};assert set(G)-set(g)==expected
   for c,b in zip(TR,BASE):
    v=G[ord(c)];assert outlines(v[0])
    if ord(c) not in expected:continue
    added+=1
    if f[3] in full:assert v==full[f[3]][5][ord(c)]
    else:
     src=g[ord(b)];assert v[1:]==src[1:]
     before,after=outlines(src[0]),outlines(v[0])
     if c=='ı':assert after==before or all(p in before for p in after) and len(after)<len(before)
     elif c=='î' and b'Impact' in f[3]:assert after[:len(before)-1]==before[1:] and len(after)>=len(before)
     else:assert after[:len(before)]==before and len(after)>len(before)
 assert added==57
 assert 'scaleform/fonts_eng_p.gfx' not in outputs or outputs['scaleform/fonts_eng_p.gfx']==(source/'scaleform/fonts_eng_p.gfx').read_bytes()
 print('CFX FONT HATA 0: 57 new actual vector glyphs; all original outlines, advances, kerning and nonfont tags unchanged; full source library already complete')
 check_interface((source/'interface.res').read_bytes(),outputs['interface.res'])
 return {'res_glyphs':18,'cfx_glyphs':57,'fonts':7}

def check_interface(a,b):
 def parse(raw):
  base,stop,d=(u(raw,p) for p in (12,16,20));n=u(raw,d);assert n==88 and d==u(raw,44)
  out=[]
  for k in range(n):
   p=d+8+24*k;t=raw[p:p+4];o,l,align,nf,rel=(u(raw,p+j) for j in (4,8,12,16,20));fix=[u(raw,p+20+rel+4*j) for j in range(nf)]
   out.append((t,base+o,l,align,fix,raw[base+o:base+o+l]))
  assert out[-1][1]+out[-1][2]==base+stop
  return base,d,out
 A,D,old=parse(a);B,d,new=parse(b);assert A==B and a[D+8+24*88:]==b[d+8+24*88:]
 h=bytearray(a[:A]);H=b[:B]
 for p in (16,20,44):h[p:p+4]=H[p:p+4]
 assert h==H
 def target(rows,p):
  for j,z in enumerate(rows):
   if z[1]<=p<z[1]+z[2]:return j,p-z[1]
  raise ValueError(p)
 relocation=0
 for k,(x,y) in enumerate(zip(old,new)):
  tag,o,l,align,fix,q=x;T,O,L,AL,F,Q=y;assert tag==T and align==AL and fix==F
  expected=bytearray(q)
  for f in fix:
   slot=f&~3;assert f&3 in (0,2)
   assert target(old,o+slot+i32(q,slot))==target(new,O+slot+i32(Q,slot))
   expected[slot:slot+4]=Q[slot:slot+4];relocation+=1
  if k not in (3,4):assert bytes(expected)==Q
 assert relocation==318
 S=old[3][5];T=new[3][5];g=old[4][5];G=new[4][5]
 assert S[:4]==T[:4] and S[8:96]==T[8:96] and g[4:24]==G[4:24] and g[28:32]==G[28:32]
 m,M=gmap(g),gmap(G);assert all(M[c]==v for c,v in m.items()) and set(M)-set(m)==set(ord(c) for c in 'ĞİŞğış');allow=set()
 for c,base in zip('ĞİŞğış','GISgis'):
  oldg=m[ord(base)];newg=M[ord(c)];assert oldg[16:]==newg[16:]
  x,y,X,Y=bbox(newg);ox,oy,OX,OY=bbox(oldg);assert (X-x,Y-y)==(OX-ox,OY-oy)
  before=[];after=[]
  for yy in range(y,Y):
   for xx in range(x,X):
    assert pix(S,xx,yy)==0 and (xx,yy) not in allow;allow.add((xx,yy));after.append(pix(T,xx,yy));before.append(pix(S,xx-x+ox,yy-y+oy))
  assert any(after) and before!=after and max(after)<=1
 for y in range(256):
  for x in range(256):
   if (x,y) not in allow:assert pix(S,x,y)==pix(T,x,y)
 for c in TR:
  x,y,X,Y=bbox(M[ord(c)]);assert any(pix(T,xx,yy) for yy in range(y,Y) for xx in range(x,X))
 print('INTERFACE FONT HATA 0: 6 native indexed glyphs; 318 relocations resolved to identical resource and internal offsets; all non-font contents unchanged except required pointers')
