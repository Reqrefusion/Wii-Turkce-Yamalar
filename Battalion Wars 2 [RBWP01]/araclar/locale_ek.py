"""Native PAL UK and global STR banks: exact source-string reuse plus bounded system UI."""
from pathlib import Path
import csv,hashlib,json,re,collections
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01/font-audit-alltext/DATA/files/Data/Strings'
def build_locale(known,clean,parse_build):
 rows_all=list(csv.DictReader((ROOT/'ceviri/locale_ek.csv').open(encoding='utf8',newline='')))
 assert len(rows_all)==175 and [r['role'] for r in rows_all]==['extra']*84+['ui2']*55+['ui3']*36
 split=lambda role:[{k:v for k,v in r.items() if k!='role'} for r in rows_all if r['role']==role]
 rows=split('extra')
 assert len(rows)==84 and len({r['EN'] for r in rows})==84 and not {r['EN'] for r in rows}&known.keys()
 more=split('ui2')
 assert len(more)==55 and len({r['EN'] for r in more})==55 and not {r['EN'] for r in more}&(known.keys()|{r['EN'] for r in rows})
 rows+=more
 third=split('ui3')
 assert len(third)==36 and len({r['EN'] for r in third})==36 and not {r['EN'] for r in third}&(known.keys()|{r['EN'] for r in rows})
 rows+=third
 sig=lambda s:collections.Counter(re.findall(r'\\c[A-Z0-9]{3}|%[1-9](?!\d)|\\n|\n|\r',s))
 for r in rows:assert sig(r['EN'])==sig(r['TR']) and r['TR']
 mp=known|{r['EN']:clean(r['TR']) for r in rows}
 manifest=json.loads((ROOT/'ceviri/locale_sources.json').read_text(encoding='utf8'));assert len(manifest)==71
 out={}
 for name,digest in manifest.items():
  original=(SOURCE/name).read_bytes();assert hashlib.sha256(original).hexdigest()==digest
  out[name]=parse_build(original,mp)[0]
 return out
