"""Independent RS9P8P HOME pack, English 7-language CSV, RFNT and TPL verifier."""
DATA="/HBMD.P;1"
ARC="/HBMME.P;1"
DATA_SHA="a6f6d6d72137ada49e0e7526e2432e8e6db8f121c5a960b0355dfc0d8a883926"
ARC_SHA="8b9fbbf127f06dd1aaee9cf871dff310ab701b526ebf2857cb8cdc87a1101b7f"
from pathlib import Path
import csv,io,hashlib,struct
from PIL import Image,ImageFont,ImageDraw

def digest(x):return hashlib.sha256(x).hexdigest()
def rows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def u8(b):
 assert b[:4]==bytes.fromhex('55aa382d');base=int.from_bytes(b[4:8],'big');n=int.from_bytes(b[base+8:base+12],'big');s=base+n*12;parents=[(n,'')];entries={}
 for i in range(1,n):
  pos=base+12*i;v,o,z=struct.unpack_from('>III',b,pos)
  while i>=parents[-1][0]:parents.pop()
  off=s+(v&0xffffff);path=parents[-1][1]+'/'+b[off:b.index(0,off)].decode('ascii')
  if v>>24:parents.append((z,path))
  else:assert o+z<=len(b) and path not in entries;entries[path]=(pos,o,z)
 return entries

