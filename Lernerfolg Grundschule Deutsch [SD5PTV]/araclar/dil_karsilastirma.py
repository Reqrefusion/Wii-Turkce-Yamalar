"""Original official-Turkish school source language tables; no patch creation."""
import argparse,collections,csv,hashlib,io,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ID=ROOT.name[-7:-1];assert ID in ('SD5PTV','SD6PTV','SD7PTV')
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii'/ID/'kaynak/DATA'
LANGS=('deu','eng','fra','ita','spa','tur')
def sha(b):return hashlib.sha256(b).hexdigest()
def csv_bytes(rows):
 s=io.StringIO(newline='');w=csv.writer(s,lineterminator='\n');w.writerows(rows);return s.getvalue().encode('utf8')
def paths():
 fst=(ROOT.parent/'raporlar/dosya-listeleri'/f'{ID}.txt').read_text(encoding='utf8').splitlines()
 accepted=[x.removeprefix('DATA/') for x in fst if re.fullmatch(r'DATA/files/(?:global/strings/strings_(?:deu|eng|fra|ita|spa|tur)\.txt|(?:Test|Task)[^/]+/strings_(?:deu|eng|fra|ita|spa|tur)\.csv)',x)]
 official=[x for x in fst if x in {'DATA/files/global/strings/copyright_tur.txt','DATA/files/language/images/btn_flag_tu.img','DATA/files/language/images/btn_flag_tu_down.img','DATA/files/language/images/btn_flag_tu_over.img'}]
 assert len(official)==4
 return sorted(accepted),sorted(official)
def extract():
 ps,_=paths();image=Path('E:/wbfs')/ROOT.name/(ID+'.wbfs');assert image.is_file()
 for i in range(0,len(ps),100):
  args=[str(ROOT.parent/'araclar/wit/wit.exe'),'extract',str(image),'--psel','DATA','--dest',str(TEMP),'--overwrite']
  for p in ps[i:i+100]:args+=['--files','+/'+p]
  subprocess.run(args,check=True)
 assert all((TEMP/p).is_file() for p in ps)
def native(p):
 b=(TEMP/p).read_bytes();assert b.startswith(b'\xff\xfe');t=b[2:].decode('utf-16-le');assert t.encode('utf-16-le')==b[2:]
 rows=[];off=2;rebuild=bytearray(b[:2])
 for i,line in enumerate(t.splitlines(keepends=True)):
  rb=line.encode('utf-16-le');assert b[off:off+len(rb)]==rb;rebuild.extend(rb)
  eol='CRLF' if line.endswith('\r\n') else 'LF' if line.endswith('\n') else 'CR' if line.endswith('\r') else 'NONE'
  s=line[:-2] if eol=='CRLF' else line[:-1] if eol in ('CR','LF') else line
  rows.append((i,off,s,eol,rb.hex()));off+=len(rb)
 assert bytes(rebuild)==b and off==len(b)
 return rows,dict(size=len(b),sha256=sha(b),encoding='UTF-16LE',bom=b[:2].hex(),lines=len(rows),eol=dict(collections.Counter(x[3] for x in rows)))
def parse_ex(s):
 # Source uses literal backslash-escaped semicolons in text; malformed metadata is opaque.
 parts=re.split(r'(?<!\\);',s)
 if len(parts) not in (2,3):return None,None
 return parts[0],tuple(parts[1:])
