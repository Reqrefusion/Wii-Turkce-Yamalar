"""RD2X41 native ABE v4, localized type-4 tables, and MAGMA UI records."""
from pathlib import Path
from dataclasses import dataclass
import struct, mmap, lzo, re, collections, csv, hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RD2X41/kaynak/DATA/files/RS2.bbf'
SOURCE_SIZE=792416203
SOURCE_SHA='9c62ff564e3e256e28eb28eb3ebde3f8380a12c1184f68bbe26aeb1f08c3088e'
DIRECTORY_START=5336
DIRECTORY_COUNT=9197
DIRECTORY_END=DIRECTORY_START+200*DIRECTORY_COUNT
CHUNK=262140
EN=(15,124,200,320,483,679,761,878,966,1109,1231,1328,1544,1646,1837,1940,2092,2116)
UI=(4,1368,1744,1893,1899,2098,2104,2110)
LANGS=((-4,'NL'),(-3,'ES'),(-2,'IT'),(-1,'DE'),(0,'EN'),(1,'FR'))
CODES=re.compile(r'\[[^\]\r\n]*\]|[\r\n\x0b¬®¢±¼§ª³¶º°]')
@dataclass(frozen=True)
class Entry:
    index:int
    size:int
    id:int
    offset:int
    flags:int
    expanded:int
def entry(data,index):
    assert 0<=index<DIRECTORY_COUNT
    off=DIRECTORY_START+200*index+100
    size,_,_,key,zero,p,flags,expanded=struct.unpack_from('<8I',data,off)
    assert zero==0 and p+size<=len(data)
    return Entry(index,size,key,p,flags,expanded)
def decode(data,e):
    raw=bytes(data[e.offset:e.offset+e.size])
    compressed,expanded,zero,kind=struct.unpack_from('<4I',raw)
    assert kind==4 and expanded==e.expanded and zero==0
    assert e.size==max(164,expanded+64)
    count=struct.unpack_from('<I',raw,32)[0]
    lengths=struct.unpack_from('<'+'I'*count,raw,36)
    assert compressed==4+4*count+sum(lengths)
    pos=36+4*count
    chunks=[]
    for n in lengths:
        assert pos+n<=len(raw)
        chunks.append(lzo.decompress(raw[pos:pos+n],False,expanded))
        pos+=n
    v=b''.join(chunks)
    assert len(v)==expanded and all(len(c)==CHUNK for c in chunks[:-1]) and 0<len(chunks[-1])<=CHUNK
    return v
def read_entry(index):
    with SOURCE.open('rb') as h,mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as b: return decode(b,entry(b,index))
def encode(oldraw,v):
    chunks=[lzo.compress(v[q:q+CHUNK],9,False) for q in range(0,len(v),CHUNK)]
    assert chunks
    n=len(chunks);lengths=[len(c) for c in chunks]
    # Preserve original opaque header bytes, including final reserved byte.
    head=bytearray(oldraw[:32])
    struct.pack_into('<II',head,0,4+4*n+sum(lengths),len(v))
    raw=bytes(head)+struct.pack('<I'+'I'*n,n,*lengths)+b''.join(chunks)
    capacity=max(164,len(v)+64)
    assert len(raw)<capacity
    return raw+b'\0'*(capacity-len(raw)-1)+oldraw[-1:]
def scan(v):
 out=[]
 for m in re.finditer(rb'\x04\x00\x00\x00',v):
  p=m.start()-12
  if p<4 or p%2 or p+20>len(v):continue
  sid,x,y,k,n=struct.unpack_from('<5I',v,p)
  if not 0<n<10000 or y!=x+8*n-4 or p+x+8>len(v):continue
  q=p+20+n*28
  if q+4>p+x+8:continue
  m=struct.unpack_from('<I',v,q)[0]
  if q+4+2*m!=p+x+8:continue
  try:pool=v[q+4:q+4+2*m].decode('utf-16le')
  except UnicodeDecodeError:continue
  rs=[]
  for j in range(n):
   key,off=struct.unpack_from('<2I',v,p+20+j*28)
   if off>=len(pool) or (off and pool[off-1]!='\0'): break
   end=pool.find('\0',off)
   if end<0:break
   rs.append((key,off,pool[off:end]))
  if len(rs)==n:out.append((p,sid,rs))
 return out

def mags(v,end='le'):
 out=[]
 for m in re.finditer(b'(?=\x00\x00)',v):
  pos=m.start()-2 if end=='le' else m.start()
  if pos<0 or pos+4>len(v):continue
  n=struct.unpack_from('<I' if end=='le' else '>I',v,pos)[0]
  if not 1<=n<=2000 or pos+4+2*n>len(v):continue
  try:t=v[pos+4:pos+4+2*n].decode('utf-16'+end)
  except UnicodeDecodeError:continue
  if not all(0x20<=ord(ch)<=0x17f or ch in '\r\n\t\x0b\u2018\u2019\u201c\u201d\u2026\u2013\u2014\u2022' for ch in t):continue
  if not any(ch.isalpha() or ch in '¢®§¬¼±' for ch in t):continue
  if n==1 and t.isalpha():continue
  out.append((pos,n,t,v[pos-12:pos].hex(),v[pos+4+2*n:pos+4+2*n+8].hex()))
 return out

