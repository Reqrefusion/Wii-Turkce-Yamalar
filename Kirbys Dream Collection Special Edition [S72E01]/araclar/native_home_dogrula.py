"""Independent source proof of six native HOME targets, not ROMs."""
import csv,io,json,hashlib,struct
from pathlib import Path
from collections import Counter
import brfnt_tr as B
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/native_ui'
def table(name):return list(csv.DictReader((ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='')))
def sha(b):return hashlib.sha256(b).hexdigest()
def lz(b):
 assert b[0]==16
 size=int.from_bytes(b[1:4],'little');out=bytearray();q=4
 while len(out)<size:
  mask=b[q];q+=1
  for bit in (128,64,32,16,8,4,2,1):
   if len(out)==size:break
   if mask&bit:
    n=(b[q]>>4)+3;d=((b[q]&15)<<8)+b[q+1]+1;q+=2
    assert d<=len(out) and len(out)+n<=size
    pattern=out[-d:];out.extend((pattern*((n+d-1)//d))[:n])
   else:out.append(b[q]);q+=1
 assert not any(b[q:]);return bytes(out)
def unpack(b,fst=False):
 root=0 if fst else int.from_bytes(b[4:8],'big');n=int.from_bytes(b[root+8:root+12],'big');names=root+n*12
 dirs=[(n,'')];out={}
 for i in range(1,n):
  while i>=dirs[-1][0]:dirs.pop()
  t,o,l=struct.unpack_from('>III',b,root+i*12);at=names+(t&0xffffff);name=b[at:b.index(0,at)].decode('ascii');path=dirs[-1][1]+name
  if t>>24:dirs.append((l,path+'/'))
  else:
   assert path not in out
   if fst:out[path]=l
   else:
    assert o+l<=len(b);out[path]=b[o:o+l]
 return out
def mapping(data):
 m={};pos=16
 for _ in range(int.from_bytes(data[14:16],'big')):
  tag=data[pos:pos+4];length=int.from_bytes(data[pos+4:pos+8],'big')
  assert length>=8 and pos+length<=len(data)
  if tag==b'CMAP':
   lo,hi,kind=struct.unpack_from('>HHH',data,pos+8)
   if kind==1:
    for k in range(hi-lo+1):
     v=int.from_bytes(data[pos+20+2*k:pos+22+2*k],'big')
     if v!=65535:m[lo+k]=v
   elif kind==2:
    num=int.from_bytes(data[pos+20:pos+22],'big')
    for k in range(num):
     c,v=struct.unpack_from('>HH',data,pos+22+4*k);assert c not in m;m[c]=v
   else:raise ValueError(kind)
  pos+=length
 assert pos==len(data);return m
def rows(b):
 assert b[:2]==b'\xfe\xff'
 return list(csv.reader(io.StringIO(b[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def verify(O):
 sources=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
 fst=(SOURCE/'sys/fst.bin').read_bytes();assert sha(fst)=='e9e644f45492c9c8e67720fc49c6bed7132bda39786827afcd9f523e9d35055c'
 disk=unpack(fst,True);prompts=labels=gl=other=total=0
 for p,h in sources.items():
  a=(SOURCE/'files'/p).read_bytes();b=(O/'files'/p).read_bytes()
  assert sha(a)==h and disk[p]==len(a) and a!=b
  total+=len(b)
  if p.endswith('.csv'):
   x,y=rows(a),rows(b);spec=[r for r in table('home.csv') if r['path']==p];assert len(x)==len(y)==len(spec)
   for aa,bb,r in zip(x,y,spec):
    assert aa[1]==r['EN'] and bb[1]==r['TR'] and aa[:1]+aa[2:]==bb[:1]+bb[2:];prompts+=1
   continue
  if 'LZ77_' in p:a,b=lz(a),lz(b)
  x,y=unpack(a),unpack(b);assert x.keys()==y.keys()
  spec={r['member']:r for r in table('home_grafik.csv') if r['path']==p}
  found=set();fonts=0
  for name,aa in x.items():
   bb=y[name];short=name.rsplit('/',1)[-1]
   if short in spec:
    r=spec[short];assert sha(aa)==r['sha'] and aa!=bb and len(aa)==len(bb)
    off=int.from_bytes(aa[28:32],'big');assert aa[:off]==bb[:off] and any(bb[off:]);found.add(short);labels+=1
   elif aa[:4]==b'RFNT':
    fonts+=1;ma,mb=mapping(aa),mapping(bb);assert all(mb[k]==v for k,v in ma.items())
    from font_varliklari import verify as editable_verify
    assert editable_verify(aa,bb,"HOME")==4
    fa,fb=B.Font(aa),B.Font(bb);fa.cmap=ma;fb.cmap=mb
    assert all(fa.matris(i)==fb.matris(i) and fa.metrik(i)==fb.metrik(i) for i in set(ma.values()))
    needs=set(''.join(r['TR'] for r in table('home.csv')))-set('\r\n');assert needs<=set(map(chr,mb))
    for c in set(mb)-set(ma):assert any(map(any,fb.matris(mb[c])));gl+=1
   else:assert aa==bb;other+=1
  assert found==spec.keys() and fonts==1
 assert (prompts,labels,gl)==(16,29,8)
 print(f'HOME HATA 0; {prompts} prompts, {labels} graphics, {gl} glyphs, {other} untouched archive members, 6 FST, {total} bytes')
 return 6
