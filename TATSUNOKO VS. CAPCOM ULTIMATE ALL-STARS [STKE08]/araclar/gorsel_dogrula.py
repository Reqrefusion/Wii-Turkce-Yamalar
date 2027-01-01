"""Independent STKE08 native archive/graphical patch verifier."""
import csv,hashlib,struct,pathlib,collections,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1]
WORK=pathlib.Path.home()/'AppData/Local/Temp/opencode/wii/STKE08'
SOURCE=WORK/'kaynak/files'
PATCH=ROOT/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(data,expected):
 p=0;left=0;control=0;out=bytearray()
 def byte():
  nonlocal p
  v=data[p];p+=1;return v
 def bit():
  nonlocal control,left
  if left==0:control=byte();left=8
  left-=1;return (control>>left)&1
 while len(out)<expected:
  if bit():out.append(byte());continue
  if bit():
   word=byte()*256+byte();distance=8192-word//8;size=word%8+2 if word%8 else byte()+1
  else:
   size=2+2*bit()+bit();distance=256-byte()
  assert 0<distance<=len(out)
  for j in range(size):out.append(out[-distance])
 assert len(out)==expected
 # Precise terminator: after expected length, bits 0/1 + zero word and zero tail padding.
 assert bit()==0 and bit()==1 and byte()==0 and byte()==0
 assert not any(data[p:]),('nonzero trailer',data[p:])
 return bytes(out)
def fpk(b):
 ident,n,table,total=struct.unpack_from('>4I',b)
 assert table==16 and total==len(b)
 out=[]
 for i in range(n):
  pos=table+i*48;name=b[pos:pos+36];off,size,raw=struct.unpack_from('>III',b,pos+36)
  assert off%16==0 and off+size<=len(b)
  out.append((name,off,size,raw,b[off:off+size]))
 return out
def u8(b):
 assert b[:4]==bytes.fromhex('55aa382d');tab,head,data=struct.unpack_from('>III',b,4)
 n=struct.unpack_from('>I',b,tab+8)[0];s=tab+12*n;dirs=[(n,'')];result={}
 for j in range(1,n):
  while j>=dirs[-1][0]:dirs.pop()
  t,offset,length=struct.unpack_from('>III',b,tab+j*12);name=b[s+(t&0xffffff):].split(b'\0',1)[0].decode('ascii')
  path=dirs[-1][1]+'/'+name
  if t>>24:assert j<length<=n;dirs.append((length,path))
  else:assert offset+length<=len(b);result[path]=(offset,length,b[offset:offset+length])
 return result
