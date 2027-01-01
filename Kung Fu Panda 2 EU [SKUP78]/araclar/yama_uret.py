"""Generate only localized English dialogue resource and verified font assets."""
from res_codec import *
import argparse,sys
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--text-only',action='store_true');args=ap.parse_args();src=args.source
 b=(src/'loc/eng.res').read_bytes();mapping=tr_map(src);changes=text_patch(b,mapping)
 if args.text_only:
  target=ROOT/'yama/riivolution/SKUP78/files/loc/eng.res';data=repack(b,changes)
  temp=target.with_suffix('.tmp');temp.write_bytes(data);temp.replace(target)
  print('TEXT ONLY',len(data),hashlib.sha256(data).hexdigest());return
 from font_native import build_fonts
 fonts=build_fonts(ROOT,src)
 assert 'loc/eng.res' not in fonts
 from home_menu import build_home
 from legal_native import build_legal
 from startup_native import build as build_startup
 assets={'loc/eng.res':repack(b,changes),**fonts,**build_home(ROOT,src),**build_legal(),**build_startup()}
 out=ROOT/'yama/riivolution/SKUP78'
 for path,data in assets.items():
  target=out/'files'/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 sys.path.insert(0,str(ROOT.parent/'araclar'));from riivolution_xml import uret
 # HOME arşivleri oyunun sabit bellek alanına sığmıyor.
 import xml.etree.ElementTree as ET
 xml=uret('SKUP78',ROOT/'yama','Kung Fu Panda 2 Türkçe Yama')
 tree=ET.parse(xml)
 for patch in tree.iter('patch'):
  for item in patch.findall('file'):
   if item.get('disc') in ('/wiihomebutton.res','/wiihomebutton_eng.res'):patch.remove(item)
 tree.write(xml,encoding='utf-8',xml_declaration=True)
 for path,data in assets.items():print(path,len(data),hashlib.sha256(data).hexdigest())
 print('Lua text sections',len(changes),'assets',len(assets))
if __name__=='__main__':main()

