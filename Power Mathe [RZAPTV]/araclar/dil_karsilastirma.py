#!/usr/bin/env python3
"""Archive six actual original XML source languages including official Turkish."""
from pathlib import Path
import argparse,csv,hashlib,io,json,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/RZAPTV/locale_source'
LANGS=('EN','DE','ES','FR','IT','TR')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(header,rows):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(header);w.writerows(rows);return b.getvalue().encode('utf8')
def export():
 expected={x.strip().removeprefix('DATA/') for x in (ROOT.parent/'raporlar/dosya-listeleri/RZAPTV.txt').read_text(encoding='utf8').splitlines() if x.startswith('DATA/files/plm/language/') and '/XMLData/' in x and x.endswith('.xml')}
 actual={f.relative_to(S).as_posix() for f in (S/'files/plm/language').rglob('*.xml')}
 assert actual==expected and len(actual)==33
 by={};phys=[];rawrows=[];manifest=[]
 for path in sorted(actual):
  p=S/path;b=p.read_bytes();r=ET.fromstring(b);lang=path.split('/')[3].upper();name=p.name
  assert r.tag=='localization' and lang in LANGS
  entries={}
  for i,e in enumerate(r.findall('entry')):
   k=e.findtext('key');assert k is not None and k not in entries
   value=e.findtext('value');state='EMPTY' if value is None or value=='' else 'TEXT'
   comment=e.findtext('comment') or '';speaker=e.findtext('speaker') or ''
   entries[k]=(value or '',state,comment,speaker,str(i))
   phys.append((lang,name,i,k,value or '',state,comment,speaker,ET.tostring(e,encoding='unicode')))
  by[lang,name]=entries
  # Original XML byte lines retain BOM, comments, entities, category metadata, EOL.
  offset=0;pieces=b.splitlines(keepends=True)
  for i,line in enumerate(pieces):
   rawrows.append((lang,name,i,offset,line.hex()));offset+=len(line)
  assert b''.join(pieces)==b
  manifest.append(dict(disc='/'+path,sha256=sha(b),size=len(b),entry_count=len(entries),line_count=len(pieces),categories=[e.attrib for e in r.findall('category')],root_attributes=r.attrib))
 identities=sorted(set().union(*({(name,k) for k in vals} for (l,name),vals in by.items())))
 header=['FILE','KEY']
 for l in LANGS:header.extend((l,l+'_STATE',l+'_COMMENT',l+'_SPEAKER',l+'_ORDINAL'))
 rows=[]
 for name,k in identities:
  row=[name,k]
  for l in LANGS:
   row.extend(by.get((l,name),{}).get(k,('','MISSING_KEY' if (l,name) in by else 'MISSING_FILE','','','')))
  rows.append(row)
 assert len(identities)==221 and sum(r['entry_count'] for r in manifest)==1326
 print('DIL HATA 0',len(identities),'native XML keys',len(phys),'physical source entries',len(actual),'files; official TR preserved')
 return {'dil_karsilastirma.csv':csvbytes(header,rows),'dil_karsilastirma_fiziksel.csv':csvbytes(['LOCALE','FILE','ORDINAL','KEY','VALUE','STATE','COMMENT','SPEAKER','ENTRY_XML'],phys),'dil_xml_baytlari.csv':csvbytes(['LOCALE','FILE','ROW','OFFSET','RAW_HEX'],rawrows),'dil_kaynaklari.json':(json.dumps(dict(game='RZAPTV',official_turkish=True,files=manifest,missing=['ES/messages.xml','FR/messages.xml','IT/messages.xml']),ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
 for name,data in export().items():
  p=ROOT/'ceviri'/name
  if a.check:
   if p.suffix=='.csv':assert list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline=''))),name
   else:assert json.loads(data)==json.loads(p.read_bytes())
  else:p.parent.mkdir(exist_ok=True);p.write_bytes(data)
if __name__=='__main__':main()
