#!/usr/bin/env python3
"""Generate compact native ARC tail. Original archive data remain read-only and untouched."""
import argparse,pathlib,csv,re,hashlib,xml.etree.ElementTree as ET
import funlabs as f
from font_tr import build_fonts
SHARDS=('texttable.csv','other.csv')
def load_rows(root):
 r={}
 for name in SHARDS:
  with (root/'ceviri'/name).open(encoding='utf-8-sig',newline='') as h:
   rows=list(csv.DictReader(h))
  for row in rows:
   k=(row['member'],int(row['index']));assert k not in r
   r[k]=row
 assert len(r)==697
 return r
def text_changes(root,arc):
 rows=load_rows(root);outs={};n=changed=0
 with (root/'ceviri/extra.csv').open(encoding='utf-8-sig',newline='') as h:extra=list(csv.DictReader(h))
 assert len(extra)==12
 for name in [f.MAIN]+f.OTHER:
  b=arc.read(name);changes=[]
  for i,m in enumerate(f.fields(b)):
   row=rows[name,i];en=m.group(2).decode('cp1252');assert row['EN']==en and row['key']==m.group(1).decode('ascii')
   tr=row['TR']
   assert tr or not en,(name,i)
   assert f.SIG(en)==f.SIG(tr),(name,i)
   # Exact preservation of quote/backslash escape sequences; no raw line breaks or injection.
   assert en.count('"')==tr.count('"') and '\n' not in tr and '\r' not in tr and '\0' not in tr
   enc=tr.encode('cp1254')
   if enc!=m.group(2):changes.append((m.start(2),m.end(2),enc));changed+=1
   n+=1
  for row in extra:
   if row['member']!=name:continue
   o=int(row['offset']);en=row['EN'].encode('cp1252');tr=row['TR'].encode('cp1254')
   assert b[o:o+len(en)]==en and f.SIG(row['EN'])==f.SIG(row['TR'])
   assert row['TR'].count('"')==row['EN'].count('"') and '\n' not in row['TR']
   if en!=tr:changes.append((o,o+len(en),tr));changed+=1
  z=bytearray(b)
  for start,end,tr in sorted(changes,reverse=True):z[start:end]=tr
  if bytes(z)!=b:outs[name]=bytes(z)
 assert n==697
 return outs,n+len(extra),changed
def produce(root=f.ROOT,source=f.SOURCE,home=True):
 arc=f.Arc(source/'files/Data/DATA.arc')
 changed,n,c=text_changes(root,arc);changed.update(build_fonts(arc))
 if home:
  from home_menu import build_home
  homeout=build_home(root,arc)
  assert not set(changed)&set(homeout);changed.update(homeout)
 from strap import build_strap
 st=build_strap(root,arc);assert not set(st)&set(changed);changed.update(st)
 tail=arc.replace(changed)
 dst=root/'yama/riivolution';path=dst/'SAJP52/files/data_tail.bin';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(tail)
 node=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(node,'id',game='SAJP',developer='52')
 opt=ET.SubElement(ET.SubElement(ET.SubElement(node,'options'),'section',name='Türkçe Yama'),'option',name='Türkçe',id='tr',default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Etkin'),'patch',id='tr')
 patch=ET.SubElement(node,'patch',id='tr')
 ET.SubElement(patch,'file',disc='/Data/DATA.arc',external='SAJP52/files/data_tail.bin',offset=hex(arc.start),length=hex(len(tail)),resize='true')
 ET.indent(node);ET.ElementTree(node).write(dst/'SAJP52.xml',encoding='utf-8',xml_declaration=True)
 print('YAMA',n,'localized+variable rows;',c,'changed;',len(changed),'ARCH members;',len(tail),'bytes;',hashlib.sha256(tail).hexdigest())
 return changed
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=pathlib.Path,default=f.SOURCE);ap.add_argument('--home-haric',action='store_true');args=ap.parse_args();produce(source=args.kaynak,home=not args.home_haric)

