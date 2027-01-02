#!/usr/bin/env python3
"""Rampage native localization/atlas patch, original WBFS remains read-only."""
import argparse,pathlib,xml.etree.ElementTree as ET,re,hashlib,io
import pipeworks as p
from home_menu import build_home
from strap_native import patch as strap_patch

def produce(root=p.ROOT,source=p.SOURCE,check=False):
 rows=p.load_rows(root);out={};files=[];count=0
 for name,typ in p.TEXT_FILES.items():
  b=(source/'files'/name).read_bytes();n,ranges,changed=p.patch_loc(b,typ,rows);count+=changed
  if name in p.FONTS:
   # Shell yükleyicisi büyütülmüş font bloklarıyla açılmıyor.
   if name=='Shell/Shell.bdg':
    assert len(n)==len(b)
    n=strap_patch(n,root)
   else:n=p.rebuild_fonts(n,p.FONTS[name],name,root)
   out['files/'+name]=n
   files.append(('/'+name,'files/'+name,None,len(n)))
  else:
   # one exact native region per table: no replacement of unrelated graphics/video/audio.
   for k in range(0,len(ranges),2):
    start=ranges[k][0];end=ranges[k+1][1]
    assert n[:start]==b[:start] or k>0
    part=f'files/{name}.loc{k//2}.bin'
    out[part]=n[start:end];files.append(('/'+name,part,start,end-start))
 for name in p.FONTS:
  if name in p.TEXT_FILES:continue
  b=(source/'files'/name).read_bytes();n=p.rebuild_fonts(b,p.FONTS[name],name,root);out['files/'+name]=n;files.append(('/'+name,'files/'+name,None,len(n)))
 for name,blob in build_home(root,source).items():
  path=name.lstrip('/');assert path.startswith('files/')
  out[path]=blob;files.append(('/'+path[6:],path,None,len(blob)))
 inv=(root.parent/'raporlar/dosya-listeleri/RPGE5D.txt').read_text(encoding='utf-8-sig')
 for disc,part,off,size in files:assert './files'+disc in inv.splitlines(),disc
 dst=root/'yama/riivolution';rm=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(rm,'id',game='RPGE',developer='5D')
 opt=ET.SubElement(ET.SubElement(ET.SubElement(rm,'options'),'section',name='Türkçe Yama'),'option',name='Türkçe',id='tr',default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Etkin'),'patch',id='tr');patch=ET.SubElement(rm,'patch',id='tr')
 for disc,part,off,size in files:
  attrs={'disc':disc,'external':'RPGE5D/'+part}
  if off is not None:attrs.update(offset=hex(off),length=hex(size),resize='false')
  ET.SubElement(patch,'file',attrs)
 for part,data in out.items():
  dest=dst/'RPGE5D'/part
  if check:assert dest.read_bytes()==data,part
  else:dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
 ET.indent(rm);buf=io.BytesIO();ET.ElementTree(rm).write(buf,encoding='utf-8',xml_declaration=True)
 xml=dst/'RPGE5D.xml';data=buf.getvalue()
 if xml.exists() and b'\r\n' in xml.read_bytes():data=data.replace(b'\n',b'\r\n')
 if check:assert xml.read_bytes()==data
 elif not xml.exists() or xml.read_bytes()!=data:xml.write_bytes(data)
 print('YAMA',len(rows),'distinct',count,'changed physical messages',len(files),'parts',sum(map(len,out.values())),'bytes')
 return out

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=pathlib.Path,default=p.SOURCE);ap.add_argument('--check',action='store_true');args=ap.parse_args();produce(source=args.kaynak,check=args.check)

