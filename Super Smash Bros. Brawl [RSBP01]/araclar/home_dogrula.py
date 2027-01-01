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
 x,y,X,Y=a.point(lambda v:255 if v>32 else 0).getbbox();w,h=a.size;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+40,z[3]-z[1]+40));ImageDraw.Draw(mask).text((20-z[0],20-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());scale=min((w-4)/mask.width,(Y-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));left=0 if x<2 else max(0,min(w-nw,(x+X-nw)//2));expected=Image.new('L',(w,h));expected.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(left,y+(Y-y-nh)//2));assert bytes(((v+8)//17)*17 for v in expected.tobytes())==b.tobytes()



import os
ROOT=Path(__file__).resolve().parents[1]
REL='system/homebutton/home_eng.pac'
SHA='e26a8a8a7c030c4c6c6f58ffd54d45eb3fe1ee596ed3551de2e0d35b92d811b4'
def native_members(raw):
 assert raw[:4]==b'ARC\0' and len(raw)>=64
 n=int.from_bytes(raw[6:8],'big');p=64;members=[]
 for i in range(n):
  hdr=raw[p:p+32];assert len(hdr)==32
  z=int.from_bytes(hdr[4:8],'big');end=p+32+z;nxt=(end+31)&~31
  assert nxt<=len(raw);members.append((hdr,raw[p+32:end],raw[end:nxt]));p=nxt
 assert p==len(raw)
 return raw[:64],members
def verify_home(root=ROOT):
 base=Path(os.environ.get('RSBP01_SOURCE',str(Path.home()/'AppData/Local/Temp/opencode/wii/RSBP01/kaynak/files')))
 p=base/REL
 if not p.is_file():p=Path.home()/'AppData/Local/Temp/opencode/wii/RSBP01/home_audit/files'/REL
 raw=p.read_bytes();result=(root/'yama/riivolution/RSBP01/files'/REL).read_bytes()
 assert digest(raw)==SHA
 h,old=native_members(raw);H,new=native_members(result);assert h==H and len(old)==len(new)==5
 for i,((oh,ov,op),(nh,nv,np)) in enumerate(zip(old,new)):
  assert oh[:4]==nh[:4] and oh[8:]==nh[8:]
  if i not in (0,2):assert (oh,ov,op)==(nh,nv,np)
  else:assert not any(op) and not any(np)
 a=old[0][1];A=new[0][1]
 assert digest(a)=='9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2'
 tc=old[2][1];TC=new[2][1]
 assert tc[:2]==TC[:2]==bytes.fromhex('feff')
 assert digest(tc)=='8a0bc17e6dd252a623b9ba5d89ab32e56c795d6f49fea29e2da65f2fd6b0af9c'
 o=list(csv.reader(io.StringIO(tc[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
 n=list(csv.reader(io.StringIO(TC[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
 csvrows=rows(root/'ceviri/home.csv');assert len(o)==len(n)==len(csvrows)==4 and all(len(row)==7 for row in o+n)
 expected=tc[2:].decode('utf-16-be')
 for row in csvrows:
  i=int(row['row']);assert int(row['member'])==2 and row['source_sha256']==digest(tc)
  assert o[i][1]==row['EN'] and n[i][1]==row['TR'] and o[i][:1]+o[i][2:]==n[i][:1]+n[i][2:]
  assert row['EN'].count('\r\n')==row['TR'].count('\r\n')
  assert [c for c in row['EN'] if c in '①②']==[c for c in row['TR'] if c in '①②']
  en='"'+row['EN'].replace('"','""')+'"';tr='"'+row['TR'].replace('"','""')+'"'
  assert expected.count(en)==1;expected=expected.replace(en,tr,1)
 assert TC==bytes.fromhex('feff')+expected.encode('utf-16-be')
 required={ord(c) for row in csvrows for c in row['TR'] if c not in '\r\n'}|set(map(ord,'çğıİöşüÇĞÖŞÜ'))
 labels=rows(root/'ceviri/home_labels.csv');assert len(labels)==18;targets={row['member']:row for row in labels}
 oi=u8(a);ni=u8(A);assert len(oi)==len(ni)==105 and oi.keys()==ni.keys()
 exp=bytearray(a);count=icons=fonts=0
 for key,(idx,off,size) in oi.items():
  i,no,ns=ni[key];assert i==idx;orig=a[off:off+size];changed=A[no:no+ns]
  if key.endswith('.brfnt'):
   om,omt,oinf,og=parse_rfnt(orig);nm,nmt,ninf,ng=parse_rfnt(changed)
   assert len(omt)==108 and len(nmt)==121 and all(om[c]==nm[c] for c in om) and required<=set(nm) and omt==nmt[:108] and oinf[:5]==ninf[:5] and oinf[5:6]==(14,) and ninf[5:6]==(16,) and oinf[6:]==ninf[6:] and all(og(i)==ng(i) for i in range(108))
   assert len(set(nm)-set(om))==13
   from font_varliklari import verify as verify_assets
   assert verify_assets(orig,changed,'home_font')==13
   assert no>=len(a) and no%32==0 and A[len(a):no]==bytes(no-len(a)) and A[no+ns:]==bytes(len(A)-no-ns)
   struct.pack_into('>II',exp,idx+4,no,ns);fonts+=1
  elif key in targets:
   row=targets[key];assert row['archive']==REL and digest(orig)==row['source_sha256'] and (off,size)==(no,ns)
   if row['EN']!=row['TR']:verify_label(orig,changed,row['TR']);exp[off:off+size]=changed;count+=1
   else:assert orig==changed;icons+=1
  else:assert (off,size)==(no,ns) and orig==changed
 assert bytes(exp)==A[:len(a)] and (count,icons,fonts)==(14,4,1)
 print('HOME HATA 0 | 4 English prompts, 14 native I4 labels, 13 added RFNT glyphs, 86 other U8 members, 3 exact outer members',len(result),'B')
if __name__=='__main__':verify_home()