def build():
 ps,official=paths();meta={};globalbanks={};exercise=collections.defaultdict(dict)
 physical=[('path','language','native_line','byte_offset','line_ending','raw_utf16le_hex','key_or_metadata','source_value','record_type')]
 for p in ps:
  rows,m=native(p);meta[p]=m;lng=Path(p).stem.removeprefix('strings_')
  if p.endswith('.txt'):
   bank={}
   for i,off,s,eol,raw in rows:
    k,v=s.split(';',1);assert k and k not in bank
    bank[k]=v;physical.append((p,lng,i,off,eol,raw,k,v,'global_key'))
   globalbanks[lng]=bank
  else:
   ex=[]
   for i,off,s,eol,raw in rows:
    v,k=parse_ex(s);ex.append((i,v,k))
    physical.append((p,lng,i,off,eol,raw,'' if k is None else json.dumps(k,ensure_ascii=False),'' if v is None else v,'opaque_malformed' if k is None else 'exercise_metadata'))
   exercise[str(Path(p).parent.as_posix())][lng]=ex
 assert set(globalbanks)==set(LANGS)
 allkeys=sorted(set().union(*(set(b) for b in globalbanks.values())))
 assert all(set(b)==set(allkeys) for b in globalbanks.values())
 assert all(globalbanks[l]['FLAG_TU']=='Türkçe' for l in LANGS)
 glob=[('key',*LANGS)]+[(k,*(globalbanks[l][k] for l in LANGS)) for k in allkeys]
 exrows=[('bank','source_language','native_line','source_value','native_metadata','reference_language','reference_native_line','status')]
 counts=collections.Counter();bankinfo={}
 for bank,ls in sorted(exercise.items()):
  ref='eng' if 'eng' in ls else 'deu';assert ref in ls
  bankinfo[bank]=dict(languages=list(ls),reference=ref,missing_languages=[l for l in LANGS if l not in ls])
  def keyed(rs):
   d=collections.defaultdict(list)
   for i,v,k in rs:
    if k and any(k):d[k].append(i)
   return d
  refs=keyed(ls[ref])
  for l,rs in ls.items():
   local=keyed(rs)
   for i,v,k in rs:
    ri=''
    if k is None:status='source_only_malformed'
    elif not any(k):status='source_only_no_metadata'
    elif len(local[k])!=1 or len(refs.get(k,[]))>1:status='source_only_ambiguous_metadata'
    elif not refs.get(k):status='source_only_missing_reference_key'
    else:ri=refs[k][0];status='native_unique_metadata'
    exrows.append((bank,l,i,'' if v is None else v,'' if k is None else json.dumps(k,ensure_ascii=False),ref,ri,status));counts[status]+=1
 out={'dil_karsilastirma.csv':csv_bytes(glob),'dil_kaynak_satirlari.csv':csv_bytes(physical)}
 if exercise:out['dil_alistirma_karsilastirma.csv']=csv_bytes(exrows)
 m=dict(game_id=ID,official_turkish=dict(global_key='FLAG_TU;Türkçe',fst_proof=official),source_files=meta,global_keys=len(allkeys),global_records=len(allkeys)*len(LANGS),exercise_banks=bankinfo,exercise_records=len(exrows)-1,exercise_alignment=dict(counts),physical_records=len(physical)-1,output_sha256={k:sha(v) for k,v in out.items()})
 out['dil_kaynaklari.json']=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf8')
 return out,m
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--extract',action='store_true');m=ap.add_mutually_exclusive_group();m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.extract:extract()
 if not(a.export or a.check):return
 out,m=build();d=ROOT/'ceviri'
 if a.export:d.mkdir(exist_ok=True)
 for k,v in out.items():
  p=d/k
  if a.export:p.write_bytes(v)
  else:assert p.read_bytes()==v,k
 # Independent exact source-line reconstruction from physical CSV with per-file BOM.
 with (d/'dil_kaynak_satirlari.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
 by=collections.defaultdict(list)
 for r in rows:by[r['path']].append(r)
 for p,rs in by.items():
  md=m['source_files'][p];bb=bytearray.fromhex(md['bom'])
  for i,r in enumerate(rs):
   assert int(r['native_line'])==i and len(bb)==int(r['byte_offset']);bb.extend(bytes.fromhex(r['raw_utf16le_hex']))
  assert sha(bb)==md['sha256'] and bytes(bb)==(TEMP/p).read_bytes()
 assert not (ROOT/'yama').exists(),'official source requires no patch'
 print(ID,'DIL HATA 0',len(m['source_files']),'files',m['global_records'],'global',m['exercise_records'],'exercise',m['exercise_alignment'])
if __name__=='__main__':main()
