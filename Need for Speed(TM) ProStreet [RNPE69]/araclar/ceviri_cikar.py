"""Extract ProStreet language chunks from a user-supplied ZDIR + 01CARS.BIN."""
import pathlib, csv, struct, hashlib, argparse, re
B=pathlib.Path(__file__).resolve().parents[1]
DEFAULT=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RNPE69\kaynak\DATA\files\NFS')
if not DEFAULT.is_dir():DEFAULT=DEFAULT.parent.parent.parent/"files/NFS"
LANGS={'EN':'ENGLISH','FR':'FRENCH','DE':'GERMAN','ES':'SPANISH','IT':'ITALIAN'}
SECTIONS=('GLOBAL','FRONTEND','INGAME')
def b_hash(s):
 h=0xffffffff
 for v in s.upper().encode('ascii'):h=(h*33+v)&0xffffffff
 return h
def zdir(path):
 b=(path/'ZDIR.BIN').read_bytes()
 assert hashlib.sha256(b).hexdigest()=='7984b6ef07830a8a54f16e9b222bb1b3cb10bc0f5ebf83284f172c3161a4d51c'
 rr=list(struct.iter_unpack('<6I',b))
 assert len(rr)==1636
 for h in [b_hash('LANGUAGES\\'+code+'_'+sec+'.BIN') for code in LANGS.values() for sec in SECTIONS]: assert sum(r[0]==h for r in rr)==1
 return {r[0]:r for r in rr}
def res(path,idx,name):
 row=idx[b_hash(name)];assert row[1]==1
 with (path/'01CARS.BIN').open('rb') as f:
  f.seek(row[2]*2048);data=f.read(row[4]);assert len(data)==row[4]
 return data
def chunk(b):
 o=0
 while o<len(b):
  tag,n=struct.unpack_from('<2I',b,o);assert o+n+8<=len(b)
  yield tag,b[o+8:o+8+n]
  o+=8+n
def strings(q):
 n,t,s=struct.unpack_from('<3I',q)
 assert t==28 and s==t+n*8 and s<=len(q)
 label=q[12:t].split(b'\0')[0].decode('ascii')
 rows=[]
 for h,o in struct.iter_unpack('<2I',q[t:s]):
  start=s+o;assert start<len(q)
  rows.append((h,q[start:q.index(0,start)]))
 assert len({h for h,_ in rows})==n
 return label,rows
def histograms(path):
 idx=zdir(path);out={}
 for lang,code in LANGS.items():
  data=res(path,idx,'LANGUAGES\\'+code+'_GLOBAL.BIN')
  q=next(q for t,q in chunk(data) if t==0x39001)
  n=struct.unpack_from('<I',q)[0]
  assert 256<=n<=3072 and len(q)==6148
  out[lang]=list(struct.unpack_from('<3072H',q,4))[:n]
 return out
def decode(raw,hist):
 out=[];i=0
 while i<len(raw):
  b=raw[i];i+=1
  if b<128:out.append(chr(b));continue
  cp=hist[b]
  if 0<cp<128:
   if i>=len(raw) or raw[i]<128:
    out.append('_');continue
   idx=cp*128+raw[i]-128;i+=1
   assert idx<len(hist),(idx,len(hist))
   cp=hist[idx] or 95
  elif cp==0:cp=b
  out.append(chr(cp))
 return ''.join(out)
def legacy_decode(raw):
 return ''.join(bytes([v]).decode('cp1252',errors='replace') if v not in (0x81,0x8d,0x8f,0x90,0x9d) else chr(v) for v in raw)
def refresh(path):
 import io
 hh=histograms(path);updated=0
 for label,rows in tables(path).items():
  p=B/'ceviri'/f'{label.lower()}.csv';raw=p.read_bytes()
  rr=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline='')))
  assert len(rr)==len(rows)
  modified=False
  for r,(k,source,other) in zip(rr,rows):
   assert int(r['anahtar'],16)==k and r['raw_hex']==source.hex()
   before=r['EN'];new=decode(source,hh['EN'])
   assert before in (legacy_decode(source),new)
   for lang,value in other.items():
    val=decode(value,hh[lang])
    assert r[lang] in (legacy_decode(value),val)
    if r[lang]!=val:r[lang]=val;modified=True
   if before!=new:
    if r['TR']==before:r['TR']=new
    r['EN']=new;modified=True;updated+=1
  if modified:
   buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(rr[0]),lineterminator='\r\n');w.writeheader();w.writerows(rr)
   data=buf.getvalue().encode('utf-8-sig');assert p.read_bytes()==raw;p.write_bytes(data)
 print(updated,'English displays refreshed; raw hex, hash and order intact')
def tables(path):
 idx=zdir(path);result={}
 for sec in SECTIONS:
  langs={}
  for lang,code in LANGS.items():
   b=res(path,idx,'LANGUAGES\\'+code+'_'+sec+'.BIN')
   langs[lang]={label:rows for label,rows in (strings(q) for tag,q in chunk(b) if tag==0x39000)}
  for label,rows in langs['EN'].items():
   other={lang:dict(langs[lang].get(label,[])) for lang in LANGS if lang!='EN'}
   result[label]=[(h,raw,{lang:other[lang].get(h,b'') for lang in other}) for h,raw in rows]
 return result
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=pathlib.Path,default=DEFAULT);a.add_argument('--refresh-display',action='store_true');args=a.parse_args()
 if args.refresh_display:return refresh(args.source)
 hh=histograms(args.source)
 dest=B/'ceviri';dest.mkdir(exist_ok=True)
 total=keep=0
 for label,rows in tables(a.parse_args().source).items():
  p=dest/f'{label.lower()}.csv';assert not p.exists()
  with p.open('x',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(['anahtar','EN','FR','DE','ES','IT','raw_hex','scope','TR'])
   for h,raw,other in rows:
    en=decode(raw,hh['EN']);al=[decode(other[x],hh[x]) for x in ('FR','DE','ES','IT')]
    # Preserve shared invariant resource names/values, legal notices, glyph test sequences, and empty/control-only strings.
    original=(all(v==en for v in al) or not re.search(r'[A-Za-z]',en) or en.startswith('Copyright ') or en.startswith('á à â ä') or any(0x80<=v<=0x9f for v in raw))
    w.writerow([f'{h:08x}',en,*al,raw.hex(),'original' if original else 'TR',en if original else ''])
    total+=1;keep+=original
 print(total,'records',keep,'invariant/non-text preserved',total-keep,'open')
if __name__=='__main__':main()
