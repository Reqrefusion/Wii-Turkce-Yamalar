#!/usr/bin/env python3
"""Native official multilingual DICT archive; no changes to official Turkish."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/SERP4Q/kaynak/DATA/files/Localize'
NAMES={'ARABIC':'AR','BRAZILIANPORTUGUESE':'PTBR','CZECH':'CS','DANISH':'DA','DUTCH':'NL','ENGLISH_NTSC':'EN_NTSC','ENGLISH_PAL':'EN_PAL','FRENCH_NTSC':'FR_NTSC','FRENCH_PAL':'FR_PAL','GERMAN':'DE','HUNGARIAN':'HU','ITALIAN':'IT','JAPANESE':'JP','KOREAN':'KO','NORWEGIAN':'NO','POLISH':'PL','PORTUGUESE':'PT','RUSSIAN':'RU','SPANISH_NTSC':'ES_NTSC','SPANISH_PAL':'ES_PAL','SWEDISH':'SV','TURKISH':'TR'}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def parse(raw):
 assert raw[:4]==b'DICT'
 n=struct.unpack_from('<I',raw,16)[0];limit=20+12*n;assert limit<len(raw)
 out={};buf=bytearray(len(raw));covered=bytearray(len(raw))
 buf[:limit]=raw[:limit];covered[:limit]=b'\1'*limit
 for i in range(n):
  pos=20+i*12;k,o,m=struct.unpack_from('<III',raw,pos)
  if not(k and o and m==0):continue
  q=pos+4+o+1;assert q>=limit and raw[q-1]==0
  end=raw.index(0,q);val=raw[q:end].decode('utf8');data=val.encode('utf8')+b'\0';assert raw[q:end+1]==data
  assert k not in out
  out[k]=(i,q,val,'TEXT' if val else 'EMPTY',json.dumps(re.findall(r'\[[^\]]*\]|\{[^}]*\}|%[-+0-9.#]*[A-Za-z%]|\r\n|[\r\n\t]',val),ensure_ascii=False))
  buf[q:end+1]=data;covered[q:end+1]=b'\1'*len(data)
 gaps=[]
 for m in re.finditer(b'\0+',bytes(covered)):
  a,b=m.span();gap=raw[a:b];buf[a:b]=gap;gaps.append((a,gap.hex()))
 assert buf==raw
 return out,dict(table_count=n,header_table_hex=raw[:limit].hex(),gaps=gaps,size=len(raw),sha256=sha(raw),text_rows=len(out),nonempty=sum(bool(v[2]) for v in out.values()))
def export():
 expected={x.strip().removeprefix('DATA/files/Localize/') for x in (ROOT.parent/'raporlar/dosya-listeleri/SERP4Q.txt').read_text(encoding='utf8').splitlines() if x.startswith('DATA/files/Localize/') and x.lower().endswith('.dct')}
 actual={p.name for p in SRC.glob('*.dct')};assert expected==actual and len(actual)==24
 banks={};meta=[];aux=[]
 for p in sorted(SRC.glob('*.dct')):
  label=p.stem.removesuffix('_RVL');rows,m=parse(p.read_bytes())
  if label in NAMES:
   lang=NAMES[label];assert len(rows)==7700
   banks[lang]=rows
   meta.append(dict(source_disc='/files/Localize/'+p.name,locale=lang,kind='official_turkish' if lang=='TR' else 'original_locale',**m))
  else:
   assert label in ('READONLYRIGHTS','StringIDs')
   meta.append(dict(source_disc='/files/Localize/'+p.name,locale=label,kind='auxiliary_not_locale',**m))
   aux.extend((label,i,f'{k:08x}',q,v,st,markers) for k,(i,q,v,st,markers) in rows.items())
 assert len(banks)==len(NAMES)==22
 en=banks['EN_PAL'];assert all([(k,v[0]) for k,v in r.items()]==[(k,v[0]) for k,v in en.items()] for r in banks.values())
 header=['NATIVE_INDEX','KEY'];langs=['EN_PAL','EN_NTSC','TR']+sorted(set(banks)-{'EN_PAL','EN_NTSC','TR'})
 for l in langs:header.extend((l,l+'_OFFSET',l+'_STATE',l+'_CONTROLS'))
 rows=[]
 for k,(i,*_) in en.items():
  row=[i,f'{k:08x}']
  for l in langs:
   j,q,val,st,markers=banks[l][k];assert j==i;row.extend((val,q,st,markers))
  rows.append(row)
 print('DIL HATA 0',len(rows),'native keys',len(rows)*len(banks),'physical language values',len(aux),'auxiliary fields; all 24 native DICT byte-exact')
 return {'dil_karsilastirma.csv':csvbytes(header,rows),'dil_karsilastirma_yardimci.csv':csvbytes(['SOURCE_BANK','NATIVE_INDEX','KEY','OFFSET','TEXT','STATE','CONTROLS'],aux),'dil_kaynaklari.json':(json.dumps(dict(game='SERP4Q',official_turkish=True,source_banks=meta),ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
 for name,data in export().items():
  p=ROOT/'ceviri'/name
  if a.check:
   if p.suffix=='.csv':assert list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(data)==json.loads(p.read_bytes())
  else:p.parent.mkdir(exist_ok=True);p.write_bytes(data)
if __name__=='__main__':main()
