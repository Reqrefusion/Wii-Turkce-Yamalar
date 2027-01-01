"""Build text-only native PAK overlay, with optional native font module."""
from pathlib import Path
import xml.etree.ElementTree as ET
from pak_codec import *
from home_menu import build_home, SOURCE as HOME_SOURCE
import collections
def fonts():
 try:import font_native
 except ModuleNotFoundError as e:
  if e.name!="font_native":raise
  return {}
 return font_native.build_fonts(ROOT,S)
def build():
 mapping,rows=catalog();changes=collections.defaultdict(dict)
 for path,i,r,name,d,langs in strings():
  if not any(lang=="ENGL" for lang,_,_ in langs):continue
  t=strg_patch(d,mapping)
  if t!=d:changes[path][i]=t
 for path,mods in fonts().items():
  assert not changes[path].keys() & mods.keys()
  changes[path].update(mods)
 from title_native import build as title_build
 for path,mods in title_build().items():
  assert not changes[path].keys() & mods.keys()
  changes[path].update(mods)
 y=ROOT/'yama/riivolution';base=y/'R3MP01/files';base.mkdir(exist_ok=True,parents=True)
 disk=fst_paths();xml=ET.Element("wiidisc",version="1")
 ET.SubElement(ET.SubElement(xml,"id",game="R3M"),"region",type="P")
 opts=ET.SubElement(xml,"options");sec=ET.SubElement(opts,"section",name="Türkçe")
 op=ET.SubElement(sec,"option",name="Metroid Prime Trilogy Türkçe",id="r3mp01-tr",default="1")
 ET.SubElement(ET.SubElement(op,"choice",name="Etkin"),"patch",id="r3mp01-tr")
 patch=ET.SubElement(xml,"patch",id="r3mp01-tr")
 for path,mods in sorted(changes.items()):
  assert '/'+path in disk,path
  b=(S/path).read_bytes();out=pack(b,mods);package(out)
  f=base/path;f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(out)
  if path.startswith('fe/'):continue  # Başlatıcı özgün bellek sınırında kalmalı.
  ET.SubElement(patch,"file",disc='/'+path,external='R3MP01/files/'+path)
 for path,data in build_home(ROOT,HOME_SOURCE).items():
  assert '/'+path in disk
  f=base/path;f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(data)
  if path.startswith('fe/'):continue  # Başlatıcı özgün bellek sınırında kalmalı.
  ET.SubElement(patch,'file',disc='/'+path,external='R3MP01/files/'+path)
 ET.indent(xml);ET.ElementTree(xml).write(y/'R3MP01.xml',encoding='utf-8',xml_declaration=True)
 print('PAK',len(changes),'members',sum(map(len,changes.values())),'changed rows',sum(r['EN']!=r['TR'] and bool(r['TR']) for r in rows),'pending',sum(bool(r['EN'].strip()) and not bool(r['TR']) for r in rows))
if __name__=='__main__':build()
