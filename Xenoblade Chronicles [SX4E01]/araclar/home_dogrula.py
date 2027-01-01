"""Independent read-only checks for the native HOME menu, English columns and RFNT/TPL assets."""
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
 assert p==len(b) and len(chunks)==int.from_bytes(b[14:16],'big')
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
 from font_varliklari import label
 mask,rec=label(orig,text);x,y,X,Y=rec['box'];expected=a.copy();expected.paste(mask.point(lambda v:v*17),(x,y));assert expected.tobytes()==b.tobytes()



P='hbm/en/hbm.arc';CSV='/hbm/home.csv';IN='/hbm/homeBtn.arc'
def payload(raw,entry):
 _,o,n=entry;return raw[o:o+n]
def compare_appended(old,new,paths):
 oi=u8(old);ni=u8(new);assert oi.keys()==ni.keys();expected=bytearray(old);end=len(old)
 for key,(i,o,n) in oi.items():
  j,no,nn=ni[key];assert i==j
  if key in paths:
   assert no%32==0 and no>=len(old);struct.pack_into('>II',expected,i+4,no,nn)
  else:assert (o,n)==(no,nn) and payload(old,oi[key])==payload(new,ni[key])
 assert bytes(expected)==new[:len(old)]
 for a,b in sorted((ni[k][1],ni[k][2]) for k in paths):
  assert a>=end and new[end:a]==bytes(a-end);end=a+b
 assert new[end:]==bytes(len(new)-end)
 return oi,ni
def verify_home(root,src,outputs):
 old=(src/P).read_bytes();new=outputs[P];oi,ni=compare_appended(old,new,{CSV,IN})
 o=payload(old,oi[CSV]);n=payload(new,ni[CSV]);assert o[:2]==n[:2]==b'\xfe\xff'
 oldrows=list(csv.reader(io.StringIO(o[2:].decode('utf-16-be'),newline=''),delimiter='\t'));newrows=list(csv.reader(io.StringIO(n[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
 tr=rows(root/'ceviri/home.csv');assert len(oldrows)==len(newrows)==len(tr)==4
 for row in tr:
  i=int(row['row']);a,b=oldrows[i],newrows[i];assert len(a)==len(b)==10
  assert row['source_sha256']==digest(o) and a[1]==row['EN'] and b[1]==row['TR'] and a[:1]+a[2:]==b[:1]+b[2:]
  assert a[1].count('\r\n')==b[1].count('\r\n') and [c for c in a[1] if c in '①②']==[c for c in b[1] if c in '①②']
 # Byte-exact unchanged CSV segments, including spaces outside quoted fields.
 want=o[2:].decode('utf-16-be')
 for row in tr:
  token='"'+row['EN'].replace('"','""')+'"';repl='"'+row['TR'].replace('"','""')+'"'
  assert token in want;want=want.replace(token,repl,1)
 assert want.encode('utf-16-be')==n[2:]
 old=payload(old,oi[IN]);new=payload(new,ni[IN]);oi=u8(old);ni=u8(new);assert oi.keys()==ni.keys()
 labels=rows(root/'ceviri/home_labels.csv');expected=bytearray(old);targets={r['member']:r for r in labels};count=icons=fonts=0
 required={ord(c) for row in tr for c in row['TR'] if c not in '\r\n'}|set(map(ord,'ğĞıİşŞçÇöÖüÜ'))
 for k,(i,o,n) in oi.items():
  j,no,nn=ni[k];assert i==j;a=payload(old,oi[k]);b=payload(new,ni[k])
  if k.endswith('.brfnt'):
   om,omt,oinf,og=parse_rfnt(a);nm,nmt,ninf,ng=parse_rfnt(b)
   assert required<=set(nm) and all(nm[c]==v for c,v in om.items()) and omt==nmt[:len(omt)] and all(og(g)==ng(g) for g in range(len(omt)))
   assert oinf[:5]==ninf[:5] and oinf[6:]==ninf[6:]
   added=set(nm)-set(om);assert len(nmt)==len(omt)+len(added)
   from font_varliklari import home
   for c in added:
    g=nm[c];mask,rec=home(a,c);assert rec['gid']==g and tuple(rec['metrics'])==nmt[g] and ng(g)==mask.tobytes() and any(ng(g))
   assert no%32==0 and no>=len(old) and new[len(old):no]==bytes(no-len(old)) and new[no+nn:]==bytes(len(new)-no-nn)
   struct.pack_into('>II',expected,i+4,no,nn);fonts+=1
  elif k in targets:
   row=targets[k];assert row['source_sha256']==digest(a) and (o,n)==(no,nn)
   if row['EN']!=row['TR']:
    verify_label(a,b,row['TR']);expected[o:o+n]=b;count+=1
   else:assert a==b;icons+=1
  else:assert (o,n)==(no,nn) and a==b
 assert bytes(expected)==new[:len(old)] and (count,icons,fonts)==(14,4,1)
 print('HOME HATA 0:',len(tr),'text,',count,'native labels,',icons,'player icons preserved,',len(added),'RFNT glyphs added; audio/source locales unchanged')
 return {'text':len(tr),'labels':count,'icons':icons,'fonts':fonts,'new_glyphs':len(added)}