def tex(b):
 assert b[:4]==bytes.fromhex('0020af30') and struct.unpack_from('>I',b,4)[0]==1
 table=struct.unpack_from('>I',b,8)[0];hdr,pal=struct.unpack_from('>II',b,table)
 h,w,fmt,start=struct.unpack_from('>HHII',b,hdr)
 tw,th,bs={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),8:(8,8,32),9:(8,4,32)}[fmt]
 size=((w+tw-1)//tw)*((h+th-1)//th)*bs
 assert start+size<=len(b) and b[hdr+33]==b[hdr+34]==0
 return (w,h,fmt,start,size,b[:start],b[start+size:])
def main():
 rows=list(csv.DictReader((ROOT/'ceviri/gorseller.csv').open('r',encoding='utf-8-sig',newline='')))
 expected=collections.defaultdict(dict)
 for row in rows:
  if row['TR']==row['EN']:continue
  hashes=dict(x.split('=',1) for x in row['sha256'].split(';'))
  for spec in row['targets'].split(';'):
   rel,idx=spec.split('@');expected[rel,int(idx)][row['path']]=hashes[spec]
 xml=ET.parse(PATCH/'STKE08.xml').getroot();assert xml.tag=='wiidisc' and xml.find('id').attrib=={'game':'STKE','developer':'08'}
 fst=SOURCE.parent/'sys/fst.bin';fpaths=u8_fst(fst.read_bytes())
 chunks=collections.defaultdict(list);total=0
 for e in xml.findall('./patch/file'):
  a=e.attrib;rel=a['disc'].lstrip('/');assert a['disc']=='/'+rel and rel in fpaths
  path=(PATCH/a['external']).resolve();assert path.is_relative_to(PATCH.resolve())
  b=path.read_bytes();offset=int(a['offset'],0);length=int(a['length'],0);assert length==len(b);total+=length
  chunks[rel].append((offset,b,a['resize']=='true'))
 home=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
 for i in (2,12):expected['fpack/cmn/0000.fpk',i]={}
 seq=collections.defaultdict(list)
 for r in csv.DictReader((ROOT/'ceviri/seq_inceleme.csv').open(encoding='utf-8-sig',newline='')):seq['fpack/'+r['fpk'],int(r['member'])].append(r)
 for key in seq:expected[key]={}
 assert set(chunks)=={a for a,b in expected},(set(chunks),set(expected))
 count=0;seq_count=0
 for rel,ps in chunks.items():
  old=(SOURCE/rel).read_bytes();new=bytearray(old);end=0
  for off,b,resize in sorted(ps):
   assert off>=end and off<=len(new);end=off+len(b)
   if end>len(new):assert resize;new.extend(b'\0'*(end-len(new)))
   new[off:end]=b
  a,b=fpk(old),fpk(new);assert len(a)==len(b) and old[:12]==new[:12]
  for i,(x,y) in enumerate(zip(a,b)):
   assert x[0]==y[0]
   if (rel,i) not in [('fpack/cmn/0000.fpk',j) for j in (2,5,12)]:assert x[3]==y[3]
   if (rel,i) not in expected:assert x==y,(rel,i,'unrelated member differs');continue
   orig=decode(x[4],x[3]);mod=decode(y[4],y[3]);buf=bytearray(orig)
   if rel=='fpack/cmn/0000.fpk' and i in (2,12):validate_home_csv(orig,mod,home,i);continue
   if (rel,i) in seq:seq_count+=validate_seq(orig,mod,seq[rel,i]);continue
   if orig[:4]!=bytes.fromhex('55aa382d'):
    oa,ma=tex0(orig),tex0(mod);assert oa.keys()==ma.keys()
    for name,(o,n,d,l) in oa.items():
     assert ma[name]==(o,n,d,l)
     if name in expected[rel,i]:
      assert sha(orig[o:o+n])==expected[rel,i][name]
      assert orig[o+d:o+d+l]!=mod[o+d:o+d+l]
      buf[o+d:o+d+l]=mod[o+d:o+d+l];count+=1
    assert bytes(buf)==mod
    continue
   oa,ma=u8(orig),u8(mod)
   assert oa.keys()==ma.keys()
   for name,(o,n,q) in oa.items():
    mo,mn,mq=ma[name]
    if rel=='fpack/cmn/0000.fpk' and i==5 and name.endswith('.brfnt'):
     validate_home_font(q,mq,home);assert mo>=len(orig) and mo%32==0 and mod[mo:mo+mn]==mq and not any(mod[len(orig):mo]) and not any(mod[mo+mn:])
     tab=struct.unpack_from('>I',orig,4)[0];nodes=struct.unpack_from('>I',orig,tab+8)[0]
     matches=[tab+12*j for j in range(1,nodes) if struct.unpack_from('>II',orig,tab+12*j+4)==(o,n)];assert len(matches)==1
     struct.pack_into('>II',buf,matches[0]+4,mo,mn)
     continue
    assert (o,n)==(mo,mn)
    if name in expected[rel,i]:
     assert sha(q)==expected[rel,i][name] and q!=mq
     assert tex(q)==tex(mq),('metadata/palette changed',rel,name)
     buf[o:o+n]=mq;count+=1
    else:assert q==mq,(rel,i,name,'unrelated U8 differs')
   assert bytes(buf)==mod[:len(orig)]
   if not (rel=='fpack/cmn/0000.fpk' and i==5):assert len(orig)==len(mod)
 from seq_native_dogrula import verify
 verify(xml.findall('./patch/memory'))
 assert count==sum(map(len,expected.values()))
 assert seq_count==sum(r["kind"]=="metin" and r["TR"].strip()!=r["EN"].strip() and len(r["TR"])<=int(r["capacity"]) and all(32<=ord(c)<=126 or c in "ÇÖÜ" for c in r["TR"]) for rr in seq.values() for r in rr)
 print('HATA=0',len(rows),'logical rows',count,'native texture copies',len(chunks),'FPKs',total,'bytes',len(home),'HOME text rows',seq_count,'SEQ rows')
def validate_seq(orig,mod,rows):
 import re
 assert len(orig)==len(mod)
 loc=[]
 for m in re.finditer(bytes.fromhex('2cbe0000'),orig):
  p=m.end();q=orig.find(b'\0',p);x=orig[p:q]
  if x and len(x)<1000 and all(32<=v<127 or v in (10,13) for v in x):loc.append(p)
 assert loc==[int(r['offset'],0) for r in rows]
 expect=bytearray(orig);count=0
 for r in rows:
  assert sha(orig)==r['raw_sha256'];p=int(r['offset'],0);cap=int(r['capacity']);en=r['EN'].encode('ascii');assert orig[p:p+cap+1]==en+b'\0'*(cap+1-len(en));assert (p+cap+1)%4==0
  tr=r['TR'];allowed=r['kind']=='metin' and tr.strip()!=r['EN'].strip() and all(32<=ord(c)<=126 or c in 'ÇÖÜ' for c in tr) and len(tr)<=cap
  if not allowed:assert mod[p:p+cap+1]==orig[p:p+cap+1];continue
  data=mod[p:p+cap+1];txt,zero=data.split(b'\0',1)
  decoded=''.join({128:'Ç',129:'Ö',130:'Ü'}.get(b,chr(b)) for b in txt)
  assert all(32<=b<=126 or b in (128,129,130) for b in txt) and decoded.strip()==tr.strip() and not any(zero)
  expect[p:p+cap+1]=data;count+=1
 assert bytes(expect)==mod
 return count
def validate_home_csv(orig,mod,rows,index):
 import io
 assert orig[:2]==mod[:2]==b'\xfe\xff'
 old=list(csv.reader(io.StringIO(orig[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
 new=list(csv.reader(io.StringIO(mod[2:].decode('utf-16-be'),newline=''),delimiter='\t'));assert len(old)==len(new)==4
 sub=[r for r in rows if int(r['member'])==index];assert len(sub)==4
 for r in sub:
  n=int(r['row']);assert sha(orig)==r['source_sha256'] and old[n][1]==r['EN'] and new[n][1]==r['TR'];assert old[n][:1]+old[n][2:]==new[n][:1]+new[n][2:]
  assert r['EN'].count('\r\n')==r['TR'].count('\r\n')
  assert ''.join(c for c in r['EN'] if c in '①②')==''.join(c for c in r['TR'] if c in '①②')
def validate_home_font(orig,mod,rows):
 import sys
 sys.path.insert(0,str(ROOT.parent/'araclar'))
 import brfnt_kapsama as bk
 def parse(f):
  bl=bk.bloklar(f);m=bk.cmap_oku(f,bl)
  assert f[:4]==b'RFNT' and struct.unpack_from('>I',f,8)[0]==len(f)
  fin=next(o for t,o,n in bl if t=='FINF');tg=next(o for t,o,n in bl if t=='TGLP');cw=next(o for t,o,n in bl if t=='CWDH');cm=next(o for t,o,n in bl if t=='CMAP')
  assert struct.unpack_from('>III',f,fin+16)==(tg+8,cw+8,cm+8)
  w,h,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=struct.unpack_from('>BBBBIHHHHHHI',f,tg+8)
  assert fmt==0 and ptr+ss*sheets==cw
  a,z=struct.unpack_from('>HH',f,cw+8);assert a==0
  metrics=f[cw+16:cw+16+3*(z+1)]
  def glyph(gid):
   sheet,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(w+1);y0=1+(cell//rows)*(h+1);bits=[]
   for y in range(h):
    for x in range(w):
     xx=x0+x;yy=y0+y;o=ptr+sheet*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
     bits.append(f[o]>>(4 if xx%2==0 else 0)&15)
   return bytes(bits)
  return m,metrics,glyph,z+1
 old,om,og,n0=parse(orig);new,nm,ng,n1=parse(mod)
 assert old.items()<=new.items() and nm[:len(om)]==om
 assert all(og(g)==ng(g) for g in set(old.values()))
 required={ord(c) for x in rows for c in x['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
 assert required<=set(new)
 additions=set(new)-set(old);assert n1-n0==len(additions)
 assert all(new[c]>=n0 and any(ng(new[c])) for c in additions)
 assert len({ng(new[c]) for c in additions})==len(additions)
 print('HOME native font verified',len(additions),'glyphs',n0,'->',n1)
def tex0(b):
 import re
 assert b[:4]==b'bres'
 out={}
 for m in re.finditer(b'TEX0',b):
  o=m.start()
  if o+44>len(b):continue
  n,v,parent,data,name=struct.unpack_from('>IIiIi',b,o+4)
  if v not in (1,2,3) or not (0<n<=len(b)-o and 0<=o+name<len(b)):continue
  label=b[o+name:].split(b'\0',1)[0].decode('ascii','replace')
  w,h,fmt,levels=struct.unpack_from('>HHII',b,o+28)
  if fmt not in (2,3,5,6,14) or levels!=1:continue
  tw,th,bs={2:(8,4,32),3:(4,4,32),5:(4,4,32),6:(4,4,64),14:(8,8,32)}[fmt]
  length=((w+tw-1)//tw)*((h+th-1)//th)*bs
  if data+length>n:continue
  key='TEX0/'+label;assert key not in out;out[key]=(o,n,data,length)
 return out
def u8_fst(b):
 n=struct.unpack_from('>I',b,8)[0];s=n*12;dirs=[(n,'')];paths=set()
 for j in range(1,n):
  while j>=dirs[-1][0]:dirs.pop()
  t,o,l=struct.unpack_from('>III',b,j*12);name=b[s+(t&0xffffff):].split(b'\0',1)[0].decode('ascii');path=dirs[-1][1]+'/'+name
  if t>>24:dirs.append((l,path))
  else:paths.add(path.lstrip('/'))
 return paths
if __name__=='__main__':main()
