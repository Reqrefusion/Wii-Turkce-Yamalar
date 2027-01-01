#!/usr/bin/env python3
"""Official Cars 2 Wii language dictionaries, source-only (no patch needed)."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,zipfile
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SCYY4Q/kaynak/files/assets/lang/lang.zip'
MAP={'arabic':'AR','brazilianportuguese':'PTBR','czech':'CS','danish':'DA','dutch':'NL','english_ntsc':'EN_NTSC','english_pal':'EN_PAL','finnish':'FI','french_ntsc':'FR_NTSC','french_pal':'FR_PAL','german':'DE','italian':'IT','norwegian':'NO','polish':'PL','russian':'RU','spanish_ntsc':'ES_NTSC','spanish_pal':'ES_PAL','swedish':'SV','turkish':'TR'}
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def native(raw):
 assert raw[:4]==b'DICT'
 n=struct.unpack_from('<I',raw,16)[0];end=20+12*n;assert end<len(raw)
 rebuilt=bytearray(len(raw));covered=bytearray(len(raw));rebuilt[:end]=raw[:end];covered[:end]=b'\1'*end
 rows={}
 for i in range(n):
  p=20+12*i;k,o,m=struct.unpack_from('<III',raw,p)
  if not(k and o and m==0):continue
  q=p+4+o+1;assert q>=end and raw[q-1]==0
  z=raw.index(0,q);text=raw[q:z].decode('utf8');b=text.encode('utf8')+b'\0';assert b==raw[q:z+1] and k not in rows
  rebuilt[q:z+1]=b;covered[q:z+1]=b'\1'*len(b)
  rows[k]=(i,q,text,'TEXT' if text else 'EMPTY',json.dumps(re.findall(r'\[[^\]]*\]|\{[^}]*\}|%[-+0-9.#]*[A-Za-z%]|\r\n|[\r\n\t]',text),ensure_ascii=False))
 gaps=[]
 for m in re.finditer(b'\0+',bytes(covered)):
  a,z=m.span();b=raw[a:z];rebuilt[a:z]=b;gaps.append((a,b.hex()))
 assert rebuilt==raw
 return rows,dict(native_header_table_hex=raw[:end].hex(),gaps=gaps,count=n,size=len(raw),sha256=sha(raw),text_entries=len(rows),nonempty=sum(bool(x[2]) for x in rows.values()))
def export():
 assert './files/assets/lang/lang.zip' in (ROOT.parent/'raporlar/dosya-listeleri/SCYY4Q.txt').read_text(encoding='utf8').splitlines()
 meta=[];out={};aux=[];archive_sha=sha(SOURCE.read_bytes())
 with zipfile.ZipFile(SOURCE) as z:
  for platform,expected in [('rvl',2766),('win32wii',7352)]:
   banks={}
   for name in sorted(x for x in z.namelist() if x.endswith('_'+platform+'.dct')):
    label=name.removesuffix('_'+platform+'.dct');raw=z.read(name);rows,m=native(raw);assert len(rows)==expected
    if label=='stringids':
     aux.extend((platform,i,f'{k:08x}',q,t,st,controls) for k,(i,q,t,st,controls) in rows.items());locale='StringIDs'
    else:locale=MAP[label];banks[locale]=rows
    meta.append(dict(member=name,platform=platform,locale=locale,kind='auxiliary_id' if label=='stringids' else 'official_turkish' if locale=='TR' else 'source_locale',zip_crc=z.getinfo(name).CRC,**m))
   assert set(banks)==set(MAP.values())
   en=banks['EN_PAL'];assert all([(k,v[0]) for k,v in r.items()]==[(k,v[0]) for k,v in en.items()] for r in banks.values())
   langs=['EN_PAL','EN_NTSC','TR']+sorted(set(banks)-{'EN_PAL','EN_NTSC','TR'})
   h=['NATIVE_INDEX','KEY']
   for l in langs:h.extend((l,l+'_OFFSET',l+'_STATE',l+'_CONTROLS'))
   rows=[]
   for k,(i,*_) in en.items():
    row=[i,f'{k:08x}']
    for l in langs:
     j,q,v,st,controls=banks[l][k];assert i==j;row.extend((v,q,st,controls))
    rows.append(row)
   out[f'dil_karsilastirma_{platform}.csv']=csvbytes(h,rows)
   print('DIL HATA 0',platform,len(rows),'native keys',len(rows)*len(banks),'physical source values')
 assert len(meta)==40 and len(aux)==10118
 out['dil_karsilastirma_yardimci.csv']=csvbytes(['PLATFORM','NATIVE_INDEX','KEY','OFFSET','TEXT','STATE','CONTROLS'],aux)
 out['dil_kaynaklari.json']=(json.dumps(dict(game='SCYY4Q',source='/files/assets/lang/lang.zip',archive_sha256=archive_sha,official_turkish=True,source_members=meta),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for name,data in export().items():
  dest=ROOT/'ceviri'/name
  if a.check:
   if dest.suffix=='.csv':assert list(csv.reader(io.StringIO(dest.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(dest.read_bytes())==json.loads(data)
  else:dest.parent.mkdir(exist_ok=True);dest.write_bytes(data)
if __name__=='__main__':main()
