"""Independent source-only COMMON.PAC locale index, without duplicating canonical source text."""
import argparse,collections,csv,hashlib,io,json,re
from pathlib import Path
from strap_dogrula import lzh,filesystem
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2TP41/kaynak/DATA/files/COMMON.PAC'
PATCH=ROOT/'yama/riivolution/R2TP41/files/COMMON.PAC'
OUT=ROOT/'ceviri/dil_karsilastirma'
NATIVE='/COMMON/sprinter_text.csv'
LANGS=['US_ENG','US_FRA','US_SPA','EU_ENG','EU_FRA','EU_ITA','EU_GER','EU_SPA','EU_NED']
HEAD=['ID',*LANGS]
MARKERS=re.compile(r'%d|XX ?%|#|\r|\n|\t')
RECORD=re.compile(rb'(?m)^"[A-Za-z0-9_]+",')
SHA='a3d5bba8c3266db5653f33538282d31de2481995edc13c2423e9deb52f67ecfe'
TEXT_SHA='e14fe2059c30af40bd8c26b992d2e68d3490949d8451d51d0151e04ec2f9ac0b'
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(raw):
 assert raw[:3]==bytes.fromhex('efbbbf')
 # Native delimiter and record boundaries; ordinary RFC quoting is not assumed.
 content=raw[3:];starts=[m.start()+3 for m in RECORD.finditer(content)]+[len(raw)]
 assert starts[0]==3 and len(starts)==1204
 rows=[]
 for start,end in zip(starts,starts[1:]):
  b=raw[start:end];assert b.startswith(b'"') and b.endswith(b'"\n')
  parts=b[1:-2].split(b'","');assert len(parts)==10
  row=[v.decode('utf8',errors='strict') for v in parts]
  assert b==b'"'+b'","'.join(v.encode('utf8') for v in row)+b'"\n'
  rows.append((start,b,row))
 assert rows[0][2]==HEAD and raw==raw[:3]+b''.join(b for _,b,_ in rows)
 return rows[1:]
def source_inventory(raw):
 fs=filesystem(raw);out=[]
 for path,(offset,length) in fs.items():
  data=raw[offset:offset+length]
  out.append({'member':path,'offset':offset,'bytes':length})
  if data[:4]==bytes.fromhex('55aa382d'):
   out[-1]['children']=[{'member':k,'offset':o,'bytes':n} for k,(o,n) in filesystem(data).items()]
 assert [x['member'] for x in out if x['member'].endswith('.csv')]==[NATIVE]
 assert not any(c['member'].endswith('.csv') for x in out for c in x.get('children',[]))
 return fs,out
def data():
 packed=SOURCE.read_bytes();assert sha(packed)==SHA
 raw,codebook=lzh(packed);fs,inventory=source_inventory(raw);o,n=fs[NATIVE];text=raw[o:o+n];assert sha(text)==TEXT_SHA
 records=parse(text)
 translated=[]
 for f in sorted((ROOT/'ceviri').glob('metin.csv')):
  with f.open(encoding='utf-8-sig',newline='') as s:translated.extend(csv.DictReader(s))
 assert len(translated)==len(records)==1202
 patched,book2=lzh(PATCH.read_bytes());assert packed[4:codebook]==PATCH.read_bytes()[4:book2]
 off,ln=filesystem(patched)[NATIVE];new=parse(patched[off:off+ln])
 occurrences=collections.Counter();stats={k:dict(nonblank=0,equal_eu_english=0,marker_different=0,blank_when_eu_english_nonblank=0) for k in LANGS}
 out=io.StringIO(newline='');w=csv.writer(out,delimiter='\t',lineterminator='\n')
 w.writerow(('ordinal','native_id','id_occurrence','member_offset_bytes','record_length_bytes','record_sha256','blank_locales','marker_signatures_by_locale'))
 for i,((pos,b,fields),r,(_,_,new_fields)) in enumerate(zip(records,translated,new)):
  assert int(r['id'])==i and all(r[k]==v for k,v in zip(HEAD,fields))
  assert new_fields[:4]+new_fields[5:]==fields[:4]+fields[5:] and new_fields[4]==r['TR']
  occurrences[fields[0]]+=1
  values=dict(zip(LANGS,fields[1:]));en=values['EU_ENG'];signatures={k:MARKERS.findall(v) for k,v in values.items()}
  blank=[k for k,v in values.items() if not v.strip()]
  for k,v in values.items():
   s=stats[k];s['nonblank']+=bool(v.strip());s['equal_eu_english']+=v==en
   s['marker_different']+=signatures[k]!=signatures['EU_ENG'];s['blank_when_eu_english_nonblank']+=bool(en.strip()) and not v.strip()
  # Both original marker signatures and natural language differences remain separate.
  w.writerow((i,fields[0],occurrences[fields[0]],pos,len(b),sha(b),','.join(blank),json.dumps(signatures,separators=(',',':'))))
 dup={k:[i for i,(_,_,r) in enumerate(records) if r[0]==k] for k,v in occurrences.items() if v>1}
 assert dup=={'ON000':[349,355]}
 meta={'source_file':'/COMMON.PAC','source_sha256':SHA,'source_bytes':len(packed),'decoded_sha256':sha(raw),'decoded_bytes':len(raw),'native_member':NATIVE,'native_member_offset':o,'native_member_bytes':n,'native_member_sha256':TEXT_SHA,'encoding':'UTF-8 BOM; native ID-record boundary and quoted field separators, not RFC CSV','records':1202,'locale_columns':LANGS,'physical_text_fields':1202*len(LANGS),'duplicate_id_ordinals':dup,'locales':stats,'inventory':inventory,'canonical_source_columns':'ceviri/metin.csv: id is physical ordinal, ID is native identifier; all nine source strings are preserved exactly, so no redundant locale text export','note':'Empty native source cells and mismatched native control markers are evidence only; no inferred/fallback strings. Other graphics, layouts and nontext assets outside this index.'}
 return {'index.tsv':out.getvalue().encode('utf8'),'manifest.json':(json.dumps(meta,ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main():
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 files=data()
 if a.export:
  OUT.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():(OUT/n).write_bytes(b)
 else:
  assert {p.name for p in OUT.iterdir() if p.is_file()}==set(files)
  for n,b in files.items():assert (OUT/n).read_bytes()==b,n
 print('DIL HATA 0 | 1202 native records, 9 locale columns, 10818 physical source cells, duplicate ON000 ordinals 349/355; canonical and on-disk other locales exact')
if __name__=='__main__':main()
