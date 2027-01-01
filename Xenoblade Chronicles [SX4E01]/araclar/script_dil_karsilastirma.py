"""SX4E01 actual SB script locale pools; no patch or canonical modification."""
import argparse,collections,csv,hashlib,io,json,struct
from pathlib import Path
import script_codec as codec
ROOT=Path(__file__).resolve().parents[1]
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SX4E01'
LANGS=('en','de','fr','it','sp','jp')
FIELDS=('block','sector','index','pool_begin','pool_end','raw_length','encoding','source_text','raw_hex','en_block','en_index','canonical_en_id','match')
def digest(d):return hashlib.sha256(d).hexdigest()
def source(lang):
 return TEMP/('kaynak' if lang=='en' else 'locale_script')/'files/script'/lang/'script.pkb'
def read(lang):
 d=source(lang).read_bytes();blocks=[];meta=[]
 for bi,x,e,a,end,p,entries in codec.blocks(d):
  offs=struct.unpack_from('>13I',d,x+8);z=x+offs[4]
  h,n,w=struct.unpack_from('>III',d,z)
  structural=d[x+offs[0]:x+offs[4]]
  key=digest(structural)
  # Native ROL2 plaintext pool can be exactly reassembled from raw records and slot bounds.
  recovered=bytearray(len(p))
  for start,lim,raw in entries:
   recovered[start:start+len(raw)]=raw
   assert lim-start>len(raw)
  assert bytes(recovered)==p and codec.rotate(recovered,True)==d[a:end]
  m=dict(block=bi,sector=x//2048,sector_end=e//2048,section_offsets=offs,
         pool_start=a-x,pool_end=end-x,offset_width=w,count=n,key=key,
         nonpool_section_sha256=[digest(d[x+o:x+q]) for o,q in zip(offs,offs[1:]) if o!=offs[4]],
         pool_sha256=digest(p),encoded_pool_sha256=digest(d[a:end]))
  blocks.append((m,entries));meta.append(m)
 return blocks,dict(source='script/'+lang+'/script.pkb',size=len(d),sha256=digest(d),blocks=meta)
def decode(raw):
 try:return raw.decode('utf8'),'utf8',''
 except UnicodeDecodeError:return '','opaque',raw.hex()
def sig(s):
 try:return codec.signature(s)
 except AssertionError:return None
def write_csv(rows):
 z=io.StringIO(newline='');w=csv.writer(z,lineterminator='\n');w.writerow(FIELDS);w.writerows(rows)
 return z.getvalue().encode('utf8')
def build():
 en,em=read('en')
 en_keys=collections.Counter(m['key'] for m,_ in en)
 en_map={m['key']:(m,entries) for m,entries in en if en_keys[m['key']]==1}
 canon={}
 for i,r in enumerate(codec.source_rows()):
  assert r['id']==i;canon[r['EN']]=i
 result={};manifest=dict(version=1,alignment='Unique exact SHA256 native SB sections 0..3, equal entry count and physical index; differing text must have equal parsed control signature. Invalid UTF8 is opaque raw. No ordinal block guesses, no forced differing count/control alignment.',languages={})
 for lang in LANGS:
  blocks,m=(en,em) if lang=='en' else read(lang)
  keys=collections.Counter(x['key'] for x,_ in blocks)
  rows=[];counts=collections.Counter();matched=set()
  for b,entries in blocks:
   native=en_map.get(b['key']) if keys[b['key']]==1 else None
   for i,(start,lim,raw) in enumerate(entries):
    txt,enc,hexraw=decode(raw);eb=ei=cid=''
    if lang=='en':
     eb=b['block'];ei=i;match='english_source'
     if enc=='utf8':cid=canon.get(txt,'')
    elif native is None:match='source_only_block'
    elif len(native[1])!=len(entries):match='source_only_count'
    else:
     ref=native[1][i][2];rt,re,rh=decode(ref)
     if raw==ref:match='native_exact'
     elif enc=='utf8' and re=='utf8' and sig(txt) is not None and sig(txt)==sig(rt):match='native_controls'
     else:match='source_only_controls_or_encoding'
     if match.startswith('native_'):
      eb=native[0]['block'];ei=i;cid=canon.get(rt,'') if re=='utf8' else ''
      assert (eb,ei) not in matched;matched.add((eb,ei))
    assert (txt.encode('utf8') if enc=='utf8' else bytes.fromhex(hexraw))==raw
    rows.append((b['block'],b['sector'],i,start,lim,len(raw),enc,txt,hexraw,eb,ei,cid,match))
    counts[match]+=1
    if enc=='opaque':counts['opaque']+=1
    if cid!='':counts['canonical_physical']+=1
   # Block metadata preserves source-native origin even when alignment is impossible.
  m['counts']=dict(counts);m['records']=len(rows)
  if lang!='en':m['unmatched_english_records']=sum(len(e) for _,e in en)-len(matched)
  name=f'dil_script_{lang}.csv';data=write_csv(rows)
  m['csv_sha256']=digest(data);manifest['languages'][lang]=m
  result[name]=data
  print(lang,'blocks',len(blocks),'records',len(rows),'counts',dict(counts))
 result['dil_script_kaynaklari.json']=(json.dumps(manifest,ensure_ascii=False,indent=1)+'\n').encode('utf8')
 return result
def main():
 ap=argparse.ArgumentParser();mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--export',action='store_true');mode.add_argument('--check',action='store_true');args=ap.parse_args()
 for name,d in build().items():
  p=ROOT/'ceviri'/name
  if args.export:p.write_bytes(d)
  else:assert p.read_bytes()==d,name
 print('SCRIPT DIL HATA 0')
if __name__=='__main__':main()
