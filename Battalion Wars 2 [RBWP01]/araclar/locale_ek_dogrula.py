"""Independent STR comparison for PAL UK/global native paths. Original records unchanged except exact translated field 7."""
from pathlib import Path
import csv,hashlib,json,collections,re
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01/font-audit-alltext/DATA/files/Data/Strings'
def verify(xml,fst,parse,clean):
 manifest=json.loads((ROOT/'ceviri/locale_sources.json').read_text(encoding='utf8'));assert len(manifest)==71
 expected={k.rsplit('/',1)[-1] for k in fst if k.startswith('/Data/Strings/') and (k.endswith('UK.str') and not k.endswith('creditsUK.str') or k.endswith(('globuk.str','globeng.str')))}
 assert set(manifest)==expected
 paths={'/Data/Strings/'+k for k in expected};nodes=[n for n in xml.findall('.//file') if n.get('disc') in paths]
 assert {n.get('disc') for n in nodes}==paths and len(nodes)==len(paths) and all(n.get('external')=='RBWP01/files'+n.get('disc') for n in nodes)
 rows=list(csv.DictReader((ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
 rows_all=list(csv.DictReader((ROOT/'ceviri/locale_ek.csv').open(encoding='utf8',newline='')))
 assert len(rows_all)==175 and [r['role'] for r in rows_all]==['extra']*84+['ui2']*55+['ui3']*36
 split=lambda role:[{k:v for k,v in r.items() if k!='role'} for r in rows_all if r['role']==role]
 extra=split('extra')
 assert len(extra)==84 and len({r['EN'] for r in extra})==84 and not {r['EN'] for r in extra}&{r['EN'] for r in rows}
 more=split('ui2')
 assert len(more)==55 and len({r['EN'] for r in more})==55 and not {r['EN'] for r in more}&{r['EN'] for r in rows+extra}
 extra+=more
 third=split('ui3')
 assert len(third)==36 and len({r['EN'] for r in third})==36 and not {r['EN'] for r in third}&{r['EN'] for r in rows+extra}
 extra+=third
 sig=lambda s:collections.Counter(re.findall(r'\\c[A-Z0-9]{3}|%[1-9](?!\d)|\\n|\n|\r',s))
 assert all(sig(r['EN'])==sig(r['TR']) for r in extra)
 known={r['EN']:r['TR'] if r['EN']==r['TR'] else clean(r['TR']) for r in rows+extra}
 counts=collections.Counter();unmatched=set();newused=set();morekeys={r['EN'] for r in more};morebanks=set();thirdkeys={r['EN'] for r in third};thirdbanks=set();extra_keys={r['EN'] for r in extra};size=0
 for name,h in manifest.items():
  a=(SOURCE/name).read_bytes();b=(ROOT/'yama/riivolution/RBWP01/files/Data/Strings'/name).read_bytes();size+=len(b)
  assert len(a)==fst['/Data/Strings/'+name] and hashlib.sha256(a).hexdigest()==h
  n,z,x=parse(a);N,Z,y=parse(b);assert (n,z)==(N,Z)
  group='GLOBAL' if name.startswith('glob') else 'UK'
  for old,new in zip(x,y):
   counts[group+' rows']+=1;s=old[7]
   if s and s.strip() and s not in known:unmatched.add(s);counts[group+' unmatched']+=1
   if s in extra_keys:newused.add(s)
   if s in morekeys:counts[group+" UI2 rows"]+=1;morebanks.add(name)
   if s in thirdkeys:counts[group+" UI3 rows"]+=1;thirdbanks.add(name)
   tr=known.get(s,s)
   if tr!=s:counts[group+' changed']+=1
   assert old[:7]+[tr]+old[8:]==new,(name,s)
 assert newused==extra_keys
 print('UI2 HATA 0:',len(morekeys),'unique;',len(morebanks),'banks;',sorted(morebanks))
 print('UI3 HATA 0:',len(thirdkeys),'unique;',len(thirdbanks),'banks;',sorted(thirdbanks))
 print('UK/GLOBAL HATA 0:',dict(counts),len(unmatched),'unique source-only unchanged;',size,'B')
 return paths,size
