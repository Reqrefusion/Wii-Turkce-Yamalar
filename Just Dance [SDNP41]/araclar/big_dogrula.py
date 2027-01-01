"""Independent BIG, TextPackages and FlashPackages structural/source audit."""
import csv,struct,re,hashlib
from collections import defaultdict
from big_font import font,CHARS

def sha(b):return hashlib.sha256(b).hexdigest()
def uint(b,p):return int.from_bytes(b[p:p+4],'little')
def table(b):
 assert b[:4]==b'BIG\0' and uint(b,8)==24
 offs=[uint(b,112+8*i) for i in range(24)]+[len(b)];assert offs[0]==0x107b31 and all(a<z for a,z in zip(offs,offs[1:]))
 res=[]
 for i,(a,z) in enumerate(zip(offs,offs[1:])):
  p=40112+124*i;v=b[a:z];assert b[p:p+4]==v[:4] and z<=len(b)
  res.append((b[p+20:p+84].split(b'\0',1)[0].decode('ascii'),a,v))
 return offs[0],res

def text(b):
 assert uint(b,0)==len(b)-8 and b[4:12]==bytes.fromhex('09000000d7000000')
 p=12;records=[]
 for i in range(215):
  row=[]
  for j in range(10):
   n=int.from_bytes(b[p:p+2],'little');v=b[p+2:p+2+n];assert n>=2 and n%2==0 and v[-2:]==b'\0\0';row.append((b[p:p+n+2],v));p+=n+2
  records.append(row)
 assert b[p:]==b'\0'*4;return records

def flash(b):
 assert uint(b,0)==len(b)-4 and uint(b,4)==1 and uint(b,8)==69
 base=4980;res=[];last=0
 for i in range(69):
  p=12+i*72;name=b[p:p+32].split(b'\0',1)[0].decode('ascii');n,a=struct.unpack_from('<II',b,p+64);assert a==last and n>0;last=a+n;v=b[base+a:base+last];assert len(v)==n and v[:4]==b'CLIP';res.append((name,b[p:p+64],v))
 assert base+last==len(b);return res