def parse_rfnt(b):
 assert b[:4]==b'RFNT' and int.from_bytes(b[8:12],'big')==len(b)
 chunks=[];p=16;m={}
 while p<len(b):
  tag=b[p:p+4];size=int.from_bytes(b[p+4:p+8],'big');assert size>=8 and p+size<=len(b);q=b[p:p+size];chunks.append((p,tag,q));p+=size
 assert p==len(b)
 finf=next(q for p,t,q in chunks if t==b'FINF');tpos,tglp=next((p,q) for p,t,q in chunks if t==b'TGLP');cpos,cwdh=next((p,q) for p,t,q in chunks if t==b'CWDH');cmaps=[(p,q) for p,t,q in chunks if t==b'CMAP']
 for j,x in enumerate((tpos+8,cpos+8,cmaps[0][0]+8)):assert int.from_bytes(finf[16+4*j:20+4*j],'big')==x
 start,last=struct.unpack_from('>HH',cwdh,8);assert start==0;metrics=[struct.unpack_from('>bBB',cwdh,16+3*i) for i in range(last+1)]
 for i,(p,q) in enumerate(cmaps):
  lo,hi,method=struct.unpack_from('>HHH',q,8);nextp=int.from_bytes(q[16:20],'big');assert nextp==(cmaps[i+1][0]+8 if i+1<len(cmaps) else 0)
  if method==1:
   for cp in range(lo,hi+1):
    gid=int.from_bytes(q[20+2*(cp-lo):22+2*(cp-lo)],'big')
    if gid!=65535:assert cp not in m;m[cp]=gid
  elif method==2:
   for j in range(int.from_bytes(q[20:22],'big')):
    cp,gid=struct.unpack_from('>HH',q,22+4*j);assert cp not in m;m[cp]=gid
  else:raise ValueError(method)
 cw,ch,baseline,mc,sz,count,fmt,rows,cols,w,h,ptr=struct.unpack_from('>BBBBIHHHHHHI',tglp,8);assert fmt==0 and rows==1 and cols==8 and (w,h)==(32,256) and ptr+sz*count==cpos
 def glyph(g):
  page,slot=divmod(g,rows*cols);assert page<count;ox=1+slot%rows*(cw+1);oy=1+slot//rows*(ch+1);a=[]
  for y in range(ch):
   for x in range(cw):
    xx=x+ox;yy=y+oy;off=ptr+page*sz+((yy//8)*(w//8)+xx//8)*32+yy%8*4+xx%8//2
    v=b[off];a.append((v&15) if xx%2 else (v>>4))
  return bytes(a)
 assert all(g<len(metrics) for g in m.values())
 return m,metrics,(cw,ch,baseline,mc,sz,count,rows,cols,w,h),glyph

def read_i4(b):
 assert b[:4]==bytes.fromhex('0020af30');table=int.from_bytes(b[8:12],'big');hdr=int.from_bytes(b[table:table+4],'big');h,w,fmt,off=struct.unpack_from('>HHII',b,hdr);assert fmt==0
 px=bytes((((b[off+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]&15) if x%2 else (b[off+((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]>>4))*17) for y in range(h) for x in range(w));return Image.frombytes('L',(w,h),px),off

def verify_label(orig,new,text):
 a,off=read_i4(orig);b,no=read_i4(new);assert off==no and orig[:off]==new[:off] and a.size==b.size
 from native_work import home_label
 assert home_label(orig,text)==new


def verify_messages(old,new,root):
 assert len(old)==len(new)==2720 and digest(old)==DATA_SHA and old[:160]==new[:160]
 assert old[160:162]==new[160:162]==b'\xfe\xff'
 a=old[160:].rstrip(b'\0');b=new[160:].rstrip(b'\0')
 o=list(csv.reader(io.StringIO(a[2:].decode('utf-16be'),newline=''),delimiter='\t'))
 n=list(csv.reader(io.StringIO(b[2:].decode('utf-16be'),newline=''),delimiter='\t'))
 rr=rows(root/'ceviri/home.csv');assert len(o)==len(n)==len(rr)==4
 for i,r in enumerate(rr):
  assert int(r['row'])==i and r['source_sha256']==digest(a)
  assert len(o[i])==len(n[i])==7 and n[i][:1]+n[i][2:]==o[i][:1]+o[i][2:]
  assert (o[i][1],n[i][1])==(r['EN'],r['TR'])
  assert o[i][1].count('\r\n')==n[i][1].count('\r\n')
  assert [x for x in r['EN'] if x in '\u2460\u2461']==[x for x in r['TR'] if x in '\u2460\u2461']
 # Byte-level proof: remove only exact English field substrings from both.
 def mask(q,rr,key):
  text=q[2:].decode('utf-16be')
  for r in rr:
   v='"'+r[key].replace('"','""')+'"';assert text.count(v)==1;text=text.replace(v,'"@ENGLISH_FIELD@"',1)
  return text
 assert mask(a,rr,'EN')==mask(b,rr,'TR')
 return len(rr)
def verify_archive(old,new,root):
 assert digest(old)==ARC_SHA and old[:20]==new[:20] and old[24:32]==new[24:32]
 assert struct.unpack_from('>I',old,20)[0]==len(old) and struct.unpack_from('>I',new,20)[0]==len(new)
 a,b=old[32:],new[32:];oi,ni=u8(a),u8(b);assert oi.keys()==ni.keys() and len(oi)==105
 labels=rows(root/'ceviri/home_labels.csv');targets={r['member']:r for r in labels};texts=rows(root/'ceviri/home.csv')
 required={ord(c) for r in texts for c in r['TR'] if c not in '\r\n'}|set(map(ord,'\u00c7\u011e\u0130\u00d6\u015e\u00dc\u00e7\u011f\u0131\u00f6\u015f\u00fc'))
 expected=bytearray(a);count=icons=glyphs=0
 for key,(idx,off,size) in oi.items():
  i2,no,ns=ni[key];assert i2==idx;orig=a[off:off+size];result=b[no:no+ns]
  if key.endswith('.brfnt'):
   om,omt,oinf,og=parse_rfnt(orig);nm,nmt,ninf,ng=parse_rfnt(result)
   assert len(omt)==108 and all(nm[c]==g for c,g in om.items()) and set(nm)==set(om)|required
   assert omt==nmt[:len(omt)] and oinf[:5]==ninf[:5] and oinf[6:]==ninf[6:]
   assert all(og(i)==ng(i) for i in range(108));glyphs=len(nm)-len(om)
   from native_work import home_glyph
   for c in sorted(set(nm)-set(om)):
    g=nm[c];metrics,im=home_glyph(orig,c,g);assert nmt[g]==metrics and ng(g)==bytes(v//17 for v in im.tobytes())and any(ng(g))
   assert no>=len(a) and no%32==0 and not any(b[len(a):no]) and not any(b[no+ns:])
   struct.pack_into('>II',expected,idx+4,no,ns)
  elif key in targets:
   r=targets[key];assert digest(orig)==r['source_sha256'] and (off,size)==(no,ns)
   if r['EN']!=r['TR']:verify_label(orig,result,r['TR']);expected[off:off+size]=result;count+=1
   else:assert orig==result;icons+=1
  else:assert (off,size)==(no,ns) and orig==result
 assert bytes(expected)==b[:len(a)] and count==14 and icons==4 and glyphs>0
 return count,icons,glyphs
