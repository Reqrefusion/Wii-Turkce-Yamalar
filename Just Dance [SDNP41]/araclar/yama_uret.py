#!/usr/bin/env python3
"""Just Dance native BIG and HOME menu; source WBFS read-only."""
from pathlib import Path
import argparse,xml.etree.ElementTree as ET,struct
from home_menu import build_home
from strap import build_strap, SOURCE as STRAP_SOURCE
from big_native import build as build_big
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SDNP41/kaynak'
def fst_paths(raw):
 n=struct.unpack_from('>I',raw,8)[0];strings=n*12
 dirs=[(n,'')];out=set()
 for i in range(1,n):
  while i>=dirs[-1][0]:dirs.pop()
  v,off,size=struct.unpack_from('>III',raw,i*12)
  p=strings+(v&0xffffff)
  name=raw[p:raw.index(b'\0',p)].decode('utf-8')
  path=dirs[-1][1]+'/'+name
  if v>>24:dirs.append((size,path))
  else:out.add(path)
 return out
def produce(source,check=False):
 data=build_home(ROOT,source)
 data['/files/WD_bin_wii.bf']=build_big(ROOT,source)
 data.update(build_strap(ROOT,STRAP_SOURCE))
 paths=fst_paths((source/'sys/fst.bin').read_bytes())
 assert len(data)==8 and all(k.startswith('/files/') and k[6:] in paths for k in data)
 dst=ROOT/'yama/riivolution';doc=ET.Element('wiidisc',version='1',root='/riivolution')
 ET.SubElement(doc,'id',game='SDNP',developer='41')
 opt=ET.SubElement(ET.SubElement(ET.SubElement(doc,'options'),'section',name='Türkçe Yama'),'option',name='Türkçe',id='tr',default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Etkin'),'patch',id='tr');patch=ET.SubElement(doc,'patch',id='tr')
 for k,b in sorted(data.items()):
  rel=k.lstrip('/');p=dst/'SDNP41'/rel;
  if check:assert p.read_bytes()==b,p
  else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  ET.SubElement(patch,'file',disc=k[6:],external='SDNP41/'+rel,**({'resize':'true'} if k.endswith('.bf') else {}))
 ET.indent(doc)
 if check:
  expected=(dst/'SDNP41.xml').read_bytes();actual=ET.tostring(doc,encoding='utf-8',xml_declaration=True)
  if b'\r\n' in expected:actual=actual.replace(b'\n',b'\r\n')
  assert expected==actual
  print('URETIM HATA 0',len(data),'payloads and XML byte-exact')
 else:
  path=dst/'SDNP41.xml';actual=ET.tostring(doc,encoding='utf-8',xml_declaration=True)
  if path.exists() and b'\r\n' in path.read_bytes():actual=actual.replace(b'\n',b'\r\n')
  path.write_bytes(actual)
 print('NATIVE/HOME',len(data),'files',sum(map(len,data.values())),'bytes')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kaynak',type=Path,default=SOURCE);p.add_argument('--check',action='store_true');args=p.parse_args();produce(args.kaynak,args.check)
