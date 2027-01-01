"""Independent HOME source/member/locale and native glyph validation."""
import csv,io,hashlib,struct,json
from pathlib import Path
from home import ROOT,SOURCE,cmap_correct,decode,decode8,render,render8
import brfnt_tr as gfx
from PIL import Image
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
 return list(csv.reader(io.StringIO(b[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def validate_home(xml):
 hashes=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
 specs=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8',newline='')))
 labels=list(csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8')))
 assert len(hashes)==8 and len(specs)==17 and len(labels)==32
 folder=ROOT/'varliklar/home_native';plan=json.loads((folder/'home_plan.json').read_text(encoding='utf8'));assert plan['version']==1 and len(plan['labels'])==32 and len(plan['images'])==18 and len(plan['font']['glyphs'])==4
 home_files=[x for x in xml.findall('.//file') if x.get('disc')!='/GFXPAK.MIX']
 assert {x.get('disc') for x in home_files}=={'/MENU.MIX'}
 for x in home_files:assert x.get('external')=='RQ8E08/files'+x.get('disc')
 for path,digest in hashes.items():
  old=(SOURCE/path).read_bytes();new=(ROOT/'yama/riivolution/RQ8E08/files'/path).read_bytes()
  assert hashlib.sha256(old).hexdigest()==digest and old!=new
  if path.endswith('.csv'):
   a,b=table(old),table(new);rr=[x for x in specs if x['path']==path];assert len(a)==len(b)==len(rr)
   for i,(aa,bb,row) in enumerate(zip(a,b,rr)):
    assert str(i)==row['idx'] and aa[1]==row['EN'] and bb==aa[:1]+[row['TR']]+aa[2:]
   continue
  a,b=archive(old),archive(new);assert a.keys()==b.keys()
  ll={x['member']:x for x in labels if x['path']==path};changed=set()
  for k,v in a.items():
   name=k.rsplit('/',1)[-1];out=b[k]
   if name in ll:
    row=ll[name];assert hashlib.sha256(v).hexdigest()==row['sha'] and len(v)==len(out) and v[:64]==out[:64]
    fmt=struct.unpack_from('>I',v,24)[0];assert fmt in (0,1)
    link=plan['labels'][path+'|'+name];g=plan['images'][link['image']];assert link['source_archive_sha256']==digest and link['member']==k and g['source_sha256']==row['sha'] and g['TR']==row['TR'] and g['EN']==row['EN']
    h,w,_,off=struct.unpack_from('>HHII',v,20);assert g['size']==[w,h] and g['format']==fmt and v[:off]==out[:off] and out!=v
    with Image.open(folder/g['mask']) as im:
     assert im.format=='PNG' and im.mode=='L' and im.size==(w,h);p=off
     if fmt==0:
      for y in range(0,h,8):
       for x in range(0,w,8):
        for yy in range(8):
         for xx in range(0,8,2):assert (out[p]>>4)*17==im.getpixel((x+xx,y+yy)) and (out[p]&15)*17==im.getpixel((x+xx+1,y+yy));p+=1
     else:
      for y in range(0,h,4):
       for x in range(0,w,8):
        for yy in range(4):
         for xx in range(8):
          if x+xx<w and y+yy<h:assert out[p]==im.getpixel((x+xx,y+yy))
          else:assert out[p]==v[p]
          p+=1
     assert p==len(out)
    changed.add(name)
   elif v[:4]==b'RFNT' and path.endswith('homeBtn_ENG.arc'):
    ca,_=cmap_correct(v);cb,_=cmap_correct(out);assert all(cb[c]==gid for c,gid in ca.items())
    need={ord(c) for row in specs for c in row['TR'] if c not in '\r\n'}
    assert need<=set(cb) and len(cb)-len(ca)==4
    fa,fb=gfx.Font(v),gfx.Font(out);fa.cmap=ca;fb.cmap=cb
    for gid in set(ca.values()):assert fa.matris(gid)==fb.matris(gid) and fa.metrik(gid)==fb.metrik(gid)
    assert all(any(map(any,fb.matris(gid))) for c,gid in cb.items() if c not in ca)
    f=plan['font'];assert f['source_sha256']==hashlib.sha256(v).hexdigest() and f['size']==[fa.cw,fa.ch] and f['source_sheets']==fa.sheets and f['source_fmt']==fa.fmt
    for q in f['glyphs']:
     gid=cb[ord(q['char'])];donor=ca[ord(q['donor'])];assert gid==q['gid'] and donor==q['donor_gid'] and list(fb.metrik(gid))==q['metric'] and fa.metrik(donor)==fb.metrik(gid) and hashlib.sha256(bytes(x for row in fa.matris(donor) for x in row)).hexdigest()==q['source_donor_sha256']
     with Image.open(folder/q['mask']) as im:
      assert im.format=='PNG' and im.mode=='L' and im.size==(fb.cw,fb.ch) and im.tobytes()==bytes(v*17 for row in fb.matris(gid) for v in row)
   else: assert v==out,(path,k)
  assert changed==ll.keys()
 print('HOME HATA 0: 17 EN prompts, 32 physical native labels, 4 RFNT glyphs x2; non-English fields, original glyphs and other members exact.')
