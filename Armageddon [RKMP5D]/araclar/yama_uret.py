from ssf_codec import *
from font_native import patch_fonts
import dol_native
import xml.etree.ElementTree as ET
OUT=ROOT/'yama/riivolution'
ID='RKMP5D'
FILES=OUT/ID/'files'
def translations():
 rows=source_rows();r=[]
 for p in ((ROOT/'ceviri')/'metin.csv',):
  with p.open(encoding='utf-8-sig',newline='') as f:r.extend(csv.DictReader(f))
 assert len(r)==len(rows)
 out={}
 for a,b in zip(rows,r):
  assert all(str(a[k])==b[k] for k in a if k!='TR'),a
  s=b['TR'] or a['EN']
  assert CTRL.findall(a['EN'])==CTRL.findall(s),(a,s)
  assert not a['EN'].startswith('//') or s==a['EN']
  s.encode('cp1254');out[a['EN']]=s
 return out,r
def rebuild(d,repl):
 ee=entries(d);first=ee[0][1];out=bytearray(d[:first])
 for i,(typ,o,l,m) in enumerate(ee):
  assert o%2048==0 and not any(d[o+l:ee[i+1][1] if i+1<len(ee) else len(d)])
  chunk=repl.get(i,d[o:o+l]);a=len(out)
  struct.pack_into('>4I',out,28+16*i,typ,a,len(chunk),m)
  out.extend(chunk);out.extend(b'\0'*(-len(out)%2048))
 put(out,24,len(out));return bytes(out)
def build():
 m,r=translations()
 (FILES/'art').mkdir(parents=True,exist_ok=True)
 for name,ids in TARGETS.items():
  d=(S/name).read_bytes();ee=entries(d);repl={}
  for i in ids:
   _,o,l,_=ee[i];old=d[o:o+l]
   repl[i]=pack_text(old,[m[s] for s in textlist(old)[0]])
  if name=='gameart.ssf':
   p,n=patch_fonts(d);_,o,l,_=ee[0];repl[0]=p[o:o+l]
  import raster_native
  ras=raster_native.patch_outer(name,d);assert not set(ras)&set(repl);repl.update(ras)
  (FILES/'art'/name).write_bytes(rebuild(d,repl))
 for name in KRYPT:
  d=(S/name).read_bytes();(FILES/'art'/name).write_bytes(pack_krypt(d,[m[s] for s in krypt_rows(d)]))
 d=dol_native.D.read_bytes();(FILES/'mk7.dol').write_bytes(dol_native.patch(d))
 from mk_home import build_home
 build_home(OUT)
 import strap
 strap.build(FILES)
 x=ET.Element('wiidisc',version='1');ET.SubElement(x,'id',game='RKMP',developer='5D')
 sec=ET.SubElement(x,'options');group=ET.SubElement(sec,'section',name='Mortal Kombat Armageddon');opt=ET.SubElement(group,'option',name='Türkçe',default='1');ch=ET.SubElement(opt,'choice',name='Açık');ET.SubElement(ch,'patch',id='tr')
 pat=ET.SubElement(x,'patch',id='tr')
 order=['art/bio_text.ssf','art/gameart.ssf','art/kart.ssf','art/konquest_common.ssf','art/krypt.ssf','art/kryptdata.bin','art/kryptdata_en.bin','art/movelist.ssf','mk7.dol','HomeButton2/home.csv','HomeButton2/homeBtn_ENG.arc','HomeButton2/home_nosave.csv','HomeButton2/wii-strap.tpl']
 rank={name:i for i,name in enumerate(order)}
 for f in sorted(FILES.rglob('*'),key=lambda q:(rank.get(q.relative_to(FILES).as_posix(),len(order)),q.relative_to(FILES).as_posix())):
  if f.is_file():ET.SubElement(pat,'file',disc='/'+f.relative_to(FILES).as_posix(),external='RKMP5D/files/'+f.relative_to(FILES).as_posix(),resize='true')
 from screen_native import build as build_screen
 build_screen(OUT,pat)
 from diyalog_native import build as build_diyalog
 build_diyalog(OUT,pat)
 ET.indent(x);ET.ElementTree(x).write(OUT/'RKMP5D.xml',encoding='utf-8',xml_declaration=True)
 print('Rows',len(r),'filled',sum(bool(a['TR']) for a in r),'changed',sum(a['TR'] not in ('',a['EN']) for a in r))
def check_exact():
 import io
 from unittest.mock import patch
 count=0
 def check_bytes(self,data):
  nonlocal count
  assert self.is_file() and self.read_bytes()==data, self
  count+=1
  return len(data)
 original_xml=ET.ElementTree.write
 def check_xml(self,path,*args,**kwargs):
  f=io.BytesIO();original_xml(self,f,*args,**kwargs)
  expected=Path(path).read_bytes();actual=f.getvalue()
  if b'\r\n' in expected:actual=actual.replace(b'\n',b'\r\n')
  assert expected==actual,path
  return None
 with patch.object(Path,'write_bytes',check_bytes),patch.object(Path,'mkdir',lambda *a,**kw:None),patch.object(ET.ElementTree,'write',check_xml):build()
 print('URETIM HATA 0',count,'payload write checks, XML byte-exact')
if __name__=='__main__':
 import sys
 if '--check' in sys.argv:check_exact()
 else:build()

