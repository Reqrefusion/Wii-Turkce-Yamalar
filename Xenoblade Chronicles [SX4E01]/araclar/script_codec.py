"""Native Xenoblade SB script string pools (Wii), fixed sector-safe patch.
Section 4: BE width-2/4 offset array, pool obfuscated by ROL2 per BE32 word.
Only UTF-8 English dialogue and selectable choices are changed; other symbols,
debug strings, executable bytecode, offsets, section lengths and PKB sectors stay exact.
"""
from pathlib import Path
import struct,re,csv,collections,hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SX4E01/kaynak/files'
TARGET='script/en/script.pkb'
CTR=re.compile(r'<[^<>]*>|@|\[[^\[\]]*\]|%[\d$.-]*[A-Za-z%]|[\r\n\t]')
VISIBLE_TAG=re.compile(r'<(?:wait|del|qst_|type|p>|n>|sel=|act=|trust=|jaw=|tail_off)')
def signature(s):
 result=[]
 for tag in CTR.findall(s):
  if tag.startswith('<sel='):
   # Choices are visible text; preserve bullet count, delimiter and choice count.
   opts=tag[5:-1].split('/')
   assert all(o.startswith('・') for o in opts),tag
   result.append(('<sel>',len(opts),tuple(o.count('・') for o in opts)))
  else:result.append(tag)
 return result
def rotate(b,encode=False):
 k=len(b)//4*4
 vals=struct.iter_unpack('>I',b[:k])
 if encode:return b''.join((((v<<2)&0xffffffff)|(v>>30)).to_bytes(4,'big') for v, in vals)+b[k:]
 return b''.join(((v>>2)|((v&3)<<30)).to_bytes(4,'big') for v, in vals)+b[k:]
def eligible(s):
 v=re.sub(r'<[^<>]*>','',s)+''.join(re.findall(r'<sel=([^<>]*)>',s))
 return bool(re.search('[A-Za-z]',v) and not re.search('[\u3040-\u30fa\u3400-\u9fff]',v) and (VISIBLE_TAG.search(s) or re.search(r'Skill@? Branch|Skill@Branch',s)))
def blocks(d):
 starts=[i for i in range(0,len(d),2048) if d[i:i+4]==b'SB  ']
 assert starts and starts[0]==0 and len(d)%2048==0
 for idx,(x,e) in enumerate(zip(starts,starts[1:]+[len(d)])):
  offsets=struct.unpack_from('>13I',d,x+8)
  assert offsets[0]==64 and tuple(sorted(offsets))==offsets and x+offsets[-1]<e
  z=x+offsets[4];end=x+offsets[5]
  head,n,w=struct.unpack_from('>III',d,z)
  assert head==12 and w in (2,4)
  a=z+head+n*w
  assert a<=end
  p=rotate(d[a:end]); assert rotate(p,True)==d[a:end]
  offs=struct.unpack_from('>'+str(n)+('H' if w==2 else 'I'),d,z+head)
  assert tuple(sorted(offs))==offs
  if n: assert offs[0]==n*w
  entries=[]
  for i,o in enumerate(offs):
   begin=o-n*w;lim=(offs[i+1]-n*w) if i+1<n else len(p)
   assert 0<=begin<lim<=len(p)
   raw=p[begin:lim];nul=raw.index(0)
   assert not any(raw[nul+1:])
   entries.append((begin,lim,raw[:nul]))
  yield idx,x,e,a,end,p,entries
def scans(d):
 for bi,x,e,a,end,p,entries in blocks(d):
  for i,(begin,lim,raw) in enumerate(entries):
   try:s=raw.decode('utf8')
   except UnicodeDecodeError:continue
   if eligible(s):yield bi,x,i,len(raw),s
def source_rows(source=SOURCE):
 groups=collections.OrderedDict()
 d=(source/TARGET).read_bytes()
 for bi,x,i,cap,s in scans(d):
  groups.setdefault(s,[]).append((bi,x,i,cap))
 return [dict(id=i,block=rs[0][0],sector=rs[0][1]//2048,index=rs[0][2],uses=len(rs),max_bytes=min(r[3] for r in rs),EN=s,TR='') for i,(s,rs) in enumerate(groups.items())]
def export(root=ROOT,source=SOURCE):
 rows=source_rows(source);folder=root/'ceviri'
 assert rows
 f=folder/'script.csv';assert not f.exists()
 with f.open('w',encoding='utf8',newline='') as h:
  w=csv.DictWriter(h,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print('script unique',len(rows),'physical uses',sum(r['uses'] for r in rows))
def translations(root=ROOT,source=SOURCE):
 src=source_rows(source);actual=[]
 for f in sorted((root/'ceviri').glob('script.csv')):
  with f.open(encoding='utf-8-sig',newline='') as stream:
   reader=csv.DictReader(stream)
   assert reader.fieldnames==list(src[0]),(f.name,reader.fieldnames)
   actual.extend(reader)
 assert len(src)==len(actual)
 out={}
 for a,b in zip(src,actual):
  assert {k:str(v) for k,v in a.items() if k!='TR'}=={k:v for k,v in b.items() if k!='TR'},b['id']
  s=b['EN'];t=b['TR']
  if not t or t==s:continue
  assert '\0' not in t and len(t.encode('utf8'))<=int(b['max_bytes']) and signature(s)==signature(t),b['id']
  out[s]=t
 return out
def build_script(root=ROOT,source=SOURCE):
 d=(source/TARGET).read_bytes();out=bytearray(d);tr=translations(root,source)
 for bi,x,e,a,end,p,entries in blocks(d):
  new=bytearray(p)
  for i,(begin,lim,raw) in enumerate(entries):
   try:s=raw.decode('utf8')
   except UnicodeDecodeError:continue
   if s not in tr:continue
   t=tr[s].encode('utf8');assert len(t)<=len(raw)
   new[begin:begin+len(raw)+1]=t+bytes(len(raw)+1-len(t))
  if new!=p:out[a:end]=rotate(new,True)
 assert len(out)==len(d)
 return {TARGET:bytes(out)}
if __name__=='__main__':export()
