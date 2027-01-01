#!/usr/bin/env python3
"""Physical source LOCL archive, including original pointer aliases and byte gaps."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
import dogrula as native
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def export():
 lines=(ROOT.parent/'raporlar/dosya-listeleri/RM2E69.txt').read_text(encoding='utf8').splitlines()
 actual={x.removeprefix('DATA/files/') for x in lines if x.startswith('DATA/files/') and x.endswith('.loc')}
 assert actual==set(native.PATHS)
 canonical={r['EN']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/loc.csv').open(encoding='utf-8-sig',newline=''))}
 rows=[];manifest=[];keys=set()
 for rel in native.PATHS:
  raw=(native.SOURCE/rel).read_bytes();texts=native.parse_loc(raw)
  n=len(texts);table=0x24+4*n;offsets=struct.unpack_from('<'+str(n)+'I',raw,0x24)
  record_spans={};aliases={}
  for i,(o,txt) in enumerate(zip(offsets,texts)):
   a=0x14+o;b=txt.encode('utf-16le')+b'\0\0';assert raw[a:a+len(b)]==b
   record_spans[a]=b;aliases.setdefault(a,i);keys.add(txt);assert txt in canonical
   rows.append((rel,i,o,a,len(b),aliases[a],txt,canonical[txt],b.hex(),json.dumps(re.findall(r'\[[^\]]*\]|\{[^}]*\}|%[-+0-9.#]*[A-Za-z%]|\r\n|[\r\n\t]',txt),ensure_ascii=False)))
  out=bytearray(raw[:table]);gaps=[];cursor=table
  for a,b in sorted(record_spans.items()):
   assert cursor<=a
   gap=raw[cursor:a];gaps.append((cursor,gap.hex()));out+=gap+b;cursor=a+len(b)
  out+=raw[cursor:];gaps.append((cursor,raw[cursor:].hex()));assert out==raw
  manifest.append(dict(disc='/files/'+rel,sha256=sha(raw),file_size=len(raw),record_count=n,header_table_hex=raw[:table].hex(),gaps=gaps))
 assert len(rows)==3207 and len(keys)==2692
 print('DIL HATA 0: 3 genuine eng_us LOCL sources, 3207 physical rows, 2692 unique; full files roundtrip; no other locale asserted')
 return {'dil_karsilastirma_fiziksel.csv':csvbytes(['FILE','ORDINAL','NATIVE_OFFSET','ABSOLUTE_OFFSET','SIZE_WITH_NUL','ALIAS_FIRST_ORDINAL','EN','TR','RAW_UTF16LE','CONTROLS'],rows),'dil_kaynaklari.json':(json.dumps(dict(game='RM2E69',locale='eng_us',sources=manifest),indent=2)+'\n').encode('utf8')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
 for name,data in export().items():
  p=ROOT/'ceviri'/name
  if a.check:
   if p.suffix=='.csv':assert list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(p.read_bytes())==json.loads(data)
  else:p.write_bytes(data)
if __name__=='__main__':main()
