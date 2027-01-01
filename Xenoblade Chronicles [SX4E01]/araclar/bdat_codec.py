"""Native Wii BDAT table + sector bundles. Format fields independently checked on local data.
Reference: https://github.com/roccodev/bdat-rs (legacy table layout and checksum).
"""
from pathlib import Path
import csv,re,struct,hashlib,collections
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SX4E01/kaynak/files'
FILES=('lang/en/static.arc','common/en/common.pkb','mapbdat/en/mapbdat.pkb')
CTR=re.compile(r'<[^<>]*>|@|\[[^\[\]]*\]|%[\d$.-]*[A-Za-z%]|[\r\n\t]|[\u00a2\u25a0\u25b2\u25bc\u266a]')
def controls(s):return CTR.findall(s)
def sha(x):return hashlib.sha256(x).hexdigest()
def u16(d,p):return struct.unpack_from('>H',d,p)[0]
def u32(d,p):return struct.unpack_from('>I',d,p)[0]
def cstr(d,p):return bytes(d[p:d.index(0,p)]).decode('utf-8')
def align(x,n):return (x+n-1)//n*n
def transform(d,key,encode=False):
 state=[255^(key>>8),255^(key&255)];out=bytearray(len(d))
 for i,c in enumerate(d):
  k=i%2;v=c^state[k];out[i]=v;state[k]=(state[k]+(v if encode else c))%256
 return out
def checksum(d):return sum(((v<<(i%4))&255) for i,v in enumerate(d[32:]))&65535
class Table:
 def __init__(self,b):
  assert b[:4]==b'BDAT'
  self.flags,_,self.names,self.rowlen,self.hashes,nh,self.rows,self.nr,self.bid,two,self.key,self.strings,self.slen=struct.unpack_from('>BB9HII',b,4)
  assert self.flags in (1,3) and two==2 and self.strings+self.slen<=len(b)
  self.length=self.strings+self.slen;self.raw=bytes(b[:self.length]);d=bytearray(self.raw)
  if self.flags&2:
   d[self.names:self.hashes]=transform(d[self.names:self.hashes],self.key)
   d[self.strings:]=transform(d[self.strings:],self.key)
   assert checksum(d)==self.key
  self.dec=d;self.name=cstr(d,self.names)
  pending=list(struct.unpack_from('>'+str(nh)+'H',d,self.hashes));seen=set();cols=[]
  while pending:
   node=pending.pop()
   if not node or node in seen:continue
   seen.add(node);i,nxt=struct.unpack_from('>HH',d,node);pending.append(nxt)
   label=cstr(d,node+4);typ,v,offset=struct.unpack_from('>BBH',d,i)
   if typ==1 and v==7:cols.append((label,offset))
   if typ==2 and v==7:
    ct=u16(d,i+4)
    for j in range(ct):cols.append((label+'['+str(j)+']',offset+4*j))
  self.cols=sorted(cols,key=lambda x:x[1])
  refs=collections.defaultdict(list)
  for j in range(self.nr):
   for name,of in self.cols:
    slot=self.rows+self.rowlen*j+of
    ptr=u32(d,slot);assert self.strings<=ptr<self.length,(self.name,name,ptr)
    refs[ptr].append((slot,self.bid+j,name))
  self.refs=dict(sorted(refs.items()))
  self.text={p:cstr(d,p) for p in self.refs}
 def encode(self,d):
  if self.flags&2:
   key=checksum(d);struct.pack_into('>H',d,22,key)
   d[self.names:self.hashes]=transform(d[self.names:self.hashes],key,True)
   d[self.strings:]=transform(d[self.strings:],key,True)
  return bytes(d)
 def patch(self,mapping,variable=False):
  d=bytearray(self.dec);newptrs={}
  for p,s in self.text.items():
   tr=mapping.get(p,s)
   if s==tr:continue
   raw=tr.encode('utf-8')
   if variable:
    # Keep original pool intact. Only changed string references move to appended UTF-8 strings.
    if tr not in newptrs:newptrs[tr]=len(d);d+=raw+b'\0'
    for slot,*_ in self.refs[p]:struct.pack_into('>I',d,slot,newptrs[tr])
   else:
    cap=len(s.encode('utf-8'));assert len(raw)<=cap
    d[p:p+cap+1]=raw+bytes(cap+1-len(raw))
  if variable and newptrs:
   d+=bytes(align(len(d),16)-len(d));struct.pack_into('>I',d,28,len(d)-self.strings)
  return self.encode(d)
def bundles(d):
 pos=0
 while pos<len(d):
  n,total=struct.unpack_from('>II',d,pos)
  assert 0<n<5000 and 8+4*n<=total<=len(d)-pos
  offs=struct.unpack_from('>'+str(n)+'I',d,pos+8)
  assert tuple(sorted(offs))==offs and offs[0]>=8+4*n
  tables=[]
  for j,o in enumerate(offs):
   end=offs[j+1] if j+1<n else total
   tab=Table(d[pos+o:pos+end]);assert tab.length<=end-o
   tables.append((o,end,tab))
  yield pos,total,tables
  pos+=align(total,2048)
 assert pos==align(len(d),2048)
def u8(d):
 assert d[:4]==bytes.fromhex('55aa382d')
 tab=u32(d,4);n=u32(d,tab+8);base=tab+12*n;dirs=[(n,'')];out={}
 for i in range(1,n):
  k=tab+12*i;t,o,l=struct.unpack_from('>III',d,k)
  while i>=dirs[-1][0]:dirs.pop()
  j=base+(t&0xffffff);name=dirs[-1][1]+'/'+cstr(d,j)
  if t>>24:dirs.append((l,name))
  else:out[name]=(k,o,l)
 return out
