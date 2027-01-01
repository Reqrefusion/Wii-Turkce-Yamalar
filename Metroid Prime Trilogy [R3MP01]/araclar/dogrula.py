"""Independently re-read all output resource tables, texts, original other languages and untouched resources."""
from pak_codec import *
from home_dogrula import verify_home, SOURCE as HOME_SOURCE, PATHS as HOME_PATHS
import xml.etree.ElementTree as ET
def verify():
 mapping,rows=catalog();y=ROOT/'yama/riivolution';base=y/'R3MP01/files';disk=fst_paths()
 xml=ET.parse(y/'R3MP01.xml');files={x.attrib['disc'][1:]:x.attrib['external'] for x in xml.findall('./patch/file')}
 assert files and all('/'+x in disk and v=='R3MP01/files/'+x for x,v in files.items())
 generated={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}
 assert set(files)=={p for p in generated if not p.startswith('fe/')}
 assert generated-set(files)=={'fe/GuiDVD.PAK','fe/GuiNAND.PAK','fe/MiscData.pak','fe/rhbm/homeBtn_ENG.arc'}
 # Devre dışı bırakılan başlatıcı dosyalarını da bağımsız doğrula.
 files={path:'R3MP01/files/'+path for path in generated}
 home={p:(base/p).read_bytes() for p in HOME_PATHS};assert set(home)<=set(files)
 print('HOME HATA 0',verify_home(ROOT,HOME_SOURCE,home))
 pakfiles=set(files)-set(home)
 from title_native import rows as title_rows
 from title_dogrula import verify as verify_title
 title_keys={(r['pak'],int(r['member'])) for r in title_rows()};title_changes={}
 fontchanges={};count=uses=changed=0
 for path in set(PAKS)|pakfiles:
  b=(S/path).read_bytes();out=(base/path).read_bytes() if path in files else b
  oi=package(b);ni=package(out);assert oi[:4]==ni[:4] and oi[5]==ni[5] and len(oi[4])==len(ni[4]),path
  for i,(r,t) in enumerate(zip(oi[4],ni[4])):
   assert r[1:3]==t[1:3],(path,i)
   a=b[oi[2]+r[4]:oi[2]+r[4]+r[3]];z=out[ni[2]+t[4]:ni[2]+t[4]+t[3]]
   if r[1]==b'STRG':
    d=extract_member(b,oi,i);q=extract_member(out,ni,i);old=parse_strg(d);new=parse_strg(q);assert old[:3]==new[:3]
    for (lang,ss,raw),(lang2,ts,raw2) in zip(old[-1],new[-1]):
     assert lang==lang2
     exp=[mapping.get(s,s) for s in ss] if lang=='ENGL' else ss
     assert exp==ts,(path,i,lang)
     if lang!='ENGL':assert raw==raw2,(path,i,lang)
     else:
      uses+=len(ss);changed+=sum(s!=t for s,t in zip(ss,ts))
    count+=1
   elif (path,i) in title_keys:
    assert a!=z and r[1]==b'TXTR'
    title_changes[path,i]=extract_member(out,ni,i)
   elif a!=z or r[0]!=t[0]:
    assert r[1] in (b'FONT',b'TXTR'),(path,i,r[1])
    fontchanges.setdefault(path,{})[i]=extract_member(out,ni,i)
 print('TITLE HATA 0',verify_title(patched=title_changes))
 if fontchanges:
  import font_native
  print('native fonts',font_native.verify_fonts(ROOT,S,fontchanges))
 print('PAK',len(pakfiles),'STRG',count,'uses',uses,'changes',changed,'pending',sum(bool(r['EN'].strip()) and not bool(r['TR']) for r in rows),'HATA 0')
if __name__=='__main__':verify()
