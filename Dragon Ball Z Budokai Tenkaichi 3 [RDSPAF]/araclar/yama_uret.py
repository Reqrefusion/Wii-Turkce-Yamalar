"""Native AFS1 byte ranges, never duplicate the 1.55GB archive; source read-only."""
import argparse,csv,struct,hashlib,re,xml.etree.ElementTree as ET
from pathlib import Path
from afs_text import ROOT,SOURCE,CTRL,source_rows,entries,bank
from font_native import patch_resident
from home_menu import build_home
ID='RDSPAF';OUT=ROOT/'yama/riivolution'/ID;XML=OUT.parent/(ID+'.xml')

def translations(source,reviewed_only=False):
 native=source_rows(source);got=[]
 for p in sorted((ROOT/'ceviri').glob('metin.csv')):got.extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 assert len(native)==len(got)==3548
 out={}
 for e,r in zip(native,got):
  assert all(str(v)==r[k] for k,v in e.items() if k!='TR') and (reviewed_only or r['TR'])
  tr=r['TR'] or e['EN'];assert '\0' not in tr and CTRL.findall(e['EN'])==CTRL.findall(tr) and len(tr.encode('utf-16le'))//2<=e['max_chars'],(e['id'],r)
  out[e['EN']]=tr
 return out,sum(bool(r['TR']) for r in got)

def prepare(source,reviewed_only=False):
 trans,reviewed=translations(source,reviewed_only);result={};patches={};num=changed=0
 with source.open('rb') as f:
  ee=entries(f);_,o,z=ee[42];f.seek(o);raw=f.read(z);res=patch_resident(raw,ROOT);assert len(res)==z+64 and o+len(res)<=ee[43][1]
  f.seek(0);head=bytearray(f.read(ee[0][1]));struct.pack_into('<I',head,12+42*8,len(res))
  for label,off,b in [('header',0,bytes(head)),('resident',o,res)]:
   rel=f'files/afs1/{label}.bin';result[rel]=b;patches[rel]=('/wzs3eu1.afs',off,len(b))
  name,o,z=ee[43];f.seek(o);raw=f.read(z);out=bytearray(raw);n=struct.unpack_from('<I',raw)[0];offs=struct.unpack_from('<'+'I'*n,raw,4)+(z,);sig=lambda s:re.findall(r'<PAD=[^>]*>|[\r\n\t]',s)
  for r in csv.DictReader((ROOT/'ceviri/battle.csv').open(encoding='utf-8-sig',newline='')):
   j=int(r['index']);a,b=offs[j:j+2];q=raw[a:b];en=q[2:].decode('utf-16le').rstrip('\0');tr=r['TR'];assert q[:2]==b'\xff\xfe' and hashlib.sha256(q).hexdigest()==r['sha256'] and en==r['EN'] and sig(en)==sig(tr);txt=b'\xff\xfe'+tr.encode('utf-16le')+b'\0\0';assert len(txt)<=b-a;out[a:b]=txt.ljust(b-a,b'\0')
  from gfx_native import patch_battle
  rel='files/afs1/battle.bin';result[rel]=patch_battle(bytes(out),ROOT);patches[rel]=('/wzs3eu1.afs',o,z)
  for i in range(655,705):
   name,o,z=ee[i];f.seek(o);raw=f.read(z);out=bytearray(raw)
   for j,a,b,s in bank(raw):
    if not s:continue
    tr=trans[s];txt=b'\xff\xfe'+tr.encode('utf-16le')+b'\0\0';assert len(txt)<=b-a
    out[a:b]=txt.ljust(b-a,b'\0');num+=1;changed+=tr!=s
   if out!=raw:
    rel=f'files/afs1/text_{i:04}.bin';result[rel]=bytes(out);patches[rel]=('/wzs3eu1.afs',o,z)
  assert num==4876
 from gfx_boot import build_boot
 off,boot=build_boot(ROOT,source.with_name('wzs3eu0.afs'));rel='files/afs0/boot.bin';result[rel]=boot;patches[rel]=('/wzs3eu0.afs',off,len(boot))
 from menu_all import prepare as prepare_all_menu
 menu_result,menu_patches,menu_sizes=prepare_all_menu(ROOT,source,boot,reviewed_only);result.update(menu_result);patches.update(menu_patches)
 hdr=bytearray(result['files/afs1/header.bin'])
 for m,size in menu_sizes.items():struct.pack_into('<I',hdr,12+8*m,size)
 result['files/afs1/header.bin']=bytes(hdr)
 from afs_skill import build as build_skill
 skill,sloc,fb=build_skill(source);result.update(skill);patches.update(sloc)
 for path,b in build_home(ROOT,source.parents[1]).items():
  rel=path.lstrip('/');result[rel]=b;patches[rel]=(path.removeprefix('/files'),None,None)
 return result,patches,{'unique':len(trans),'reviewed':reviewed,'physical':num,'physical_changed':changed,'unique_changed':sum(k!=v for k,v in trans.items())}

def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=Path,default=SOURCE);a.add_argument('--reviewed-only',action='store_true');args=a.parse_args();result,patches,stats=prepare(args.source,args.reviewed_only)
 from dogrula import verify_payload
 verify_payload(args.source,result,patches,args.reviewed_only)
 for rel,data in result.items():
  p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 # Only known generated output paths; stale files require manual review, never delete.
 assert {p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}==set(result)
 x=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(x,'id',game=ID[:4]);opt=ET.SubElement(x,'options');sec=ET.SubElement(opt,'section',name='Dragon Ball Z Budokai Tenkaichi 3');op=ET.SubElement(sec,'option',name='Türkçe yama',id='tr_yama',default='1');ch=ET.SubElement(op,'choice',name='Açık');ET.SubElement(ch,'patch',id='tr_patch');pa=ET.SubElement(x,'patch',id='tr_patch')
 for rel in sorted(patches):
  disc,offset,length=patches[rel];attrib={'disc':disc,'external':ID+'/'+rel}
  if offset is not None:attrib.update(offset=hex(offset),length=hex(length),resize='false')
  ET.SubElement(pa,'file',attrib)
 x.insert(0,ET.Comment(f" Reviewed dialogue {stats['reviewed']}/{stats['unique']}; full verification requires all translations. "));ET.indent(x);ET.ElementTree(x).write(XML,encoding='utf-8',xml_declaration=True)
 print('NATIVE',stats,'files',len(result),'bytes',sum(map(len,result.values())))
if __name__=='__main__':main()
