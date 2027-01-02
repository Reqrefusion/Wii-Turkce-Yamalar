"""Rebuild native MadWorld English files and HOME menu, then Riivolution XML."""
from native_patch import *
from home_menu import build_home
from strap import build_strap
from idd_ui import build_idd
from home_dogrula import verify_home
import sys,argparse,hashlib,json,xml.etree.ElementTree as ET
sys.path.insert(0,str(ROOT.parent/'araclar'))
from riivolution_xml import uret
ID='RZZP8P';OUT=ROOT/'yama/riivolution'/ID
def main(check=False):
 result,stats=prepare();home=build_home(ROOT,SOURCE);hs=verify_home(ROOT,SOURCE,home)
 for rel,b in home.items():
  key=rel.lstrip('/');assert key not in result;result[key]=b
 for key,b in build_strap(ROOT,SOURCE).items():
  assert key not in result;result[key]=b
 for key,b in build_idd(ROOT,SOURCE).items():
  assert key not in result;result[key]=b
 unexpected=[p for p in OUT.rglob('*') if p.is_file() and p.relative_to(OUT).as_posix() not in result]
 if unexpected:raise AssertionError(('unexpected output preserved',unexpected))
 for rel,b in result.items():
  p=OUT/rel
  if check:assert p.read_bytes()==b,rel
  elif not p.exists() or p.read_bytes()!=b:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
 xml=ROOT/'yama/riivolution'/f'{ID}.xml'
 if check:
  plan=json.loads((ROOT/'varliklar/ui_native/ui_plan.json').read_text(encoding='utf8'));assert hashlib.sha256(xml.read_bytes()).hexdigest()==plan['baseline_xml_sha256'];nodes=[n for n in ET.parse(xml).findall('./patch/file') if not n.get('offset')];  # parça: hud_yazi.py
  assert {(n.get('disc'),n.get('external')) for n in nodes}=={('/'+r.removeprefix('files/'),ID+'/'+r) for r in [*result,'files/etc/core_us.idd','files/subscr/nl_us.idd']}
 else:xml=uret(ID,ROOT/'yama','MadWorld Türkçe yama')
 print('NATIVE',stats,'HOME',hs,'files',len(result),'bytes',sum(map(len,result.values())))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();main(a.check)

