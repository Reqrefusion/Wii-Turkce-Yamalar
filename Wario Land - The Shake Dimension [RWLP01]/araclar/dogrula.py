"""Independent BPE/GFAC, aligned BMG, hierarchical U8 and font proof."""
import csv,struct,re,functools,xml.etree.ElementTree as ET
import sys;sys.path.insert(0,__file__.rsplit(chr(92),1)[0]);import kayis
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RWLP01/kaynak/DATA/files'
PATCH=ROOT/'yama/riivolution/RWLP01/files'
RELS=['env/Message/English_EUR/__PACK__.gfa','env/Common/Common/__PACK__.gfa','env/Common/Ending/__PACK__.gfa','env/Common/Movie/__PACK__.gfa']
TOKEN=re.compile(r'\[\[\d+\]\]|<[^<>]+>')
def be(b,o):return struct.unpack_from('>I',b,o)[0]
def le(b,o):return struct.unpack_from('<I',b,o)[0]
def bpe(data,expected):
 p=0;out=bytearray()
 while p<len(data):
  pairs={};index=0
  while index<256:
   control=data[p];p+=1
   if control>=128:index+=control-127;control=0
   if index>=256:assert index==256;break
   for _ in range(control+1):
    assert index<256
    x=data[p];p+=1
    if x!=index:pairs[index]=(x,data[p]);p+=1
    index+=1
  n=int.from_bytes(data[p:p+2],'big');p+=2;assert p+n<=len(data)
  @functools.lru_cache(None)
  def expand(c):
   if c not in pairs:return bytes([c])
   a,b=pairs[c];return expand(a)+expand(b)
  for c in data[p:p+n]:out.extend(expand(c))
  p+=n;assert len(out)<=expected
 assert p==len(data) and len(out)==expected
 return bytes(out)
def gfac(raw):
 assert raw[:4]==b'GFAC'
 unknown,version,info,isize,base,dsize=struct.unpack_from('<6I',raw,4)
 assert base+dsize==len(raw) and raw[base:base+4]==b'GFCP'
 v,c,n,z=struct.unpack_from('<4I',raw,base+4);assert c==1 and z+20==dsize
 d=bpe(raw[base+20:],n);cnt=le(raw,info);items=[];pos=0
 for i in range(cnt):
  h,nameoff,size,off=struct.unpack_from('<4I',raw,info+4+16*i)
  k=nameoff&0xffffff;name=raw[k:raw.index(0,k)].decode('ascii')
  assert off-base==pos and pos+size<=len(d)
  items.append((name,h,nameoff,d[pos:pos+size]));pos+=size
 assert pos==len(d)
 return (unknown,version,info,isize,base,v,c,raw[info+4+16*cnt:base]),items
def bmg(raw):
 assert raw[:8]==b'MESGbmg1' and be(raw,8)==len(raw) and len(raw)%32==0 and be(raw,12)==2
 assert raw[32:36]==b'INF1'
 infsz=be(raw,36);assert infsz%32==0
 n,es=struct.unpack_from('>HH',raw,40);assert es==8
 o=32+infsz;assert raw[o:o+4]==b'DAT1'
 dsz=be(raw,o+4);assert dsz%32==0 and o+dsz==len(raw)
 base=o+8;assert raw[base:base+2]==b'\0\0'
 rows=[];escapes=[];last=base+2
 for i in range(n):
  pos=base+be(raw,48+i*8);assert pos==last
  parts=[];ee=[]
  while True:
   assert pos+2<=len(raw)
   c=raw[pos:pos+2]
   if c==b'\0\0':pos+=2;break
   if c==b'\0\x1a':
    z=raw[pos+2];assert z>=3 and pos+z<=len(raw);ee.append(raw[pos:pos+z]);parts.append(f'[[{len(ee)-1}]]');pos+=z
   else:parts.append(c.decode('utf-16-be'));pos+=2
  rows.append(''.join(parts));escapes.append(ee);last=pos
 assert len(raw)-last<32 and not any(raw[last:])
 metadata=bytearray(raw[:o]);metadata[8:12]=bytes(4)
 for i in range(n):metadata[48+i*8:52+i*8]=bytes(4)
 return rows,escapes,bytes(metadata)
def u8(b):
 assert b[:4]==bytes.fromhex('55aa382d');r=be(b,4);n=be(b,r+8);pool=r+12*n;out={};dirs={};stack=[(n,'')]
 for i in range(1,n):
  while i>=stack[-1][0]:stack.pop()
  o=r+i*12;word,a,z=struct.unpack_from('>III',b,o)
  q=pool+(word&0xffffff);name=stack[-1][1]+'/'+b[q:b.index(0,q)].decode('latin1')
  if word>>24:
   assert i<z<=stack[-1][0];dirs[name]=(i,a,z);stack.append((z,name))
  else:
   assert z+a<=len(b);out[name]=(o,a,z)
 return dirs,out
