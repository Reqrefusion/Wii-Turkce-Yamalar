"""Independently verify output data, native font and actual disc FST."""
from bdat_codec import *
from bdat_dogrula import verify_text
from rfna_dogrula import verify_fonts
import argparse,xml.etree.ElementTree as ET
def fst_paths(data):
 n=u32(data,8);base=n*12;dirs=[(n,'')];out={}
 for i in range(1,n):
  while i>=dirs[-1][0]:dirs.pop()
  t,o,l=struct.unpack_from('>III',data,i*12);j=base+(t&0xffffff)
  name=dirs[-1][1]+'/'+data[j:data.index(0,j)].decode('ascii')
  if t>>24:dirs.append((l,name))
  else:out[name]=l
 return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);a=ap.parse_args()
 dst=ROOT/'yama/riivolution/SX4E01/files'
 files={p.relative_to(dst).as_posix():p.read_bytes() for p in dst.rglob('*') if p.is_file()}
 assert set(files)<={*FILES,'font.pkb','hbm/en/hbm.arc','menu/en/menu.pkb','script/en/script.pkb'} and {'font.pkb','menu/en/menu.pkb','script/en/script.pkb'}<=set(files)
 verify_text(ROOT,a.source,files)
 b=files.get(FILES[0],(a.source/FILES[0]).read_bytes());k,o,l=u8(b)['/font.pkh'];verify_fonts(a.source,files['font.pkb'],b[o:o+l])
 if 'hbm/en/hbm.arc' in files:
  from home_dogrula import verify_home
  verify_home(ROOT,a.source,{'hbm/en/hbm.arc':files['hbm/en/hbm.arc']})
 from menu_dogrula import verify_menu
 print('MENU HATA 0',verify_menu(ROOT,a.source,files))
 from script_dogrula import verify_script
 print('SCRIPT HATA 0',verify_script(ROOT,a.source,files))
 fst=fst_paths((a.source.parent/'sys/fst.bin').read_bytes());xml=ET.parse(ROOT/'yama/riivolution/SX4E01.xml').getroot()
 assert xml.find('id').get('game')=='SX4E'
 targets={x.get('disc'):x.get('external') for x in xml.findall('.//file')}
 assert set(targets)=={'/'+p for p in files}
 for d,e in targets.items():assert d in fst and (ROOT/'yama/riivolution'/e).read_bytes()==files[d[1:]]
 print('HATA 0',len(files),'FST targets',sum(map(len,files.values())),'bytes')
 for p,d in sorted(files.items()):print(p,len(d),sha(d))
 print('XML',sha((ROOT/'yama/riivolution/SX4E01.xml').read_bytes()))
if __name__=='__main__':main()
