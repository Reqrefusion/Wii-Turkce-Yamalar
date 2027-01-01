"""Independently verify native archive, metadata, every actual text record, exact untouched assets, fonts and actual FST targets."""
from res_codec import *
import argparse,xml.etree.ElementTree as ET
def fst_paths(data):
 count=struct.unpack_from('>I',data,8)[0];base=count*12;stack=[(count,'')];paths=set()
 for i in range(1,count):
  while i>=stack[-1][0]:stack.pop()
  word,off,size=struct.unpack_from('>III',data,i*12)
  j=base+(word&0xffffff);name=data[j:data.index(0,j)].decode('ascii')
  path=stack[-1][1]+'/'+name
  if word>>24:stack.append((size,path))
  else:paths.add(path)
 return paths
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);args=ap.parse_args();src=args.source
 b=(src/'loc/eng.res').read_bytes();outdir=ROOT/'yama/riivolution/SKUP78';new=(outdir/'files/loc/eng.res').read_bytes()
 base,di,arr,old,names=load(b);base2,di2,arr2,pp,names2=load(new)
 assert base==base2 and names==names2 and len(arr)==len(arr2)
 assert all(a[0]==z[0] and a[3:]==z[3:] for a,z in zip(arr,arr2))
 assert b[di+8+24*len(arr):]==new[di2+8+24*len(arr2):]
 assert repack(b,{})==b
 # All non-language members (including 2523 unchanged audio-envelope resources) must remain byte identical.
 for i,(a,d) in enumerate(zip(old,pp)):
  if arr[i][0]!=b'lua!' and i!=1:assert a==d,i
 # The index must retain each path/type relative pointer verbatim. Only target relative pointers relocate.
 assert len(old[1])==len(pp[1]);m=struct.unpack_from('>I',old[1])[0]
 assert old[1][:8]==pp[1][:8]
 for j in range(m):assert old[1][8+j*12:16+j*12]==pp[1][8+j*12:16+j*12]
 expected=tr_map(src);source_rows_expected=source_rows(src)
 changed=uses=0
 for name,(i,a) in files(b).items():
  k,z=files(new)[name];assert i==k
  aa=list(PAT.finditer(a));zz=list(PAT.finditer(z));assert len(aa)==len(zz)
  # Removing only the quoted text contents proves all Lua syntax and metadata are unchanged.
  mask=lambda x:PAT.sub(lambda m:m[0][:m.start(2)-m.start()]+m[0][m.end(2)-m.start():],x)
  assert mask(a)==mask(z),name
  for x,y in zip(aa,zz):
   assert (x[1],expected[x[2]])==(y[1],y[2]),(name,x[1])
   assert controls(x[2])==controls(y[2]);uses+=1;changed+=x[2]!=y[2]
 from font_native import build_fonts
 from font_dogrula import verify_fonts
 font_paths=set(build_fonts(ROOT,src))
 outputs={p:(outdir/'files'/p).read_bytes() for p in font_paths}
 verify_fonts(ROOT,src,outputs)
 home_paths={'wiihomebutton.res','wiihomebutton_eng.res'}
 from home_dogrula import verify_home
 verify_home(ROOT,src,{p:(outdir/'files'/p).read_bytes() for p in home_paths})
 from legal_dogrula import verify_legal
 legal_path='loc/eng/levels/legal.res';verify_legal((outdir/'files'/legal_path).read_bytes())
 from startup_dogrula import verify as verify_startup
 startup_path='wiistartup.res';verify_startup((outdir/'files'/startup_path).read_bytes())
 fst=fst_paths((src.parent/'sys/fst.bin').read_bytes())
 xml=ET.parse(ROOT/'yama/riivolution/SKUP78.xml').getroot()
 assert xml.find('id').get('game')=='SKUP'
 filesxml={x.get('disc'):x.get('external') for x in xml.findall('.//file')}
 assert set(filesxml)=={'/loc/eng.res',*('/'+x for x in font_paths|{legal_path,startup_path})}
 for disc,ext in filesxml.items():assert disc in fst and (ROOT/'yama/riivolution'/ext).is_file()
 print('HATA 0',len(expected),'benzersiz',uses,'native uses',changed,'değişen kullanım',sum(a!=z for a,z in expected.items()),'değişen benzersiz',len(filesxml),'FST files')
 for disc,ext in filesxml.items():
  d=(ROOT/'yama/riivolution'/ext).read_bytes();print(disc,len(d),hashlib.sha256(d).hexdigest())
if __name__=='__main__':main()