def ui(v,end):
 a=[]
 for p,n,t,pre,post in mags(v,end):
  bef=bytes.fromhex(pre);aft=bytes.fromhex(post)
  if bef[-1:]!=b'\0':continue
  button=aft[:3] in (b'\x00\x01\x96',b'\x00\x01\x97')
  field=(bef[:3] in (b'\xff'*3,b'\0'*3) and all(x<=4 for x in aft[:8]))
  if not(button or field):continue
  if any(ord(c)>127 and c not in '¬®¢±¼§ª³¶º°éèäöüàâîôçÉÈÄÖÜÀÂÎÔÇñÑùûÚÙÛ“”‘’…–—' for c in t):continue
  a.append((p,n,t))
 return a

def all_source(data):
    vals={}
    occ=0
    for i in EN:
        dd={}
        for j,lang in LANGS:
            v=decode(data,entry(data,i+j))
            dd[lang]={key:t for _,_,rs in scan(v) for key,off,t in rs}
        occ+=len(dd['EN'])
        for key,t in dd['EN'].items():
            if key not in vals:
                vals[key]={'key':f'{key:08X}','EN':t,'FR':'','DE':'','IT':'','ES':'','NL':'','TR':t if not any(ch.isalpha() for ch in t) else ''}
            assert vals[key]['EN']==t
            for lang in ('FR','DE','IT','ES','NL'):
                val=dd[lang].get(key,'')
                if val:
                    assert not vals[key][lang] or vals[key][lang]==val
                    vals[key][lang]=val
    assert len(vals)==1491 and occ==1995
    return vals
def all_ui(data):
    vals={}
    for i in UI:
        for pos,n,t in ui(decode(data,entry(data,i)),'le' if i==4 else 'be'):
            vals.setdefault(t,[]).append((i,pos))
    assert len(vals)==332 and sum(map(len,vals.values()))==606
    return vals
def load_tr(data):
    source=all_source(data)
    got={}
    for f in [ROOT/'ceviri/metin.csv']:
        for row in csv.DictReader(f.open(encoding='utf-8-sig',newline='')):
            key=int(row['key'],16)
            assert key not in got and key in source
            assert all(row[k]==source[key][k] for k in source[key] if k!='TR')
            assert row['TR'] and CODES.findall(row['TR'])==CODES.findall(row['EN']),(f.name,row)
            if source[key]['TR']:assert row['TR']==source[key]['TR']
            got[key]=row['TR']
    assert set(got)==set(source)
    return got
def load_ui(data):
    source=all_ui(data)
    got={}
    rows=list(csv.DictReader((ROOT/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==len(source)
    for k,((text,loc),row) in enumerate(zip(source.items(),rows)):
        assert row['key']==f'{k:04d}' and row['EN']==text and row['locations']==' '.join(f'{i}:{pos:X}' for i,pos in loc)
        assert row['TR'] and CODES.findall(row['TR'])==CODES.findall(text)
        got[text]=row['TR']
    return got
def patch_text(v,tr):
    """Rebuild all native keyed UTF16LE pools; preserve each record's 20 opaque bytes and every nontext byte."""
    blocks=scan(v);assert blocks
    patches=[]
    for p,sid,rs in blocks:
        _,x,y,k,n=struct.unpack_from('<5I',v,p)
        q=p+20+n*28
        total=struct.unpack_from('<I',v,q)[0]
        spans=sorted(set((off,off+len(t.encode('utf-16le'))//2+1) for _,off,t in rs))
        assert spans[0][0]==0 and spans[-1][1]==total and all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
        pool=bytearray();new_offsets={}
        # Multiple record keys may share the same source string. If translations differ, retain independent new values.
        body=bytearray(v[p:q])
        for j,(key,off,text) in enumerate(rs):
            t=tr[key];k=(off,t)
            if k not in new_offsets:
                new_offsets[k]=len(pool)//2
                pool+=t.encode('utf-16le')+b'\0\0'
            struct.pack_into('<I',body,20+28*j+4,new_offsets[k])
        new_x=16+28*n+len(pool)
        struct.pack_into('<II',body,4,new_x,new_x+8*n-4)
        body+=struct.pack('<I',len(pool)//2)+pool
        assert len(body)==new_x+8
        patches.append((p,p+x+8,bytes(body)))
    out=bytearray(v)
    for p,q,new in reversed(patches):out[p:q]=new
    # Native top aggregate size: normally total - 12, but table-only groups use total - 4. Retain original bias.
    delta=len(out)-len(v)
    old_total=struct.unpack_from('<I',v)[0]
    struct.pack_into('<I',out,0,old_total+delta)
    return bytes(out)
def patch_ui(v,index,tr):
    end='le' if index==4 else 'be'
    endian='<' if end=='le' else '>'
    rows=ui(v,end)
    assert rows
    # 2110 has two preceding font subresources, followed by MAGMA; locate true containing asset header.
    starts=[m.start()-12 for m in re.finditer(b'MAGMA',v) if m.start()>=12 and m.start()-4+struct.unpack_from('<I',v,m.start()-8)[0]==len(v)]
    assert len(starts)==1
    start=starts[0]
    assert v[start+12:start+17]==b'MAGMA'
    n1,n2=struct.unpack_from('<II',v,start+4)
    assert start+n1+8==len(v) and n2==n1-4
    out=bytearray(v)
    last=len(v)
    for p,n,t in reversed(rows):
        assert start+12<=p and p+4+2*n<=last
        s=tr[t];raw=s.encode('utf-16'+end)
        assert v[p+4:p+4+2*n].decode('utf-16'+end)==t
        out[p:p+4+2*n]=struct.pack(endian+'I',len(raw)//2)+raw
        last=p
    delta=len(out)-len(v)
    struct.pack_into('<II',out,start+4,n1+delta,n2+delta)
    return bytes(out)
