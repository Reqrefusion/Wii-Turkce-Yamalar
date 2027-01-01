#!/usr/bin/env python3
"""Independent native verification of actual Riivolution outputs; no producer import."""
import pathlib,struct,csv,re,xml.etree.ElementTree as ET,argparse,hashlib,json
from PIL import Image
from home_dogrula import verify_home
from strap_dogrula import check_strap
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RPGE5D\kaynak')
U=lambda b,o:struct.unpack_from('>I',b,o)[0]
SIG=lambda x:re.findall(r'\x0b[^\x0b]*\x0b|%[A-Za-z]|\n',x)
def z(b,o):return b[o:b.index(0,o)]
def inventory(data):
 n=U(data,8);pool=n*12;assert pool<len(data)
 result={};stack=[('',n)]
 for i in range(1,n):
  q=i*12;tag,offset,size=struct.unpack_from('>III',data,q)
  while i>=stack[-1][1]:stack.pop()
  name=z(data,pool+(tag&0xffffff)).decode('ascii')
  path=stack[-1][0]+'/'+name
  if tag>>24:stack.append((path,size))
  else:result[path]=size
 return result
def read_tables(b):
 found=[]
 for m in re.finditer(rb'\x00\x00\x00\x04\x00\x00\x00\x09\x00\x00',b):
  q=m.start();n=U(b,q+8)
  if not 1<=n<=10000 or U(b,q+12)!=0x54 or U(b,q+16)!=0x54+n*4:continue
  base=q-28; offsets=struct.unpack_from('>10I',b,q+12)
  assert offsets==tuple(0x54+4*n*i for i in range(10))
  pts=[[base+x for x in struct.unpack_from('>%dI'%n,b,base+t)] for t in offsets]
  allstr=[[z(b,x) for x in t] for t in pts]
  found.append((base,n,offsets,pts,allstr))
 return found
def chunks(b):
 n=U(b,0x60);a=U(b,0x68);t=U(b,0x70);aend=U(b,0x6c)+a;tend=U(b,0x74)+t
 assert aend<=t<=tend<=len(b)
 result=[]
 for i in range(n):
  j,o,s,to,ts=struct.unpack_from('>HIIII',b,0x78+18*i)
  assert j==i and a+o+s<=aend and t+to+ts<=tend
  result.append((b[a+o:a+o+s],b[t+to:t+to+ts],a+o,t+to))
 return result,tend
def fdf(m):
 a,c=struct.unpack_from('<II',m,0x308);o=0x358+a+c
 char=m[0x358:0x358+a].split(b'\0')[0];alias=m[0x358+a:o].split(b'\0')[0]
 assert (len(m)-o)%36==0
 rows=[m[q:q+36] for q in range(o,len(m),36)]
 return char,alias,rows
