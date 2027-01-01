#!/usr/bin/env python3
"""Independent read-only verification of Just Dance native BIG, HOME menu and exact FST paths."""
from pathlib import Path
import argparse,struct,xml.etree.ElementTree as ET,hashlib
from home_dogrula import verify_home
from strap_dogrula import verify_strap, SOURCE as STRAP_SOURCE, NAMES as STRAP_NAMES
from big_dogrula import verify as verify_big
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SDNP41/kaynak'
def verify(source):
 raw=(source/'sys/fst.bin').read_bytes()
 n=int.from_bytes(raw[8:12],'big');base=n*12;stack=[(n,'')];files=set()
 for i in range(1,n):
  while i>=stack[-1][0]:stack.pop()
  typ,offset,size=struct.unpack_from('>III',raw,i*12)
  start=base+(typ&0xffffff);key=stack[-1][1]+'/'+raw[start:raw.find(b'\0',start)].decode('utf-8')
  if typ>>24:stack.append((size,key))
  else:files.add(key)
 dst=ROOT/'yama/riivolution';xml=ET.parse(dst/'SDNP41.xml').getroot();assert xml.find('id').attrib=={'game':'SDNP','developer':'41'}
 patches=xml.findall('./patch/file');assert len(patches)==8
 expected={'/HomeButton2/home.csv','/HomeButton2/home_nosave.csv','/HomeButton2/homeBtn_ENG.arc','/WD_bin_wii.bf'}
 expected|={'/'+n for n in STRAP_NAMES}
 assert {x.get('disc') for x in patches}==expected and expected<=files
 data={}
 for x in patches:
  disc=x.get('disc');assert x.get('external')=='SDNP41/files'+disc
  data['/files'+disc]=(dst/x.get('external')).read_bytes()
 verify_home(ROOT,source,{k:v for k,v in data.items() if k.startswith('/files/HomeButton2/')})
 print('STRAP HATA 0',verify_strap(ROOT,STRAP_SOURCE,{k:v for k,v in data.items() if k in {'/files/'+n for n in STRAP_NAMES}}))
 assert next(x for x in patches if x.get('disc')=='/WD_bin_wii.bf').get('resize')=='true'
 verify_big(ROOT,source,data['/files/WD_bin_wii.bf'])
 assert set(p.relative_to(dst/'SDNP41').as_posix() for p in (dst/'SDNP41').rglob('*') if p.is_file())=={'files'+x for x in expected}
 print('HATA 0 SDNP41',len(data),'FST',sum(map(len,data.values())),'bytes',[(k,hashlib.sha256(v).hexdigest()) for k,v in data.items()])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kaynak',type=Path,default=SOURCE);verify(p.parse_args().kaynak)
