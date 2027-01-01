from pathlib import Path
import os,struct,zlib,hashlib,csv,json,collections,io
GAME=Path(__file__).resolve().parent.parent
TEMP=Path('C:/Users/furka/AppData/Local/Temp/opencode/wii/SF8P01')
def sha(x):return hashlib.sha256(x).hexdigest()
def u32(b,p):return struct.unpack_from('>I',b,p)[0]
def pak_paths():
 if os.environ.get('SF8P01_FILES'):
  root=Path(os.environ['SF8P01_FILES'])
  for f in sorted(root.rglob('*.pak')):yield f,f.relative_to(root).as_posix()
  return
 for folder in ('pak','world'):
  for f in sorted((TEMP/folder/'files').rglob('*.pak')):yield f,f.relative_to(TEMP/folder/'files').as_posix()
def header(f):
 with f.open('rb') as x:
  b=x.read(128);assert b[:8]==b'\0\0\0\2\0\0\0\x40' and b[0x40:0x44]==b'\0\0\0\3'
  assert b[0x44:0x48]==b'STRG' and b[0x4c:0x50]==b'RSHD' and b[0x54:0x58]==b'DATA'
  s,h,d=[u32(b,o) for o in (0x48,0x50,0x58)];r=0x80+s;rb=r+h;x.seek(r);a=x.read(h);n=u32(a,0)
  assert rb+d==f.stat().st_size and n*24+4<=h
  rows=[struct.unpack_from('>I4sQII',a,4+i*24) for i in range(n)]
  for c,k,i,l,o in rows:assert c in (0,1) and o%64==0 and l%64==0 and o+l<=d
 return b,r,rb,rows
def decompress(blob,compressed):
 if not compressed:return blob
 assert blob[:4]==b'CMPD';n=u32(blob,4);p=8+8*n;out=[]
 for j in range(n):
  a,z=struct.unpack_from('>II',blob,8+j*8);c=a&0xffffff
  data=blob[p:p+c];p+=c
  if c==z:out.append(data)
  else:
   out.append(zlib.decompress(data));assert len(out[-1])==z
 assert p<=len(blob)
 return b''.join(out)
def parse(raw):
 assert raw[:8]==b'\x87eC!\0\0\0\3'
 nlang,nstr,nn,ns=struct.unpack_from('>4I',raw,8);q=24+ns+nlang*4;base=q+nlang*(nstr+1)*4
 names={}
 for i in range(nn):
  off,idx=struct.unpack_from('>II',raw,24+8*i);p=24+off;assert p<24+ns and idx<nstr;names[idx]=raw[p:raw.index(b'\0',p,24+ns)].decode('utf8')
 codes=[raw[24+ns+4*i:28+ns+4*i].decode('ascii') for i in range(nlang)];assert codes[0]=='ENGL'
 vals=[];nums=struct.unpack_from(f'>{nlang*(nstr+1)}I',raw,q)
 for j in range(nlang):
  strs=[]
  for off in nums[j*(nstr+1)+1:(j+1)*(nstr+1)]:
   l=u32(raw,base+off);x=raw[base+off+4:base+off+4+l];assert len(x)==l and x.endswith(b'\0');strs.append(x[:-1].decode('utf8'))
  assert nums[j*(nstr+1)]==sum(len(s.encode('utf8'))+1 for s in strs)
  vals.append(strs)
 return raw[:q],codes,names,vals
def make(raw,translated):
 prefix,codes,names,vals=parse(raw);en=translated
 assert len(en)==len(vals[0]);vals[0]=en
 # Preserve grouping and duplication by using content-identical offsets.
 pool=bytearray();mapping={};table=bytearray()
 for ls in vals:
  strings=[s.encode('utf8')+b'\0' for s in ls];table+=struct.pack('>I',sum(map(len,strings)))
  for s in strings:
   if s not in mapping:mapping[s]=len(pool);pool+=struct.pack('>I',len(s))+s
   table+=struct.pack('>I',mapping[s])
 result=prefix+table+pool;assert parse(result)[3]==vals
 return result
def collect():
 texts={};refs=[];fonts={};asset_refs=[]
 for f,rel in pak_paths():
  b,r,rb,rows=header(f);cnt=0
  with f.open('rb') as x:
   for i,(c,k,aid,l,o) in enumerate(rows):
    if k not in (b'STRG',b'FONT'):continue
    x.seek(rb+o);blob=x.read(l);raw=decompress(blob,c)
    if k==b'FONT':
     fonts.setdefault(f'{aid:016x}',set()).add(sha(raw));asset_refs.append([rel,i,f'{aid:016x}',sha(raw)]);continue
    prefix,codes,names,vals=parse(raw)
    keys=[]
    for j,en in enumerate(vals[0]):
     row={code:txt[j] for code,txt in zip(codes,vals)}
     key=sha(json.dumps(row,ensure_ascii=False,sort_keys=True).encode('utf8'))[:24]
     if key not in texts:texts[key]=dict(id=key,context=names.get(j,''),**row,TR='')
     keys.append(key);cnt+=1
    refs.append([rel,i,f'{aid:016x}',sha(raw),keys])
  print(rel,cnt,flush=True)
 return texts,refs,fonts,asset_refs
def export():
 texts,refs,fonts,asset_refs=collect()
 p=GAME/'ceviri';p.mkdir(exist_ok=True)
 fields=['id','context','ENGL','JAPN','GERM','FREN','SPAN','ITAL','UKEN','KORE','NAFR','NASP','TR']
 rows=list(texts.values())
 f=p/'text.csv'
 assert not f.exists(),'already exists'
 with f.open('w',encoding='utf-8-sig',newline='') as h:
  w=csv.DictWriter(h,fields);w.writeheader();w.writerows(rows)
 (p/'source_refs.json').write_text(json.dumps(dict(refs=refs,font_refs=asset_refs),ensure_ascii=False,indent=2),encoding='utf8')
 print('UNIQUE',len(texts),'refs',sum(len(r[4]) for r in refs),'STRG',len(refs),'fonts',fonts,'fontrefs',len(asset_refs))
if __name__=='__main__':export()

