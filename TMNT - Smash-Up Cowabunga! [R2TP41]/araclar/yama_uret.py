from native import *
from home_menu import build_home
import xml.etree.ElementTree as ET
OUT=ROOT/'yama/riivolution'
FILES=OUT/'R2TP41/files'
def build():
 raw=(SOURCE/'files/COMMON.PAC').read_bytes()
 old=member(decode(raw),CSV_MEMBER)
 tr,rows=translations(old)
 d=(SOURCE/'sys/main.dol').read_bytes()
 dol=patch_dol(d,rows)
 f=Font(dol_font(dol)[1]);assert set(''.join(x['TR'] for x in rows))-set(map(chr,f.cmap))<=set('\r\n\t')
 common=patch_common(raw,tr)
 FILES.mkdir(parents=True,exist_ok=True)
 (FILES/'COMMON.PAC').write_bytes(common)
 (FILES/'main.dol').write_bytes(dol)
 home=build_home()
 for k,v in home.items():
  fp=FILES/k;fp.parent.mkdir(parents=True,exist_ok=True);fp.write_bytes(v)
 x=ET.Element('wiidisc',version='1');ET.SubElement(x,'id',game='R2TP',developer='41')
 g=ET.SubElement(ET.SubElement(x,'options'),'section',name='TMNT Smash-Up')
 opt=ET.SubElement(g,'option',name='Türkçe',default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr')
 pat=ET.SubElement(x,'patch',id='tr')
 ET.SubElement(pat,'file',disc='/COMMON.PAC',external='R2TP41/files/COMMON.PAC',resize='true')
 ET.SubElement(pat,'file',disc='main.dol',external='R2TP41/files/main.dol')
 for k in sorted(home):ET.SubElement(pat,'file',disc='/'+k,external='R2TP41/files/'+k,resize='true')
 from strap import build_strap
 for k,v in build_strap().items():
  (FILES/k).write_bytes(v);ET.SubElement(pat,'file',disc='/'+k,external='R2TP41/files/'+k,resize='true')
 from metal_title import build_titles,SECOND_SOURCE,SECOND_COUNTS,THIRD_SOURCE,THIRD_COUNTS
 for k,v in build_titles():
  (FILES/k).write_bytes(v);ET.SubElement(pat,'file',disc='/'+k,external='R2TP41/files/'+k,resize='true')
 for k,v in build_titles(SECOND_SOURCE,'menu_titles_ek.csv',SECOND_COUNTS):
  (FILES/k).write_bytes(v);ET.SubElement(pat,'file',disc='/'+k,external='R2TP41/files/'+k,resize='true')
 for k,v in build_titles(THIRD_SOURCE,'menu_titles_uc.csv',THIRD_COUNTS):
  (FILES/k).write_bytes(v);ET.SubElement(pat,'file',disc='/'+k,external='R2TP41/files/'+k,resize='true')
 ET.indent(x);ET.ElementTree(x).write(OUT/'R2TP41.xml',encoding='utf-8',xml_declaration=True)
 print('rows',len(rows),'changed',sum(x['EU_ENG']!=x['TR'] for x in rows),'PAC',len(common),'DOL',len(dol),flush=True)
# Üretimden sonra fontları onar: CMAP araması ve dış çizgi (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "R2TP41")

if __name__=='__main__':build()
