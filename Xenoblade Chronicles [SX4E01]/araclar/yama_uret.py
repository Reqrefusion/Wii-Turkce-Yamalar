"""Rebuild localized native Xenoblade English data and font resources."""
from bdat_codec import *
from rfna_font import build_fonts
import argparse,sys
def build_assets(root,source,home=True):
 out=build_text(root,source)
 font,pkh=build_fonts(source)
 static=(source/FILES[0]).read_bytes();k,o,l=u8(static)['/font.pkh']
 assert pkh==static[o:o+l] # Fixed PKB sectors retained.
 out['font.pkb']=font
 if home:
  from home_menu import build_home
  out.update(build_home(root,source))
 from menu_labels import build_menu
 out.update(build_menu(root,source))
 from script_codec import build_script
 out.update(build_script(root,source))
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--no-home',action='store_true');a=ap.parse_args()
 assets=build_assets(ROOT,a.source,not a.no_home)
 dest=ROOT/'yama/riivolution/SX4E01/files'
 for p,d in assets.items():
  q=dest/p;q.parent.mkdir(parents=True,exist_ok=True);tmp=q.with_suffix(q.suffix+'.tmp');tmp.write_bytes(d);tmp.replace(q)
 assert {v.relative_to(dest).as_posix() for v in dest.rglob('*') if v.is_file()}==set(assets)
 sys.path.insert(0,str(ROOT.parent/'araclar'));from riivolution_xml import uret
 xml=uret('SX4E01',ROOT/'yama','Xenoblade Chronicles T\u00fcrk\u00e7e Yama')
 for p,d in sorted(assets.items()):print(p,len(d),sha(d))
 print('XML',sha(xml.read_bytes()),'total bytes',sum(map(len,assets.values())))
if __name__=='__main__':main()
