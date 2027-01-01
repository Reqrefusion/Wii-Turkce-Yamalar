from ssf_codec import *
from font_native import verify_fonts
import dol_native
import raster_native,raster_dogrula
from yama_uret import translations,FILES,OUT
import xml.etree.ElementTree as ET
def check():
 m,r=translations();cnt=0;fcount=0
 for name,ids in TARGETS.items():
  d=(S/name).read_bytes();p=(FILES/'art'/name).read_bytes()
  a=entries(d);b=entries(p);assert len(a)==len(b);assert len(p)==u(p,24)
  assert d[:24]==p[:24]
  assert d[28+16*len(a):a[0][1]]==p[28+16*len(b):b[0][1]]
  for i,((typ,o,l,meta),(typ2,O,L,meta2)) in enumerate(zip(a,b)):
   assert (typ,meta)==(typ2,meta2);assert O%2048==0
   assert not any(p[O+L:b[i+1][1] if i+1<len(b) else len(p)])
   old=d[o:o+l];new=p[O:O+L]
   if i in ids:
    ss,base,end,tail=textlist(old);tt,base2,end2,tail2=textlist(new,'cp1254')
    assert tt==[m[s] for s in ss];assert tail==tail2 and base==base2
    assert old[:12]==new[:12] and old[16:0x38]==new[16:0x38]
    cnt+=len(ss)
   elif name=='gameart.ssf' and i==0:
    tmp=bytearray(d);assert len(old)==len(new);tmp[o:o+l]=new
    fcount=verify_fonts(d,bytes(tmp))
   elif raster_native.target_rows(name,i):
    raster_dogrula.verify_member(name,i,old,new)
   else:assert old==new,(name,i)
 for name in KRYPT:
  d=(S/name).read_bytes();p=(FILES/'art'/name).read_bytes()
  ss=krypt_rows(d);assert krypt_rows(p,'cp1254')==[m[s] for s in ss];cnt+=len(ss)
  for i in range(300):
   a=struct.unpack_from('>8I',d,i*32);b=struct.unpack_from('>8I',p,i*32)
   assert all(a[j]==b[j] for j in (0,1,2,3,5,6))
 d=dol_native.D.read_bytes();n=dol_native.verify(d,(FILES/'mk7.dol').read_bytes())
 # independent disk filesystem tree
 fst=(S.parent.parent/'sys/fst.bin').read_bytes();num=u(fst,8);names=fst[num*12:];stack=[(num,'')];paths=set()
 for i in range(1,num):
  while i>=stack[-1][0]:stack.pop()
  h,o,l=struct.unpack_from('>3I',fst,i*12);s=names[h&0xffffff:].split(b'\0',1)[0].decode('ascii')
  path=stack[-1][1]+'/'+s
  if h>>24:stack.append((l,path))
  else:paths.add(path)
 x=ET.parse(OUT/'RKMP5D.xml').getroot();out=set()
 for e in x.findall('patch/file'):
  name=e.attrib['disc'];assert name in paths,name
  if name=='/art/screen_engine.ssf' or e.attrib['external'].startswith('RKMP5D/parts/dlg_'):continue
  assert e.attrib['external']=='RKMP5D/files'+name
  assert (FILES/name.lstrip('/')).is_file();out.add(name)
 assert out=={'/'+f.relative_to(FILES).as_posix() for f in FILES.rglob('*') if f.is_file()}
 from screen_dogrula import verify_screen
 verify_screen(x,OUT)
 from mk_home import validate_home_xml
 validate_home_xml(OUT)
 import strap_dogrula
 strap_dogrula.verify_file(FILES)
 assert cnt==sum(int(a['occ']) for a in r);print('HATA 0',len(r),'unique',cnt,'physical',n,'DOL',fcount,'glyphs',len(out)+1,'FST paths')
 print('Reviewed',sum(bool(a['TR']) for a in r),'Changed',sum(a['TR'] not in ('',a['EN']) for a in r))
if __name__=='__main__':check()

