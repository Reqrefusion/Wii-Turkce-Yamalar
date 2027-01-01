from dict_codec import *
from font_native import EN,LIB,verify,donor_font,CHARS
from yama_uret import OUT,FILES
from home_dogrula import verify_home
from gfx_labels_dogrula import verify_gfx
import xml.etree.ElementTree as E
def check():
 m,r=translations();total=0;changed=0
 for name in TARGETS:
  old=(S/name).read_bytes();new=(FILES/name).read_bytes()
  st,n,fields,a,rr=parse(old,name);St,N,F,b,ss=parse(new,name)
  assert st==St and fields==F and len(rr)==len(ss) and N>=n
  hdr=bytearray(new[:st])
  for p in fields:hdr[p:p+4]=old[p:p+4]
  assert hdr==old[:st]
  copy=bytearray(b[:n])
  for (i,h,q,s),(I,H,Q,t) in zip(rr,ss):
   assert (i,h)==(I,H) and m[s]==t
   if s==t:assert q==Q
   else:
    assert Q>=n
    pos=24+12*i
    copy[pos:pos+4]=a[pos:pos+4];changed+=1
  assert bytes(copy)==a
  total+=len(rr)
 en=(S/EN).read_bytes();lib=(S/LIB).read_bytes()
 from font_native import patch as legacy_patch
 from font_repair import verify as verify_repair
 legacy=legacy_patch(en,lib);assert verify(en,lib,legacy)==24
 f=verify_repair(en,legacy,(FILES/EN).read_bytes(),(FILES/LIB).read_bytes())
 assert all(all(ord(c) in g[3] for c in CHARS) for g in donor_font(en).values())
 from native_inputs import plan as native_plan
 for name,g in donor_font(en).items():
  p=native_plan()['gfx_font']['faces'][name.hex()]['placeholder_proof'];missing_shape=g[3][ord('Ğ')][0]
  assert sum(v[0]==missing_shape for v in g[3].values())==p['shared_native_codepoint_count']==515
 print('FONT VISUAL AUDIT: 10 legacy source placeholder glyphs replaced with distinct native glyphs in both English donor and shared library; two genuine source dotless i preserved per file')
 # Independently verify exact FST disc path matching.
 fst=(S.parent/'sys/fst.bin').read_bytes();num=u(fst,8,'>');names=fst[num*12:];paths=set();stack=[(num,'')]
 for i in range(1,num):
  while i>=stack[-1][0]:stack.pop()
  op,o,l=struct.unpack_from('>3I',fst,i*12);s=names[op&0xffffff:].split(b'\0',1)[0].decode('utf8')
  name=stack[-1][1]+'/'+s
  if op>>24:stack.append((l,name))
  else:paths.add(name)
 x=E.parse(OUT/'SEMP4Q.xml').getroot();out=set()
 for e in x.findall('patch/file'):
  name=e.attrib['disc'];assert name in paths,name
  assert e.attrib['external']=='SEMP4Q/files'+name
  assert (FILES/name.lstrip('/')).is_file();out.add(name)
 assert out=={'/'+f.relative_to(FILES).as_posix() for f in FILES.rglob('*') if f.is_file()}
 h=verify_home(ROOT,S.parent,{'/files/'+name:(FILES/name).read_bytes() for name in ('Nintendo/HomeButton2/home.csv','Nintendo/HomeButton2/home_nosave.csv','Nintendo/HomeButton2/homeBtn_ENG.arc')})
 gfxnames={row['asset'] for row in csv.DictReader((ROOT/'ceviri/gfx_labels.csv').open(encoding='utf-8-sig',newline=''))}
 g=verify_gfx(ROOT,S,{name:(FILES/name).read_bytes() for name in gfxnames})
 from controls_dogrula import verify_graphics
 verify_graphics(OUT,out)
 assert total==sum(int(a['occ']) for a in r)
 print('HATA 0',len(r),'unique',total,'physical',changed,'physical changed',f,'repaired native donor/library glyph copies',len(out),'FST paths')
 print('Reviewed',sum(bool(a['TR']) for a in r),'Changed',sum(a['TR'] not in ('',a['EN']) for a in r))
if __name__=='__main__':check()

