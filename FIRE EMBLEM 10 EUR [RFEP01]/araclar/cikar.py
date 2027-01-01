"""RFEP01 native message syntax and deduplicated translation export; local source only."""
from pathlib import Path
import struct,re,csv,hashlib,json,collections
GAME=Path(__file__).resolve().parent.parent
SOURCE=Path('C:/Users/furka/AppData/Local/Temp/opencode/wii/RFEP01/alltext/DATA/files')
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(b):
 size,ds,fix,n=struct.unpack_from('>4I',b);assert size==len(b) and fix==0 and b[16:32]==bytes(16)
 pos=32+ds;names=pos+8*n;assert names<=len(b)
 result=[]
 for i in range(n):
  d,x=struct.unpack_from('>II',b,pos+i*8);assert d<ds and names+x<len(b) and d%4==0
  key=b[names+x:b.index(b'\0',names+x)];t=b[32+d:b.index(b'\0',32+d,pos)]
  result.append((key,t,d,x))
 return result
def decode(raw):
 parts=[];i=0;japanese=False
 while i<len(raw):
  c=raw[i];n=1;token=False
  if c in (1,):n=2;token=True
  elif c in (2,7,8,12,13,14):n=3;token=True
  elif c==4:n=raw.index(b'|',i)+1-i;token=True
  elif c==5:n=raw.index(b'||',i)+2-i;token=True
  elif c<32 and c!=10:token=True
  elif c==35:
   m=re.match(rb'#(?:P[0-9A-Fa-f]{3}|[A-Z][0-9A-Fa-f]{2}|[a-z])',raw[i:])
   if m:n=len(m[0]);token=True
  elif c==64:
   m=re.match(rb'@(?:\{[^}]+\}|\[[^]]+\])?',raw[i:]);n=len(m[0]);token=True
  elif c in (0x81,0x82,0x83,0x84) and i+1<len(raw):
   if 0x40<=raw[i+1]<=0xfc and raw[i+1]!=0x7f:n=2;token=True;japanese|=c!=0x81
  elif c in (0x80,0x85,0x86,0x87,0x88,0x89,0x8a,0x8b,0x8c,0x8d,0x8e,0x8f,0x90,0x91,0x92,0x93,0x94,0x95,0x96,0x97,0x98,0x99,0x9a,0x9b,0x9c,0x9d,0x9e,0x9f):
   if i+1<len(raw) and 0x40<=raw[i+1]<=0xfc and raw[i+1]!=0x7f:n=2;japanese=True
   token=True
  assert i+n<=len(raw),(raw,i,c,n)
  x=raw[i:i+n];parts.append(('[[%s]]'%x.hex().upper()) if token else x.decode('latin1'));i+=n
 return ''.join(parts),japanese
TAG=re.compile(r'\[\[([0-9A-F]+)\]\]')
def orig_encode(txt):
 out=bytearray();last=0
 for m in TAG.finditer(txt):out+=txt[last:m.start()].encode('latin1')+bytes.fromhex(m[1]);last=m.end()
 out+=txt[last:].encode('latin1');return bytes(out)
def tokens(txt):return re.findall(r'\[\[[0-9A-F]+\]\]|\n',txt)
def text_only(txt):return TAG.sub('',txt)
def is_text(txt,jp):
 plain=text_only(txt);alpha=len(re.findall(r'[A-Za-z]',plain));other=sum(ord(c)>127 for c in plain)
 return bool(alpha and (not jp or alpha>max(3,other*3)))
def split(txt):
 # Split at native page, speaker, and dialog boundary tokens, keeping controls
 # in context-free fixed spans; in-line controls and physical line breaks stay.
 x=re.split(r'(\[\[(?:11|10|07[0-9A-F]{4})\]\])',txt)
 return x
def collect():
 rows={};refs=[];skips=collections.Counter();counts=collections.Counter()
 p=SOURCE/'Mess'
 fs=[f for f in p.glob('e_*.m') if not f.name.startswith('e_n')]
 priority={'e_common.m':0,'e_tut.m':1,'e_intro.m':2,'e_dic.m':3,'e_videomode.m':4,'e_gmap_1.m':5,'e_gmap_2.m':6,'e_gmap_3.m':7,'e_gmap_4.m':8}
 fs.sort(key=lambda f:(priority.get(f.name,10),f.name))
 for f in fs:
  b=f.read_bytes();records=parse(b);other={}
  for lang in 'dfis':
   q=f.with_name(lang+f.name[1:])
   if q.exists():other[lang]={key:t for key,t,*_ in parse(q.read_bytes())}
  frefs=[]
  for key,raw,d,x in records:
   txt,jp=decode(raw);assert orig_encode(txt)==raw
   if not is_text(txt,jp):skips[f.name]+=1;continue
   # Exclude clearly Japanese-only debug/development material and keep complete
   # source semantics when English visible content is present.
   chunks=split(txt);keyname=key.decode('cp932',errors='replace');ids=[]
   translatables=0
   for chunk in chunks:
    if not chunk or not is_text(chunk,jp):ids.append([None,chunk]);continue
    # Trim boundary newlines, whitespace and complete tags outside visible text.
    # They are preserved as fixed segments, while translator sees internal exact tags.
    m=re.match(r'^(?:\s|\[\[[0-9A-F]+\]\])*',chunk);lead=m[0];body=chunk[len(lead):]
    m=re.search(r'(?:\s|\[\[[0-9A-F]+\]\])*$' ,body);tail=m[0];body=body[:-len(tail)] if tail else body
    if not body:ids.append([None,chunk]);continue
    if lead:ids.append([None,lead])
    uid=sha(body.encode('utf8'))[:24]
    if uid not in rows:
     context=keyname
     row=dict(id=uid,file=f.name,key=context,EN=body,FR='',DE='',IT='',ES='',TR='')
     if len(chunks)==1:
      for lang,col in [('f','FR'),('d','DE'),('i','IT'),('s','ES')]:
       if key in other.get(lang,{}):
        try:row[col]=decode(other[lang][key])[0]
        except (ValueError,AssertionError):pass
     rows[uid]=row
    ids.append([uid,body]);translatables+=1
    if tail:ids.append([None,tail])
   if translatables:frefs.append([key.hex(),sha(raw),ids]);counts[f.name]+=translatables
   else:skips[f.name]+=1
  refs.append(dict(file=f.name,sha=sha(b),records=len(records),translated=frefs))
 return rows,refs,dict(skips),dict(counts)
def export():
 rows,refs,skip,counts=collect();p=GAME/'ceviri';p.mkdir(exist_ok=True)
 fields=['id','file','key','EN','FR','DE','IT','ES','TR'];rs=list(rows.values())
 # Keep original row order in one editable table.
 path=p/'metin.csv';assert not path.exists()
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rs)
 (p/'source_refs.json').write_text(json.dumps(dict(files=refs,skipped=skip,counts=counts),ensure_ascii=False,indent=2),encoding='utf8')
 print('UNIQUE',len(rows),'segments',sum(counts.values()),'source entries',sum(r['records'] for r in refs),'text entries',sum(len(r['translated']) for r in refs),'skip',sum(skip.values()))
 print('first files',collections.Counter(r['file'] for r in rows.values()).most_common(14))
if __name__=='__main__':export()

