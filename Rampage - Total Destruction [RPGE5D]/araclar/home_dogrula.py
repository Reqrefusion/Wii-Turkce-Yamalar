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
 import os
 if os.environ.get('RPGE5D_SYSTEM_MODE')!='generated':
  from system_work import home_label
  from home_menu import tpl_mask
  a,off=tpl_mask(orig);b,no=tpl_mask(new);assert no==off and orig[:off]==new[:off] and b.tobytes()==home_label(orig,text).tobytes()
  return
 a,off=read_i4(orig);b,no=read_i4(new);assert off==no and orig[:off]==new[:off] and a.size==b.size
 x,y,X,Y=a.point(lambda v:255 if v>32 else 0).getbbox();w,h=a.size;font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+40,z[3]-z[1]+40));ImageDraw.Draw(mask).text((20-z[0],20-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());scale=min((w-4)/mask.width,(Y-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));left=0 if x<2 else max(0,min(w-nw,(x+X-nw)//2));expected=Image.new('L',(w,h));expected.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(left,y+(Y-y-nh)//2));assert bytes(((v+8)//17)*17 for v in expected.tobytes())==b.tobytes()

def verify_home(root,source,outputs):
 labels=rows(root/'ceviri/home_labels.csv');translations=rows(root/'ceviri/home.csv');count=0;texts=0;icons=0
 required={ord(c) for r in translations for c in r['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
 for d in ['homebutton']:
  for j,name in enumerate(['home.csv','home_nosave.csv']):
   path=d+'/'+name;old=(source/'files'/path).read_bytes();new=outputs['/files/'+path];assert old[:2]==new[:2]==b'\xfe\xff';o=list(csv.reader(io.StringIO(old[2:].decode('utf-16-be'),newline=''),delimiter='\t'));n=list(csv.reader(io.StringIO(new[2:].decode('utf-16-be'),newline=''),delimiter='\t'));assert len(o)==len(n)==4
   for r in [r for r in translations if int(r['member'])==j]:
    i=int(r['row']);assert digest(old)==r['source_sha256'] and o[i][1]==r['EN'] and n[i][1]==r['TR'] and o[i][:1]+o[i][2:]==n[i][:1]+n[i][2:];assert r['EN'].count('\r\n')==r['TR'].count('\r\n') and [c for c in r['EN'] if c in '①②']==[c for c in r['TR'] if c in '①②'];texts+=1
  path=d+'/homeBtn_ENG.arc';old=(source/'files'/path).read_bytes();new=outputs['/files/'+path];oi=u8(old);ni=u8(new);assert oi.keys()==ni.keys();targets={r['member']:r for r in labels if r['archive']==path};expected=bytearray(old);font_count=0
  for key,(idx,off,size) in oi.items():
   idx2,no,ns=ni[key];assert idx2==idx;orig=old[off:off+size];result=new[no:no+ns]
   if key.endswith('.brfnt'):
    om,omt,oinf,og=parse_rfnt(orig);nm,nmt,ninf,ng=parse_rfnt(result);assert len(omt)==108 and len(nmt)==121 and set(om)<=set(nm) and all(om[c]==nm[c] for c in om) and required<=set(nm) and omt==nmt[:len(omt)] and oinf[:5]==ninf[:5] and oinf[5:6]==(14,) and ninf[5:6]==(16,) and oinf[6:]==ninf[6:];assert all(og(i)==ng(i) for i in range(108));assert len(set(nm)-set(om))==13
    cw,ch,baseline=oinf[:3];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26)
    for c in sorted(set(nm)-set(om)):
     import os
     if os.environ.get('RPGE5D_SYSTEM_MODE')!='generated':
      from system_work import glyph
      saved,metrics=glyph(orig,c,nm[c]);assert tuple(metrics)==nmt[nm[c]] and ng(nm[c])==bytes(v//17 for v in saved.getdata())
      continue
     g=nm[c];left,top,right,bottom=font.getbbox(chr(c),anchor='ls');assert nmt[g]==(left,right-left,round(font.getlength(chr(c))));im=Image.new('L',(cw,ch));ImageDraw.Draw(im).text((-left,baseline),chr(c),font=font,fill=255,anchor='ls');assert ng(g)==bytes(round(v/17) for v in im.tobytes()) and any(ng(g))
    assert no>=len(old) and no%32==0 and new[len(old):no]==bytes(no-len(old)) and new[no+ns:]==bytes(len(new)-no-ns);struct.pack_into('>II',expected,idx+4,no,ns);font_count+=1
   elif key in targets:
    r=targets[key];assert digest(orig)==r['source_sha256'] and (off,size)==(no,ns)
    if r['EN']!=r['TR']:verify_label(orig,result,r['TR']);expected[off:off+size]=result;count+=1
    else:assert orig==result;icons+=1
   else:assert (off,size)==(no,ns) and orig==result
  assert font_count==1 and bytes(expected)==new[:len(old)]
 assert (texts,count,icons)==(8,14,4)
 print('HOME HATA 0: 8 English fields, 14 native I4 labels, 4 icons preserved, 13 RFNT glyphs added; all other languages/members unchanged.')

 return {'text':texts,'labels':count,'icons':icons,'fonts':1,'new_glyphs':13}
