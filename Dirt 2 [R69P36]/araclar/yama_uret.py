"""DiRT 2 native UI rebuild, exact TEXT hashes and original relocation table."""
import csv,re,os,struct as s,xml.etree.ElementTree as ET
from dirt_codec import *
from font_native import extend,TR
from dirt_home import build_home
from strap import build_strap
from raster import patch_ptex,patch_dat
from licence import build_licence
PAT=r'%[%sdifuxXc]|[\r\n]'
def tokens(t):return re.findall(PAT,t)
def translation():
 source={}
 for path in sorted(SOURCE.glob('*_EN.dat')):
  for tag,b,pad in chunks(path.read_bytes()):
   if tag==b'TEXT':
    for key,o,t in texts(b):
     if t:source.setdefault(t,(path.name,f'{key:08X}'))
 tr={};index=0
 for p in sorted((ROOT/'ceviri').glob('metin.csv')):
  for row in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   en=row['EN'];v=row['TR']
   assert en not in tr and v and int(row['ID'])==index and (row['FILE'],row['HASH'])==source[en]
   assert tokens(v)==tokens(en),(index,en,v)
   assert '\0' not in v
   tr[en]=v;index+=1
 assert set(tr)==set(source)
 return tr
def us_translation(tr):
    variant={};canonical={}
    for p in sorted((ROOT/'ceviri').glob('metin.csv')):
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):canonical[r['EN']]=r
    for r in csv.DictReader((ROOT/'ceviri/us_variants.csv').open(encoding='utf8',newline='')):
        key=(r['FILE'],int(r['INDEX']));assert key not in variant;variant[key]=r
    assert len(variant)==4
    maps={};used=set()
    for name in ('front','global','mcmsgs','race','wiifront'):
        fn=name+'_US.dat';en=name+'_EN.dat';a=texts(next(b for tag,b,pad in chunks((SOURCE/en).read_bytes()) if tag==b'TEXT'));u=texts(next(b for tag,b,pad in chunks((SOURCE/fn).read_bytes()) if tag==b'TEXT'))
        assert len(a)==len(u) and [k for k,o,t in a]==[k for k,o,t in u]
        assert (SOURCE/fn.replace('.dat','.rel')).read_bytes()==(SOURCE/en.replace('.dat','.rel')).read_bytes()
        out={}
        for i,((k,o,e),(ku,ou,v)) in enumerate(zip(a,u)):
            if e==v:result=tr.get(e,e)
            else:
                key=(fn,i);r=variant[key];used.add(key)
                assert (r['HASH'],r['EN'],r['US'])==(f'{k:08X}',e,v)
                c=canonical[e];assert c['FILE']==en and c['HASH']==r['HASH'] and c['US']==v
                result=r['TR'];assert result and '\0' not in result
            assert tokens(v)==tokens(result)
            assert v not in out or out[v]==result
            out[v]=result
        maps[fn]=out
    assert set(variant)==used
    return maps
def text_patch(b,tr):
 out=bytearray(b);placed={};physical=changed=0
 for i,(key,o,en) in enumerate(texts(b)):
  v=tr.get(en,en);physical+=1
  if v==en:continue
  changed+=1
  if v not in placed:placed[v]=len(out);out+=v.encode('utf8')+b'\x00'
  s.pack_into('>I',out,16+i*8,placed[v])
 return bytes(out),physical,changed
def chunk(tag,b):
 size=(len(b)+16+63)//64*64
 return s.pack('>4sIII',tag,size,len(b),0x44332211)+b+bytes(size-16-len(b))
def main(root=None):
 tr=translation();us=us_translation(tr);root=root or ROOT/'yama'/'riivolution';dest=root/'R69P36'/'files'/'UI';dest.mkdir(parents=True,exist_ok=True)
 tree=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(tree,'id',game='R69P',developer='36')
 section=ET.SubElement(ET.SubElement(tree,'options'),'section',name='DiRT 2')
 opt=ET.SubElement(section,'option',name='Türkçe metin',id='tr',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
 patch=ET.SubElement(tree,'patch',id='tr_patch');physical=changed=files=total=0
 for path in sorted([*SOURCE.glob('*_EN.dat'),*(SOURCE/n for n in us)]):
  parts=chunks(path.read_bytes());parts0={tag:b for tag,b,pad in parts}
  if b'TEXT' not in parts0:continue
  b,ph,ch=text_patch(parts0[b'TEXT'],us[path.name] if path.name in us else tr);physical+=ph;changed+=ch;files+=1
  if b'FONT' in parts0:p,f=extend(parts0[b'PTEX'],parts0[b'FONT']);parts0[b'PTEX']=p;parts0[b'FONT']=f
  if b'PTEX' in parts0:parts0[b'PTEX']=patch_ptex(path.name,parts0[b'PTEX'])
  parts0[b'TEXT']=b
  new=b''.join(chunk(tag,parts0[tag]) for tag,old,pad in parts)
  p=dest/path.name;tmp=p.with_suffix('.tmp');tmp.write_bytes(new);os.replace(tmp,p);total+=len(new)
  ET.SubElement(patch,'file',disc='/UI/'+path.name,external='R69P36/files/UI/'+path.name)
 for shared in ('race.dat',):
  new=patch_dat(shared,(SOURCE/shared).read_bytes());(dest/shared).write_bytes(new)
  ET.SubElement(patch,'file',disc='/UI/'+shared,external='R69P36/files/UI/'+shared)
 path=build_licence(root);ET.SubElement(patch,'file',disc='/'+path,external='R69P36/files/'+path)
 path=build_strap(root);ET.SubElement(patch,'file',disc='/'+path,external='R69P36/files/'+path)
 for path in build_home(root):ET.SubElement(patch,'file',disc='/'+path,external='R69P36/files/'+path)
 ET.indent(tree);xml=root/'R69P36.xml';tmp=xml.with_suffix('.tmp');ET.ElementTree(tree).write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);os.replace(tmp,xml)
 print('DISTINCT',len(tr),'PHYSICAL',physical,'CHANGED',changed,'FILES',files,'BYTES',total)
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--home-source',type=Path);a=ap.parse_args()
 from home_source import select
 select(a.home_source);main(a.output)
