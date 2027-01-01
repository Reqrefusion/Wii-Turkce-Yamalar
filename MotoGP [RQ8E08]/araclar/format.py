from pathlib import Path
import struct,collections,csv,re,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
S=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RQ8E08\kaynak')
PREFS=(bytes.fromhex('4d7f3afbb47619ce84560130ffbe6535e886'), bytes.fromhex('4d7f3afbb47619ce8456112dfdbc6b2ae9895c12'))
def archive(b):
 n,o=struct.unpack_from('>II',b,4);end=o;items=[]
 for k in range(n):
  sz=struct.unpack_from('>I',b,o)[0];a=o+4+sz
  pos,l,raw=struct.unpack_from('>III',b,a)
  assert pos>=32 and pos+l<=end and raw==l,(k,pos,l,raw)
  items.append((b[o+4:a],b[a+12:a+21],b[pos:pos+l]))
  o=a+21
 assert o==len(b)
 return items
def endian(d):
 if d[:12]==b'\0'*12 and len(d)>=20:
  return {b'\x80\0':'>',b'\1\0':'<'}.get(d[14:16])
def parse(d):
 end=endian(d);assert end
 n=struct.unpack_from(end+'H',d,12)[0];out=[]
 for j in range(n):
  base=20+j*12;c,key,o=struct.unpack_from(end+'III',d,base);o+=base
  assert o+4*c<=len(d)
  ss=[]
  for h in range(c):
   q=struct.unpack_from(end+'I',d,o+h*4)[0]+base;e=q
   while e+2<=len(d) and d[e:e+2]!=b'\0\0':e+=2
   assert e+2<=len(d)
   ss.append(d[q:e].decode('utf-16-'+('be' if end=='>' else 'le')))
  out.append((key,ss))
 return out
def pack(d,records):
 end=endian(d);out=bytearray(d[:20]);out.extend(b'\0'*(12*len(records)))
 for j,(key,ss) in enumerate(records):
  base=20+j*12;o=len(out)
  struct.pack_into(end+'III',out,base,len(ss),key,o-base)
  out.extend(b'\0'*(4*len(ss)))
  for h,s in enumerate(ss):
   struct.pack_into(end+'I',out,o+h*4,len(out)-base)
   out.extend(s.encode('utf-16-'+('be' if end=='>' else 'le'))+b'\0\0')
  out.extend(b'\0'*(-len(out)%4))
 assert parse(bytes(out))==records
 return bytes(out)
def english(items):
 for i,(name,_,d) in enumerate(items):
  if endian(d) and any(name.startswith(k) for k in PREFS):
   yield i,parse(d)
def controls(s):return re.findall(r'%[-+0# .\d]*[sdifuxXc]|\{[^{}]*\}|<[^<>]*>|\[[^\[\]]*\]|[\r\n\t\\]',s)
def export():
 items=archive((S/'files/MENU.MIX').read_bytes());entries=collections.OrderedDict()
 def gather(banks,known):
  result=collections.OrderedDict()
  for i,records in banks:
   for key,ss in records:
    for h,s in enumerate(ss):
     if s.strip() and s not in known:result.setdefault(s,[]).append((i,key,h))
  return result
 def table(entries,base):
  return [{'id':base+k,'adet':len(ref),'ornek':f'{ref[0][0]}:{ref[0][1]:08x}:{ref[0][2]}','EN':s,'TR':''} for k,(s,ref) in enumerate(entries.items())]
 entries=gather(english(items),set());fallback_entries=gather(fallback(items),set(entries));extra=gather(common_extra(items),set(entries)|set(fallback_entries))
 main=table(entries,0);other=table(fallback_entries,len(main));shared=table(extra,len(main)+len(other));rows=main+shared+other
 out=ROOT/'ceviri';out.mkdir(exist_ok=True)
 with (out/'metin.csv').open('x',encoding='utf-8',newline='') as h:
  w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print('rows',len(rows),'runtime',sum(r['adet'] for r in rows))

def fallback(items):
 # Unlocalized root-level default English banks, identified from native BE / LE pairs.
 for i,(name,_,d) in enumerate(items):
  if (191<=i<=287 or 4415<=i<=4435) and endian(d):
   yield i,parse(d)
def repack(b, replacements):
 items=archive(b);out=bytearray(b[:32]);index=bytearray()
 for i,(name,meta,d) in enumerate(items):
  d=replacements.get(i,d)
  pos=len(out)
  out+=d;out+=b'\0'*(-len(out)%32)
  index+=struct.pack('>I',len(name))+name+struct.pack('>III',pos,len(d),len(d))+meta
 struct.pack_into('>I',out,8,len(out))
 out+=index
 return bytes(out)
def export_fallback():
 # Compatibility entry point: all three source groups now export together.
 export()

# Native English default/shared banks outside the eight localized directories.
# Exact source names, metadata and payload hashes guard the selected 336 members.
COMMON_EXTRA_RANGES=((748,749),(1672,1688),(2149,2542),(3006,3037))
def common_extra(items):
 inventory=json.loads((ROOT/'ceviri/common_extra_sources.json').read_text(encoding='utf-8'))
 assert inventory['ranges']==[list(x) for x in COMMON_EXTRA_RANGES]
 selected={i for i,_ in english(items)}|{i for i,_ in fallback(items)}
 candidates={i for i,(_,_,d) in enumerate(items) if i not in selected and endian(d) and any(a<=i<=b for a,b in COMMON_EXTRA_RANGES)}
 assert len(candidates)==336 and len(inventory['banks'])==336 and candidates=={x['index'] for x in inventory['banks']}
 pairs=collections.defaultdict(collections.Counter);records=[]
 for x in inventory['banks']:
  i=x['index'];name,meta,d=items[i];assert name.hex()==x['name'] and meta.hex()==x['meta'] and hashlib.sha256(d).hexdigest()==x['sha256']
  rr=parse(d);pairs[repr(rr)][endian(d)]+=1;records.append((i,rr))
 assert all(p['>']==p['<'] for p in pairs.values())
 yield from records
if __name__=='__main__':export()
