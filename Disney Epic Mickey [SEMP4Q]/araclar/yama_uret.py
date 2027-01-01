from dict_codec import *
from font_native import EN,LIB,patch as patch_font
from home_menu import build_home
from gfx_labels import build_gfx
import xml.etree.ElementTree as E
OUT=ROOT/'yama/riivolution';FILES=OUT/'SEMP4Q/files'
def build():
 m,r=translations();paths=[]
 for name in TARGETS:
  p=FILES/name;p.parent.mkdir(parents=True,exist_ok=True)
  p.write_bytes(patch((S/name).read_bytes(),name,m));paths.append(name)
 en=(S/EN).read_bytes();lib=(S/LIB).read_bytes();legacy=patch_font(en,lib)
 from font_repair import build as repair_fonts
 fixed_en,fixed_lib=repair_fonts(en,legacy)
 p=FILES/LIB;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(fixed_lib);paths.append(LIB)
 p=FILES/EN;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(fixed_en);paths.append(EN)
 for name,raw in build_home(ROOT,S.parent).items():
  assert name.startswith('/files/');name=name[len('/files/'):];p=FILES/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);paths.append(name)
 for name,raw in build_gfx(ROOT,S).items():
  p=FILES/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);paths.append(name)
 from controls_grafik import build_controls
 from strap_grafik import build_strap
 for name,raw in {**build_controls(),**build_strap()}.items():
  p=FILES/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);paths.append(name)
 x=E.Element('wiidisc',version='1');E.SubElement(x,'id',game='SEMP',developer='4Q')
 opt=E.SubElement(E.SubElement(E.SubElement(x,'options'),'section',name='Disney Epic Mickey'),'option',name='Türkçe',default='1')
 E.SubElement(E.SubElement(opt,'choice',name='Açık'),'patch',id='turkce')
 pat=E.SubElement(x,'patch',id='turkce')
 for name in paths:E.SubElement(pat,'file',disc='/'+name,external='SEMP4Q/files/'+name,resize='true')
 E.indent(x);E.ElementTree(x).write(OUT/'SEMP4Q.xml',encoding='utf-8',xml_declaration=True)
 print('Rows',len(r),'reviewed',sum(bool(a['TR']) for a in r),'changed',sum(a['TR'] not in ('',a['EN']) for a in r))
if __name__=='__main__':build()

