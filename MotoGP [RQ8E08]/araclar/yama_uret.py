
from pathlib import Path
import argparse,csv,json,hashlib,sys
from format import *
def selected(items):
 return dict(list(english(items))+list(fallback(items))+list(common_extra(items)))
def translations(items):
 rows=[]
 for f in [ROOT/'ceviri/metin.csv']:
  rows.extend(csv.DictReader(f.open(encoding='utf-8-sig')))
 assert len(rows)==len({r['id'] for r in rows})==len({r['EN'] for r in rows})
 required={s for records in selected(items).values() for _,ss in records for s in ss if s.strip()}
 assert {r['EN'] for r in rows}==required,(len(required),len(rows))
 for r in rows:
  assert r['TR'].strip(),(r['id'],r['EN'])
  assert controls(r['EN'])==controls(r['TR']),(r['id'],r['EN'],r['TR'])
 return {r['EN']:r['TR'] for r in rows}
def native_updates(items,tr):
 result={}
 for i,records in selected(items).items():
  translated=[(key,[tr.get(s,s) for s in ss]) for key,ss in records]
  if translated!=records:result[i]=pack(items[i][2],translated)
 return result
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=S);ap.add_argument('--check',action='store_true');args=ap.parse_args()
 source=(args.source/'files/MENU.MIX').read_bytes();assert hashlib.sha256(source).hexdigest()==json.loads((ROOT/'ceviri/common_extra_sources.json').read_text(encoding='utf-8'))['source_sha256'];items=archive(source)
 tr=translations(items);replacements=native_updates(items,tr)
 from font_native import patch_fonts
 fonts=patch_fonts(items)
 assert not set(fonts)&set(replacements);replacements.update(fonts)
 assert repack(source,{})==source
 patched=repack(source,replacements)
 dst=ROOT/'yama/riivolution/RQ8E08/files/MENU.MIX'
 if args.check:assert dst.read_bytes()==patched
 else:dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(patched)
 from home import build_home
 build_home(check=args.check)
 from strap_native import build_strap,write_xml
 write_xml(build_strap(check=args.check),check=args.check)
 print('MENU.MIX',len(patched),'changed members',len(replacements),'native text',len(replacements)-len(fonts),'fonts',len(fonts),'SHA256',hashlib.sha256(patched).hexdigest())
if __name__=='__main__':main()