def check_font(om,nm,od,nd,op,np,plan=None,assets=None):
 assert om[:0x308]==nm[:0x308] and om[0x310:0x358]==nm[0x310:0x358]
 assert od[:10]==nd[:10] and od[12:]==nd[12:]
 w,oh=struct.unpack_from('>HH',od,8);nw,nh=struct.unpack_from('>HH',nd,8);assert nw==w and nh>oh
 assert np[:len(op)]==op
 oc,oa,orr=fdf(om);nc,na,nrr=fdf(nm)
 assert nc.startswith(oc) and na.startswith(oa)
 assert len(nrr)>len(orr)
 for a,b in zip(orr,nrr):
  assert a[:8]==b[:8] and a[16:]==b[16:]
  oy=struct.unpack_from('<ff',a,8);ny=struct.unpack_from('<ff',b,8)
  assert all(abs(x*oh-y*nh)<0.0001 for x,y in zip(oy,ny))
 glyphs={r[32] for r in nrr}
 if na.startswith(b'aA'):glyphs|={a for a,b in zip(na[::2],na[1::2]) if b in glyphs}
 assert set('ÇĞİÖŞÜçğıöşü'.encode('cp1254'))<=glyphs
 pp=1 if U(nd,4)==1 else 2;bw,bh=(8,4) if pp==1 else (4,4);aw=(w+bw-1)//bw*bw
 get=lambda x,y:int.from_bytes(np[((y//bh)*(aw//bw)+x//bw)*bw*bh*pp+((y%bh)*bw+x%bw)*pp:((y//bh)*(aw//bw)+x//bw)*bw*bh*pp+((y%bh)*bw+x%bw)*pp+pp],'big')
 if plan is not None:
  sha=lambda b:hashlib.sha256(b).hexdigest()
  assert plan['source']=={'meta':sha(om),'atlas':sha(op),'descriptor':sha(od)} and plan['kind']==U(od,4)
  assert plan['source_size']==[w,oh] and plan['output_size']==[w,nh] and plan['source_records_sha256']==sha(b''.join(orr))
  assert oc.hex()==plan['source_characters_hex'] and oa.hex()==plan['source_alias_hex'] and nc.hex()==plan['output_characters_hex'] and na.hex()==plan['output_alias_hex']
  assert len(plan['glyphs'])==len(nrr)-len(orr);oldmap={r[32]:r for r in reversed(orr)};seen=set()
  oldget=lambda x,y:int.from_bytes(op[((y//bh)*(aw//bw)+x//bw)*bw*bh*pp+((y%bh)*bw+x%bw)*pp:((y//bh)*(aw//bw)+x//bw)*bw*bh*pp+((y%bh)*bw+x%bw)*pp+pp],'big')
  for g,r in zip(plan['glyphs'],nrr[len(orr):]):
   assert r.hex()==g['output_record_hex'] and r[32]==g['code'] and bytes([r[32]]).decode('cp1254')==g['char'] and g['mask']==f"{plan['name']}/{r[32]:02x}.png"
   donor=oldmap[ord(g['donor'])];assert donor.hex()==g['donor_record_hex'];sx0,sx1,sy0,sy1=g['source_roi'];x0,x1,y0,y1=g['output_roi']
   def rect(r,h):
    q=struct.unpack_from('<4f',r);return [round(q[0]*w),round(q[1]*w-.5)+1,round(q[2]*h),round(q[3]*h-.5)+1]
   assert rect(donor,oh)==g['source_roi'] and rect(r,nh)==g['output_roi'];assert sha(b''.join(oldget(x,y).to_bytes(pp,'big') for y in range(sy0,sy1) for x in range(sx0,sx1)))==g['source_crop_sha256']
   with Image.open(assets/g['mask']) as im:
    assert im.format=='PNG' and im.mode==('L' if pp==1 else 'I;16') and im.size==(x1-x0,y1-y0)==tuple(g['size'])
    for y in range(y0,y1):
     for x in range(x0,x1):assert (x,y) not in seen and im.getpixel((x-x0,y-y0))==get(x,y);seen.add((x,y))
  # Existing tiled image bytes are untouched; outside the appended editable cells must be zero.
  for y in range((oh+bh-1)//bh*bh,nh):
   for x in range(aw):assert (x,y) in seen or get(x,y)==0
 for r in nrr[len(orr):]:
  x0,x1,y0,y1=struct.unpack_from('<4f',r)
  X0,X1=round(x0*w),round(x1*w-.5)+1;Y0,Y1=round(y0*nh),round(y1*nh-.5)+1
  assert 0<=X0<X1<=w and oh<=Y0<Y1<=nh and any(get(x,y) for y in range(Y0,Y1) for x in range(X0,X1))
 return len(nrr)-len(orr)
def verify(root=ROOT,source=SOURCE):
 with (root/'ceviri/loc.csv').open(encoding='utf-8-sig',newline='') as f:rows={(r['table'],int(r['index'])):r for r in csv.DictReader(f)}
 assert len(rows)==503
 fst=inventory((source/'sys/fst.bin').read_bytes());dst=root/'yama/riivolution';tree=ET.parse(dst/'RPGE5D.xml');assert tree.find('id').attrib=={'game':'RPGE','developer':'5D'}
 groups={};actual=set();total=0
 for e in tree.findall('.//file'):
  disc=e.get('disc');ext=e.get('external');assert disc in fst and ext.startswith('RPGE5D/files/')
  path=dst/ext;assert path.is_file();blob=path.read_bytes();total+=len(blob);actual.add(path.resolve())
  if 'offset' in e.attrib:
   start=int(e.get('offset'),16);size=int(e.get('length'),16);assert size==len(blob) and 0<=start<start+size<=fst[disc] and e.get('resize')=='false'
  else:start=None
  groups.setdefault(disc,[]).append((start,blob))
 assert actual=={p.resolve() for p in (dst/'RPGE5D').rglob('*') if p.is_file()}
 expected={'/Shell/Loading.bdg','/Shell/Loading_Controller.bdg','/Shell/VShell.bdg','/Shell/MemoryCard.bdg','/Shell/Shell.bdg','/Game/WorldGui.bdg','/Shell/CommonGUI.bdg','/homebutton/home.csv','/homebutton/home_nosave.csv','/homebutton/homeBtn_ENG.arc'}
 expected|={'/Game/'+x+'.bdg' for x in ['Chicago','Dallas','HongKong','LasVegas','London','LosAngeles','NewYork','SanFrancisco']}
 assert set(groups)==expected
 fonts={'/Shell/CommonGUI.bdg':[(17,18),(19,20)]}
 # Shell.bdg için sadece çeviri aralıkları değişebilir.
 aliases={'Loading':'common','Loading_Controller':'common','VShell':'common','MemoryCard':'memory','Shell':'shell'}
 assets=root/'varliklar/fdf_glyphs';plan=json.loads((assets/'font_plan.json').read_text(encoding='utf8'));assert plan['version']==1 and len(plan['fonts'])==4
 assert {x.relative_to(assets).as_posix() for x in assets.rglob('*.png')}=={g['mask'] for f in plan['fonts'].values() for g in f['glyphs']}
 seen=set();physical=changed=font_count=font_glyphs=table_count=0;home={}
 for disc,parts in groups.items():
  b=(source/('files'+disc)).read_bytes();assert len(b)==fst[disc]
  if parts[0][0] is None:
   assert len(parts)==1;n=parts[0][1]
  else:
   buf=bytearray(b);last=0
   for start,blob in sorted(parts):assert start>=last;buf[start:start+len(blob)]=blob;last=start+len(blob)
   n=bytes(buf)
  if disc.startswith('/homebutton/'):home['/files'+disc]=n;continue
  oldtabs=read_tables(b);newtabs=read_tables(n);assert len(oldtabs)==len(newtabs)
  allowed=[]
  for (o,c,off,op,os),(q,nc,noff,np,ns) in zip(oldtabs,newtabs):
   assert c==nc and off==noff and os[0]==ns[0] and os[2:]==ns[2:]
   typ=pathlib.Path(disc).stem
   typ=('common' if c==85 else 'game') if typ=='WorldGui' else aliases.get(typ,typ)
   for i,key in enumerate(os[0]):
    r=rows[typ,i];seen.add((typ,i));assert r['key'].encode('ascii')==key and r['EN'].encode('cp1252')==os[1][i]
    want=r['TR'].encode('cp1254');assert ns[1][i]==want and SIG(r['TR'])==SIG(r['EN'])
    changed+=want!=os[1][i];physical+=1
   assert o==q and op[0]==np[0] and op[2:]==np[2:]
   start=o+off[1];end=start+4*c;first=min(op[1]);last=min(op[2]);allowed.extend(((start,end),(first,last)))
   # exact untouched bytes from the other languages as encoded in original native pool
   assert all(first<=j<last and j%4==0 for j in np[1])
   table_count+=1
  masked=bytearray(b)
  for start,end in allowed:masked[start:end]=n[start:end]
  if disc not in fonts:
   assert bytes(masked)==n
  else:
   old,oe=chunks(bytes(masked));new,ne=chunks(n);assert len(old)==len(new) and b[oe:]==n[ne:]
   touched=set()
   for ti,fi in fonts[disc]:
    touched|={ti,fi}
    font_glyphs+=check_font(old[fi][0],new[fi][0],old[ti][0],new[ti][0],old[ti][1],new[ti][1],plan['fonts'][disc.lstrip('/')+f'#{ti}:{fi}'],assets);font_count+=1
   for i,(x,y) in enumerate(zip(old,new)):
    if disc=='/Shell/Shell.bdg' and i==4:
     check_strap(root,x,y)
    elif i not in touched:assert x[:2]==y[:2],(disc,i)
 assert seen==set(rows) and physical==758 and table_count==15 and font_count==2 and font_glyphs==12
 verify_home(root,source,home)
 print('HATA 0:',len(rows),'tekil;',physical,'fiziksel;',changed,'değişen;',table_count,'LOC;',font_count,'FDF;',font_glyphs,'yeni glif; tekil FST',len(groups),'parça',sum(len(x) for x in groups.values()),total,'bayt')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=pathlib.Path,default=SOURCE);a=ap.parse_args();verify(source=a.kaynak)