def font(b):
 assert b[:4]==b'RFNT' and be(b,8)==len(b)
 tags=[];pos=16
 while pos<len(b):
  sz=be(b,pos+4);assert sz>=8 and pos+sz<=len(b);tags.append((b[pos:pos+4],pos,b[pos:pos+sz]));pos+=sz
 cm={};metrics={}
 for tag,o,q in tags:
  if tag==b'CMAP':
   lo,hi,m=struct.unpack_from('>HHH',q,8)
   if m==0:
    first=struct.unpack_from('>H',q,20)[0]
    cm.update({c:first+c-lo for c in range(lo,hi+1)})
   elif m==1:
    cm.update({c:v for c,v in zip(range(lo,hi+1),struct.unpack_from('>'+str(hi-lo+1)+'H',q,20)) if v!=65535})
   elif m==2:
    n=struct.unpack_from('>H',q,20)[0];cm.update(dict(struct.unpack_from('>HH',q,22+4*j) for j in range(n)))
   else:raise ValueError(m)
  elif tag==b'CWDH':
   lo,hi=struct.unpack_from('>HH',q,8)
   metrics.update({gid:struct.unpack_from('>bBB',q,16+3*(gid-lo)) for gid in range(lo,hi+1)})
 t=next(o for tag,o,q in tags if tag==b'TGLP')
 cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,w,h,ptr=struct.unpack_from('>BBBBIHHHHHHI',b,t+8)
 assert fmt in (1,3)
 def glyph(gid):
  sheet,slot=divmod(gid,rows*cols);assert sheet<sheets
  x0=1+(slot%rows)*(cw+1);y0=1+(slot//rows)*(ch+1);out=bytearray()
  for y in range(y0,y0+ch):
   for x in range(x0,x0+cw):
    if fmt==1:i=ptr+sheet*ss+((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8;out.append(b[i])
    else:i=ptr+sheet*ss+((y//4)*(w//4)+x//4)*32+(y%4)*8+(x%4)*2;out.extend(b[i:i+2])
  return bytes(out)
 return cm,metrics,glyph
def verify():
 rows=list(csv.DictReader((ROOT/'ceviri/msbt/RWLP01.csv').open(encoding='utf-8-sig',newline='')))
 tr={r['anahtar']:r for r in rows};assert len(rows)==len(tr)==577
 seen=set();count=0;fonts=oldglyphs=newglyphs=0
 for j,rel in enumerate(RELS):
  ao,ae=gfac((SRC/rel).read_bytes());bo,be_=gfac((PATCH/rel).read_bytes());assert ao==bo and [x[:3] for x in ae]==[x[:3] for x in be_]
  for (name,_,__,old),(_,_,__,new) in zip(ae,be_):
   if j==0:
    kind=name.removeprefix('message_english_EUR_').removesuffix('.bmg')
    en,esc,meta=bmg(old);tt,esc2,meta2=bmg(new);assert len(en)==len(tt) and esc==esc2 and meta==meta2
    for i,(a,b) in enumerate(zip(en,tt)):
     key=f'{kind}_{i}';r=tr[key];seen.add(key);assert r['EN']==a and b==(r['TR'] if r['TR'].strip() else a)
     assert TOKEN.findall(a)==TOKEN.findall(b) and a.count('\n')==b.count('\n');count+=a!=b
    print('BMG HATA 0',name,len(en),'rows; original control payloads/INF1 metadata and DAT1 alignment exact')
   elif old!=new:
    od,of=u8(old);nd,nf=u8(new);assert od==nd and of.keys()==nf.keys()
    proof=bytearray(old);add=[]
    for k,(node,a,size) in of.items():
     node2,b,n=nf[k];assert node==node2
     v=old[a:a+size];z=new[b:b+n]
     if k.endswith('.brfnt'):
      m,mt,glyph=font(v);q,qt,glyph2=font(z)
      assert all(q[c]==gid for c,gid in m.items())
      assert all(mt[gid]==qt[gid] and glyph(gid)==glyph2(gid) for gid in set(m.values()))
      need=set(map(ord,'\u011f\u011e\u0131\u0130\u015f\u015e\u00e7\u00c7\u00f6\u00d6\u00fc\u00dc'))
      assert need<=set(q) and all(any(glyph2(q[c])) for c in need)
      assert len(set(q)-set(m))==6
      fonts+=1;oldglyphs+=len(set(m.values()));newglyphs+=6
      assert b>=len(old) and b%32==0;struct.pack_into('>II',proof,node+4,b,n);add.append((b,n))
     else:assert (a,size)==(b,n) and v==z
    assert bytes(proof)==new[:len(old)]
    pos=len(old)
    for b,n in sorted(add):assert not any(new[pos:b]);pos=b+n
    assert not any(new[pos:]) and len(new)-pos<32
    print('U8 HATA 0',name,'directories',len(od),'files',len(of),'all nonfont resources and topology byte-exact')
 assert seen==set(tr) and fonts==4 and newglyphs==24
 xml=ET.parse(ROOT/'yama/riivolution/RWLP01.xml');nodes=xml.findall('.//file')
 for p in kayis.PAKETLER: assert (PATCH/p).read_bytes()==kayis.uygula((SRC/p).read_bytes()),p
 assert len(nodes)==7 and {x.get('disc') for x in nodes}=={'/'+p for p in RELS+kayis.PAKETLER+['homemenu/HomeButton2/homeBtn_ENG.arc']}
 assert all(x.get('external')=='RWLP01/files'+x.get('disc') for x in nodes)
 fst=(ROOT.parent/'raporlar/dosya-listeleri/RWLP01.txt').read_text(encoding='utf-8-sig').splitlines()
 assert all(any(line.strip().removeprefix('DATA/files/').removeprefix('./files/')==p for line in fst) for p in RELS)
 print('HATA 0',len(rows),'rows',count,'changed',fonts,'fonts',oldglyphs,'old glyphs exact',newglyphs,'new glyphs; 4 FST targets')
if __name__=='__main__':verify()