STATIC_MEMBER='/common/jp/bdat_common.bin'
def archive(d,name):
 if name==FILES[0]:
  k,o,l=u8(d)[STATIC_MEMBER];return bytes(d[o:o+l])
 return d
def eligible(name,s):
 if not s.strip() or not re.search('[A-Za-z]',s):return False
 if re.search('[\u3000-\u9fff\uff00-\uffef]',s):return False
 if name.startswith(('SYS_','bgmlist','poplist','minimaplist')):return False
 if re.fullmatch(r'[a-zA-Z0-9_./\\-]+\.(?:arc|bin|tpl|adx|t|pkb|wav)',s,re.I):return False
 return True
def scans(source=SOURCE):
 for file in FILES:
  orig=(source/file).read_bytes();data=archive(orig,file)
  for pack,(_,_,tables) in enumerate(bundles(data)):
   for j,(_,_,tab) in enumerate(tables):
    for ptr,s in tab.text.items():
     if not eligible(tab.name,s):continue
     # If fixed-width original strings share storage, exclude them rather than accidentally changing others.
     if file!=FILES[0] and any(p!=ptr and max(p,ptr)<min(p+len(t.encode('utf-8'))+1,ptr+len(s.encode('utf-8'))+1) for p,t in tab.text.items()):continue
     yield file,pack,j,tab.name,ptr,tab.refs[ptr],s
def source_rows(source=SOURCE):
 groups=collections.OrderedDict()
 for file,pack,j,name,ptr,refs,s in scans(source):
  # Cohort by exact English text; share translation only when byte budgets align.
  maxb=4096 if file==FILES[0] else len(s.encode('utf-8'))
  key=(s,maxb)
  groups.setdefault(key,[]).append((file,pack,j,name,ptr,refs))
 out=[]
 for i,((s,maxb),refs) in enumerate(groups.items()):
  f,p,j,name,ptr,rr=refs[0]
  out.append({'id':i,'asset':f,'pack':p,'table':name,'column':rr[0][2],'row':rr[0][1],'offset':ptr,'uses':sum(len(v[-1]) for v in refs),'max_bytes':maxb,'EN':s,'TR':''})
 return out
def export(source=SOURCE):
 rows=source_rows(source);dest=ROOT/'ceviri';dest.mkdir(exist_ok=True)
 f=dest/'metin.csv';assert not f.exists()
 with f.open('w',encoding='utf-8',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print('unique',len(rows),'uses',sum(x['uses'] for x in rows),collections.Counter(x['asset'] for x in rows))


def translations(root=ROOT,source=SOURCE):
 originals=source_rows(source);actual=[]
 for p in sorted((root/'ceviri').glob('metin.csv')):
  actual.extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 assert len(originals)==len(actual)
 out={}
 for a,b in zip(originals,actual):
  assert {k:str(v) for k,v in a.items() if k!='TR'}=={k:v for k,v in b.items() if k!='TR'},b['id']
  s=b['EN'];tr=b['TR']
  if not tr:continue
  assert controls(s)==controls(tr) and len(tr.encode('utf-8'))<=int(b['max_bytes']) and '\x00' not in tr,b['id']
  if tr!=s:out[(s,int(b['max_bytes']))]=tr
 return out
def selected(root,source):
 result=collections.defaultdict(dict);mapping=translations(root,source)
 for f,pack,j,name,ptr,refs,s in scans(source):
  k=(s,4096 if f==FILES[0] else len(s.encode('utf-8')))
  if k in mapping:result[(f,pack,j)][ptr]=mapping[k]
 return result
def patch_static(data,changes):
 packs=list(bundles(data));assert len(packs)==1
 _,total,tables=packs[0];assert total==len(data)
 offsets=[];first=tables[0][0];out=bytearray(data[:first])
 for i,(o,end,tab) in enumerate(tables):
  offsets.append(len(out));p=tab.patch(changes.get(i,{}),True);out+=p
  # Preserve native gap/padding.
  out+=data[o+tab.length:end]
 assert len(offsets)==len(tables)
 struct.pack_into('>II',out,0,len(offsets),len(out))
 struct.pack_into('>'+str(len(offsets))+'I',out,8,*offsets)
 return bytes(out)
def patch_u8(data,replacements):
 entries=u8(data);out=bytearray(data)
 for name,new in sorted(replacements.items()):
  k,o,l=entries[name]
  if data[o:o+l]==new:continue
  pos=align(len(out),32);out+=bytes(pos-len(out))+new
  struct.pack_into('>II',out,k+4,pos,len(new))
 return bytes(out)
def build_text(root=ROOT,source=SOURCE):
 changes=selected(root,source);outputs={}
 for f in FILES:
  orig=(source/f).read_bytes();data=archive(orig,f)
  if f==FILES[0]:
   tables={j:v for (a,p,j),v in changes.items() if a==f}
   new=patch_static(data,tables)
   if new!=data:outputs[f]=patch_u8(orig,{STATIC_MEMBER:new})
  else:
   out=bytearray(orig)
   for pack,(pos,total,tables) in enumerate(bundles(data)):
    for j,(o,end,t) in enumerate(tables):
     p=t.patch(changes.get((f,pack,j),{}))
     assert len(p)==t.length
     out[pos+o:pos+o+t.length]=p
   if out!=orig:outputs[f]=bytes(out)
 return outputs
if __name__=='__main__':export()