def clip(b):
 assert b[:8]==b'CLIP'+bytes((3,0,0,0))
 a=len(b)-uint(b,8);assert a>=24
 q=b[a:];assert q[:3]==b'GFX' and uint(q,4)==len(q);raw=q[8:];p=(5+4*(raw[0]//8)+7)//8+4;head=raw[:p];out=[]
 while p<len(raw):
  start=p;v=int.from_bytes(raw[p:p+2],'little');p+=2;k=v//64;n=v%64
  if n==63:n=uint(raw,p);p+=4
  x=raw[p:p+n];p+=n;assert len(x)==n;out.append((k,x,raw[start:p]))
  if k==0:break
 assert p==len(raw) and out[-1][0]==0;return b[:8]+b[12:a+4],head,out

def field(q):
 p=2+(5+4*(q[2]//8)+7)//8;bits=int.from_bytes(q[p:p+2],'big');p+=2
 if bits&(1<<8):p+=2
 if bits&(1<<7):p=q.index(0,p)+1
 if bits&(1<<8):p+=2
 if bits&(1<<10):p+=4
 if bits&(1<<9):p+=2
 if bits&(1<<5):p+=9
 p=q.index(0,p)+1;assert bits&(1<<15) and q.index(0,p)==len(q)-1
 return q[:p],q[p:-1].decode('utf8')

def verify(root,source,new):
 old=(source/'files/WD_bin_wii.bf').read_bytes();base,A=table(old);Base,B=table(new);assert base==Base
 h=bytearray(new[:Base]);changes=0
 for i,((name,a,o),(N,b,n)) in enumerate(zip(A,B)):
  assert name==N;h[112+8*i:116+8*i]=old[112+8*i:116+8*i];p=40112+124*i;h[p:p+4]=old[p:p+4]
  if i not in (2,3):assert o==n;changes+=o!=n
 assert h==old[:base] and changes==0
 # Entire English-only table: keys and all eight other language fields are byte-exact, including padding.
 source_rows=text(A[3][2]);patched=text(B[3][2]);rows=list(csv.DictReader((root/'ceviri/ana_metin.csv').open(encoding='utf-8-sig',newline='')));assert len(rows)==len(source_rows)==len(patched)==215
 ctrl=re.compile(r'<[^>]+>|\[[^]]+\]|[\r\n\t]');changed=0;needed=set()
 for i,(r,a,b) in enumerate(zip(rows,source_rows,patched)):
  assert a[0]==b[0] and a[2:]==b[2:]
  en=a[1][1].decode('utf-16le');tr=b[1][1].decode('utf-16le');x=en.rstrip('\0');y=tr.rstrip('\0');assert int(r['index'])==i and r['ID']==a[0][1].decode('utf-16le').rstrip('\0') and x==r['EN'] and y==r['TR'] and sha(a[1][1])==r['english_sha256'] and len(en)-len(x)==len(tr)-len(y)==int(r['nulls']) and ctrl.findall(x)==ctrl.findall(y)
  changed+=a[1]!=b[1];needed|={ord(c) for c in re.sub('<[^>]+>','',y) if c not in '\r\n\t'}
 assert changed==208
 # Every other CLIP and all descriptor metadata must remain exact, including all media.
 f,g=flash(A[2][2]),flash(B[2][2]);targets=defaultdict(dict)
 for n in ('gfx_metin.csv','gfx_menu.csv'):
  for r in csv.DictReader((root/'ceviri'/n).open(encoding='utf-8-sig',newline='')):
   i=int(r['character']);assert i not in targets[r['clip']];targets[r['clip']][i]=r
 donor={}
 for k,z,raw in clip(f[1][2])[2]:
  if k==75:
   H,name,M,G,K=font(z);donor[name]=(M,G,K)
 assert len(donor)==3
 glyphs=0;labels=0;untouched=0
 for i,((name,h,a),(N,H,b)) in enumerate(zip(f,g)):
  assert name==N and h==H
  if i!=0 and name not in targets:assert a==b;untouched+=1;continue
  ha,x,oldtags=clip(a);hb,y,newtags=clip(b);assert ha==hb and x==y and len(oldtags)==len(newtags);found=set()
  for (k,q,oldraw),(K,Q,newraw) in zip(oldtags,newtags):
   assert k==K
   if i==0 and k==75:
    hd,n,m,chars,kern=font(q);HD,N,M,Chars,Kern=font(Q);dm,dchars,dkern=donor[n];assert (hd,n,m,kern)==(HD,N,M,Kern) and m==dm and all(chars[c]==Chars[c]==dchars[c] for c in chars) and list(Chars)==sorted(Chars) and len(chars)==484 and len(Chars)==490
    missing=set(Chars)-set(chars);assert missing==set(map(ord,CHARS))-chars.keys() and len(missing)==6 and all(Chars[c]==dchars[c] for c in missing) and set(map(ord,CHARS))<=Chars.keys() and needed<=Chars.keys();glyphs+=len(missing);continue
   cid=int.from_bytes(q[:2],'little') if k==37 else -1
   if i!=0 and cid in targets[name]:
    r=targets[name][cid];assert sha(a)==r['clip_sha256'] and sha(q)==r['tag_sha256'] and cid not in found;found.add(cid);p,t=field(q);P,T=field(Q);assert p==P and t==r['EN'] and T==r['TR'] and re.findall('<[^>]+>',t)==re.findall('<[^>]+>',T);labels+=1
    if name not in ('lava','score','pause'):
     label=re.sub('<[^>]+>','',T);fr=re.search(r'face="([^"]+)"',T)[1];sz=int(re.search(r'size="([0-9]+)"',T)[1]);family={'$TitleFont':b'Milford\0','$NormalFont':b'LiteraDMed\0','$SmallFont':b'SCORE\0'}[fr]
     gg=donor[family][1];assert set(map(ord,label))<=set(gg)
     n=Q[2]>>3;data=int.from_bytes(Q[2:2+(5+4*n+7)//8],'big');pad=8*((5+4*n+7)//8)-5-4*n
     vals=[(data>>(pad+n*(3-i)))&((1<<n)-1) for i in range(4)];vals=[x-(1<<n) if x>>(n-1) else x for x in vals]
     assert sum(int.from_bytes(gg[ord(c)][1],'little',signed=True) for c in label)*sz<=1024*(vals[1]-vals[0])
   else:assert oldraw==newraw
  if i!=0:assert found==set(targets[name])
 assert glyphs==18 and labels==sum(map(len,targets.values())) and untouched==68-len(targets)
 print('BIG HATA 0:',len(rows),'English records,',changed,'changed, 8 other languages exact; 18 genuine source glyphs across 3 fonts,',labels,'fixed labels,',untouched,'unchanged CLIPs, 22 unchanged BIG members; media and all other fields byte-exact.')
 return {'text':len(rows),'changed':changed,'glyphs':glyphs,'labels':labels,'clips_unchanged':untouched}
