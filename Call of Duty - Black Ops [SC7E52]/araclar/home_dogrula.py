"""Independent HOME source/member/locale and native glyph validation."""
import csv,io,hashlib,struct,json
from pathlib import Path
from home import ROOT,SOURCE,cmap_correct,decode,decode8,render,render8
import brfnt_tr as gfx
def archive(b):
 assert b[:4]==bytes.fromhex('55aa382d');root=struct.unpack_from('>I',b,4)[0];count=struct.unpack_from('>I',b,root+8)[0];pool=root+12*count
 stack=[(count,'')];out={}
 for i in range(1,count):
  while i>=stack[-1][0]:stack.pop()
  t,o,n=struct.unpack_from('>III',b,root+i*12);pos=pool+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii');path=stack[-1][1]+'/'+name
  if t>>24:stack.append((n,path));continue
  assert o+n<=len(b) and path not in out;out[path]=b[o:o+n]
 return out
def table(b):
 assert b[:2]==b'\xfe\xff'
 raw=b.replace(b'\r\n',b'\n');assert raw.replace(b'\n',b'\r\n')==b
 return list(csv.reader(io.StringIO(raw[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def validate_home(xml):
 hashes=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
 specs=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8',newline='')))
 labels=list(csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8')))
 assert len(hashes)==8 and len(specs)==17 and len(labels)==32
 home_files=[x for x in xml.findall('.//file') if x.get('disc').startswith('/hbm/')]
 assert {x.get('disc') for x in home_files}=={'/'+x for x in hashes} and len(home_files)==len(hashes)
 fst=set((ROOT.parent/'raporlar/dosya-listeleri/SC7E52.txt').read_text(encoding='utf-8-sig').splitlines())
 for x in home_files:assert x.get('external')=='SC7E52/files'+x.get('disc') and 'DATA/files'+x.get('disc') in fst
 for path,digest in hashes.items():
  old=(SOURCE/path).read_bytes();new=(ROOT/'yama/riivolution/SC7E52/files'/path).read_bytes()
  assert hashlib.sha256(old).hexdigest()==digest and old!=new
  if path.endswith('.csv'):
   a,b=table(old),table(new);rr=[x for x in specs if x['path']==path];assert len(a)==len(b)==len(rr)
   proof=old
   for i,(aa,bb,row) in enumerate(zip(a,b,rr)):
    assert str(i)==row['idx'] and aa[1]==row['EN'] and bb==aa[:1]+[row['TR']]+aa[2:]
    before=('\"'+row['EN']+'\"').encode('utf-16be').replace(b'\n',b'\r\n');after=('\"'+row['TR']+'\"').encode('utf-16be').replace(b'\n',b'\r\n');assert before in proof;proof=proof.replace(before,after,1)
   assert proof==new,'Raw CSV bytes outside English field changed'
   continue
  a,b=archive(old),archive(new);assert a.keys()==b.keys()
  ll={x['member']:x for x in labels if x['path']==path};changed=set()
  for k,v in a.items():
   name=k.rsplit('/',1)[-1];out=b[k]
   if name in ll:
    row=ll[name];assert hashlib.sha256(v).hexdigest()==row['sha'] and len(v)==len(out) and v[:64]==out[:64]
    fmt=struct.unpack_from('>I',v,24)[0];assert fmt in (0,1)
    from home_work import label_image,generated
    if generated():assert out==(render if fmt==0 else render8)(v,row['TR']) and out!=v
    else:assert list((decode if fmt==0 else decode8)(out).getdata())==label_image(v,path,name,row['TR']) and out!=v
    changed.add(name)
   elif v[:4]==b'RFNT' and path.endswith('homeBtn_ENG.arc'):
    ca,_=cmap_correct(v);cb,_=cmap_correct(out);assert all(cb[c]==gid for c,gid in ca.items())
    need={ord(c) for row in specs for c in row['TR'] if c not in '\r\n'}
    assert need<=set(cb) and len(cb)-len(ca)==4
    fa,fb=gfx.Font(v),gfx.Font(out);fa.cmap=ca;fb.cmap=cb
    for gid in set(ca.values()):assert fa.matris(gid)==fb.matris(gid) and fa.metrik(gid)==fb.metrik(gid)
    assert all(any(map(any,fb.matris(gid))) for c,gid in cb.items() if c not in ca)
    from home_work import glyph_matrix,generated
    for c,gid in cb.items():
     if c not in ca and not generated():
      donor=ca[ord({'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(c)])]
      assert fb.matris(gid)==glyph_matrix(v,fa,chr(c),donor,gid) and fb.metrik(gid)==fa.metrik(donor)
   else: assert v==out,(path,k)
  assert changed==ll.keys()
 print('HOME HATA 0: 17 EN prompts, 32 physical native labels, 4 RFNT glyphs x2; non-English fields, original glyphs and other members exact.')

if __name__=="__main__":
 import xml.etree.ElementTree as ET
 validate_home(ET.parse(ROOT/"yama/riivolution/SC7E52.xml").getroot())
