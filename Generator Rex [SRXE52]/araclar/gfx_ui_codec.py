"""Source-bound Scaleform DefineEditText fallback labels. Do not change scripts/media."""
from pathlib import Path
import csv,struct,hashlib,re
from gfxfont import tags,font,Reader
GAME=Path(__file__).resolve().parents[1]
CSV=GAME/'ceviri/gfx_ui.csv'
def sha(b):return hashlib.sha256(b).hexdigest()
def getstr(b,p):
 z=b.index(0,p);return b[p:z].decode('utf-8'),z+1
def edit(b):
 cid=struct.unpack_from('<H',b)[0];r=Reader(b[2:]);n=r.read(5);rect=[r.read(n,True) for _ in range(4)]
 p=2+(r.p+7)//8;f1,f2=b[p:p+2];p+=2;fid=None;class_name=None;height=None;maxlen=None
 if f1&1:fid=struct.unpack_from('<H',b,p)[0];p+=2
 if f2&128:class_name,p=getstr(b,p)
 if f1&1 or f2&128:height=struct.unpack_from('<H',b,p)[0];p+=2
 if f1&4:p+=4
 if f1&2:maxlen=struct.unpack_from('<H',b,p)[0];p+=2
 if f2&32:p+=9
 var,p=getstr(b,p);prefix=b[:p]
 if f1&128:txt,p=getstr(b,p)
 else:txt=''
 assert p==len(b)
 return cid,fid,rect,height,maxlen,prefix,txt,(f1,f2),class_name,var
def load():
 with CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 d={}
 for r in rows:
  k=(r['asset'],int(r['id']));assert k not in d
  assert r['TR'] and r['TR']!=r['EN']
  assert re.findall(r'<[^>]*>|\$[^$]*\$|[\r\n\t]',r['EN'])==re.findall(r'<[^>]*>|\$[^$]*\$|[\r\n\t]',r['TR'])
  assert '\0' not in r['TR']
  d[k]=r
 return d
def patch(raw,name,rows):
 chosen={i:r for (n,i),r in rows.items() if n==name}
 if not chosen:return raw,0
 fs={font(b)[0]:font(b)[4] for t,st,at,b in tags(raw) if t==75}
 out=bytearray();last=0;hit=set()
 for t,st,at,b in tags(raw):
  if t!=37:continue
  i,fid,rect,height,maxlen,pre,txt,fl,cl,var=edit(b)
  if i not in chosen:continue
  r=chosen[i];new=r['TR']
  from native_inputs import guard_label
  guard_label(name,i,b,pre,txt,rect,fid,maxlen,height)
  assert r['EN']==txt and r['prefix_sha']==sha(pre) and int(r['font'])==fid
  assert maxlen is None or len(new)<=maxlen
  assert set(map(ord,new.replace('\r','').replace('\n','').replace('\t','')))<=set(fs[fid]),(name,i,new)
  if not fl[0]&64 and height:
   width=max(sum(fs[fid].get(ord(c),(b'',0,b''))[1] for c in line)*height/20480 for line in re.split(r'[\r\n]',new))
   assert width<=rect[1]-rect[0],(name,i,'textbox width',width,rect[1]-rect[0])
  body=pre+new.encode('utf-8')+b'\0'
  assert edit(body)[:6]==edit(b)[:6] and edit(body)[7:]==edit(b)[7:]
  out+=raw[last:st]+struct.pack('<HI',(37<<6)|63,len(body))+body;last=at+len(b);hit.add(i)
 assert hit==set(chosen)
 out+=raw[last:];struct.pack_into('<I',out,4,len(out));result=bytes(out)
 assert [t for t,_,_,_ in tags(raw)]==[t for t,_,_,_ in tags(result)]
 return result,len(hit)
