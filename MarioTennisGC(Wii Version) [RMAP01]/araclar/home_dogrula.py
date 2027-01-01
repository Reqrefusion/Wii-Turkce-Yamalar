"""Independent read-only checks for both native HOME menu copies, English columns and RFNT/TPL assets."""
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
 from native_work import image
 proof={'source_sha256':digest(orig),'text':text,'source_bbox':list(a.point(lambda v:255 if v>32 else 0).getbbox()),'native_size':list(a.size),'offset':off}
 expected,_=image('render_label',proof);assert bytes(((v+8)//17)*17 for v in expected.tobytes())==b.tobytes()

def verify_home(root,source,manifest=None):
 labels=rows(root/'ceviri/home_labels.csv');translations=rows(root/'ceviri/home.csv');count=0;texts=0;icons=0
 required={ord(c) for r in translations for c in r['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
 for d in ['HomeButton2','HomeButton3']:
  for j,name in enumerate(['home.csv','home_nosave.csv']):
   path=d+'/'+name;old=(source/'files/hbm'/path).read_bytes();new=(root/'yama/riivolution/RMAP01/files/hbm'/path).read_bytes();assert old[:2]==new[:2]==b'\xfe\xff';o=list(csv.reader(io.StringIO(old[2:].decode('utf-16-be'),newline=''),delimiter='\t'));n=list(csv.reader(io.StringIO(new[2:].decode('utf-16-be'),newline=''),delimiter='\t'));assert len(o)==len(n)==4
   for r in [r for r in translations if int(r['member'])==j]:
    i=int(r['row']);assert digest(old)==r['source_sha256'] and o[i][1]==r['EN'] and n[i][1]==r['TR'] and o[i][:1]+o[i][2:]==n[i][:1]+n[i][2:];assert r['EN'].count('\r\n')==r['TR'].count('\r\n') and [c for c in r['EN'] if c in '①②']==[c for c in r['TR'] if c in '①②'];texts+=1
  path=d+'/homeBtn_ENG.arc';old=(source/'files/hbm'/path).read_bytes();new=(root/'yama/riivolution/RMAP01/files/hbm'/path).read_bytes();oi=u8(old);ni=u8(new);assert oi.keys()==ni.keys();targets={r['member']:r for r in labels if r['archive']==path};expected=bytearray(old);font_count=0
  for key,(idx,off,size) in oi.items():
   idx2,no,ns=ni[key];assert idx2==idx;orig=old[off:off+size];result=new[no:no+ns]
   if key.endswith('.brfnt'):
    om,omt,oinf,og=parse_rfnt(orig);nm,nmt,ninf,ng=parse_rfnt(result);assert len(omt)==108 and len(nmt)==122 and set(om)<=set(nm) and all(om[c]==nm[c] for c in om) and required<=set(nm) and omt==nmt[:len(omt)] and oinf[:5]==ninf[:5] and oinf[5:6]==(14,) and ninf[5:6]==(16,) and oinf[6:]==ninf[6:];assert all(og(i)==ng(i) for i in range(108));assert len(set(nm)-set(om))==14
    from native_work import image
    import json
    from native_work import DIR
    stored=json.loads((DIR/'plan.json').read_text('utf-8'))['records']
    for c in sorted(set(nm)-set(om)):
     g=nm[c];z=next(z for z in stored.values() if z['group']=='home_font' and z['proof']['source_sha256']==digest(orig) and z['proof']['char']==chr(c))
     proof=z['proof'];cw,ch=oinf[:2];page,slot=divmod(g,oinf[6]*oinf[7]);x=1+slot%oinf[6]*(cw+1);y=1+slot//oinf[6]*(ch+1);assert proof['gid']==g and proof['page']==page and proof['roi']==[x,y,x+cw,y+ch] and proof['source_metric_count']==len(omt)
     im,meta=image('home_font',proof);assert list(nmt[g])==meta['metric'] and ng(g)==bytes(round(v/17) for v in im.tobytes()) and any(ng(g))
    assert no>=len(old) and no%32==0 and new[len(old):no]==bytes(no-len(old)) and new[no+ns:]==bytes(len(new)-no-ns);struct.pack_into('>II',expected,idx+4,no,ns);font_count+=1
   elif key in targets:
    r=targets[key];assert digest(orig)==r['source_sha256'] and (off,size)==(no,ns)
    if r['EN']!=r['TR']:verify_label(orig,result,r['TR']);expected[off:off+size]=result;count+=1
    else:assert orig==result;icons+=1
   else:assert (off,size)==(no,ns) and orig==result
  assert font_count==1 and bytes(expected)==new[:len(old)]
 # Validate actual network source: English-only field, I8 labels and padded pixels independently.
 path='HomeButton3/network.csv';old=(source/'files/hbm'/path).read_bytes();new=(root/'yama/riivolution/RMAP01/files/hbm'/path).read_bytes();assert old[:2]==new[:2]==b'\xfe\xff'
 o=list(csv.reader(io.StringIO(old[2:].decode('utf-16-be'),newline=''),delimiter='\t'));n=list(csv.reader(io.StringIO(new[2:].decode('utf-16-be'),newline=''),delimiter='\t'));r=next(r for r in translations if int(r['member'])==2);assert len(o)==len(n)==1 and digest(old)==r['source_sha256'] and o[0][1]==r['EN'] and n[0][1]==r['TR'] and o[0][:1]+o[0][2:]==n[0][:1]+n[0][2:] and r['EN'].count('\r\n')==r['TR'].count('\r\n');texts+=1
 path='HomeButton3/homeBtn_nwm_eng.arc';old=(source/'files/hbm'/path).read_bytes();new=(root/'yama/riivolution/RMAP01/files/hbm'/path).read_bytes();oi=u8(old);ni=u8(new);assert oi==ni and len(old)==len(new);expected=bytearray(old);targets={r['member']:r for r in labels if r['archive']==path};assert len(targets)==3
 for k,(_,off,size) in oi.items():
  a,b=old[off:off+size],new[off:off+size]
  if k not in targets:assert a==b;continue
  r=targets[k];assert digest(a)==r['source_sha256'];verify_i8(a,b,r['TR']);expected[off:off+size]=b;count+=1
 assert bytes(expected)==new and (texts,count,icons)==(17,32,8)
 for d,config in [('HomeButton2',b'th_HomeBtn_b.brlyt,th_HomeBtn_b,1,1'),('HomeButton3',b'th_HomeBtn_c.brlyt,th_HomeBtn_c,1,1,0')]:
  assert (source/'files/hbm'/d/'config.txt').read_bytes()==config and not (root/'yama/riivolution/RMAP01/files/hbm'/d/'config.txt').exists()
 paths=['HomeButton2/home.csv','HomeButton2/home_nosave.csv','HomeButton2/homeBtn_ENG.arc','HomeButton3/home.csv','HomeButton3/home_nosave.csv','HomeButton3/network.csv','HomeButton3/homeBtn_ENG.arc','HomeButton3/homeBtn_nwm_eng.arc']
 base=root/'yama/riivolution/RMAP01/files/hbm';assert set(paths)=={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
 print('HOME HATA 0: 17 English fields, 32 labels (29 I4 + 3 I8), 8 icons, 2 x 14 new glyphs; all other locales and archive members preserved')
 for path in paths:
  b=(base/path).read_bytes();print('/hbm/'+path,len(b),digest(b))
 return {'text':texts,'labels':count,'icons':icons,'fonts':2,'new_glyphs':28,'paths':['/hbm/'+p for p in paths]}

def read_i8(q):
 assert q[:4]==bytes.fromhex('0020af30') and int.from_bytes(q[4:8],'big')==1
 t=int.from_bytes(q[8:12],'big');header,pal=struct.unpack_from('>II',q,t);h,w,fmt,off=struct.unpack_from('>HHII',q,header);assert fmt==1 and pal==0 and len(q)-off==((w+7)//8)*((h+3)//4)*32
 bw=(w+7)//8
 data=bytes(q[off+(y//4*bw+x//8)*32+y%4*8+x%8] for y in range(h) for x in range(w))
 return Image.frombytes('L',(w,h),data),off

def verify_i8(a,b,text):
 im,off=read_i8(a);out,no=read_i8(b);assert no==off and a[:off]==b[:off] and im.size==out.size
 from native_work import image
 w,h=im.size;proof={'source_sha256':digest(a),'text':text,'source_bbox':list(im.point(lambda v:255 if v>32 else 0).getbbox()),'native_size':[w,h],'offset':off}
 expected,_=image('render_i8',proof);assert expected.tobytes()==out.tobytes()
 bw=(w+7)//8
 for yy in range(((h+3)//4)*4):
  for xx in range(bw*8):
   if xx>=w or yy>=h:
    i=off+(yy//4*bw+xx//8)*32+yy%4*8+xx%8;assert a[i]==b[i]

if __name__=='__main__':
 verify_home(Path(__file__).resolve().parent.parent,Path.home()/'AppData/Local/Temp/opencode/wii/RMAP01/kaynak')
