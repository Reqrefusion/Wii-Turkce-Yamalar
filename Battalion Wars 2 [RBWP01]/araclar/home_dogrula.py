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
def restore_archive(old,new,allowed):
    # Restore precisely the proven changed source member bytes and RFNT relocation
    # fields. All original padding, node/name headers and unrelated raw bytes must
    # then compare byte-for-byte, independent of archive producer relocation.
    root=struct.unpack_from('>I',old,4)[0];count=struct.unpack_from('>I',old,root+8)[0];pool=root+12*count
    assert new[:root]==old[:root] and struct.unpack_from('>I',new,root+8)[0]==count
    restored=bytearray(new);font=None
    for i in range(1,count):
        p=root+12*i;t,o,n=struct.unpack_from('>III',old,p);nt,no,nn=struct.unpack_from('>III',new,p)
        assert t==nt
        if t>>24:assert (o,n)==(no,nn);continue
        k=pool+(t&0xffffff);name=old[k:old.index(0,k)].decode('ascii')
        if name in allowed:
            assert n==nn;restored[no:no+nn]=old[o:o+n]
        elif old[o:o+4]==b'RFNT' and nn!=n:
            assert font is None and o==no;font=(i,o,n,nn)
        else:assert n==nn
    delta=0
    if font:
        i,o,n,nn=font;oldend=o+(n+31)//32*32;newend=o+(nn+31)//32*32;delta=newend-oldend
        assert delta>0 and not any(new[o+nn:newend])
        restored[o:newend]=old[o:oldend]
    for i in range(1,count):
        p=root+12*i;t,o,n=struct.unpack_from('>III',old,p);nt,no,nn=struct.unpack_from('>III',new,p)
        if t>>24:continue
        assert no==o+(delta if font and o>=oldend else 0)
        struct.pack_into('>II',restored,p+4,o,n)
    assert bytes(restored)==old
def table(b):
 assert b[:2] in (b'\xfe\xff',b'\xff\xfe')
 codec='utf-16be' if b[:2]==b'\xfe\xff' else 'utf-16le'
 return list(csv.reader(io.StringIO(b[2:].decode(codec),newline=''),delimiter='\t'))
def validate_home(xml,fpaths):
 hashes=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
 specs=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8',newline='')))
 labels=list(csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8')))
 assert len(hashes)==6 and len(specs)==16 and len(labels)==29
 home_files=[x for x in xml.findall('.//file') if x.get('disc').startswith(('/Data/HomeButton2/','/Data/HomeButton3/'))]
 assert {x.get('disc') for x in home_files}=={'/'+x for x in hashes} and len(home_files)==6
 for x in home_files:assert x.get('external')=='RBWP01/files'+x.get('disc')
 total=0;glyphs=0;members=0
 for path,digest in hashes.items():
  old=(SOURCE/path).read_bytes();new=(ROOT/'yama/riivolution/RBWP01/files'/path).read_bytes()
  assert hashlib.sha256(old).hexdigest()==digest and old!=new and len(old)==fpaths['/'+path]
  total+=len(new)
  if path.endswith('.csv'):
   assert old[:2]==new[:2]
   codec='utf-16be' if old[:2]==b'\xfe\xff' else 'utf-16le'
   a,b=table(old),table(new);rr=[x for x in specs if x['path']==path];assert len(a)==len(b)
   assert len(rr)==(1 if path.endswith('network.csv') else len(a))
   rebuilt=old[2:].decode(codec);by_idx={int(r['idx']):r for r in rr};assert len(by_idx)==len(rr)
   for i,(aa,bb) in enumerate(zip(a,b)):
    if i not in by_idx:assert aa==bb;continue
    row=by_idx[i];assert aa[1]==row['EN'] and bb==aa[:1]+[row['TR']]+aa[2:]
    token='"'+row['EN']+'"';assert token in rebuilt;rebuilt=rebuilt.replace(token,'"'+row['TR']+'"',1)
   assert old[:2]+rebuilt.encode(codec)==new
   continue
  a,b=archive(old),archive(new);assert a.keys()==b.keys();members+=len(a)
  ll={x['member']:x for x in labels if x['path']==path};changed=set()
  for k,v in a.items():
   name=k.rsplit('/',1)[-1];out=b[k]
   if name in ll:
    row=ll[name];assert hashlib.sha256(v).hexdigest()==row['sha'] and len(v)==len(out) and v[:64]==out[:64]
    fmt=struct.unpack_from('>I',v,24)[0];assert fmt in (0,1)
    assert out==(render if fmt==0 else render8)(v,row['TR']) and out!=v
    changed.add(name)
   elif v[:4]==b'RFNT' and path.endswith('homeBtn_ENG.arc'):
    ca,_=cmap_correct(v);cb,_=cmap_correct(out);assert all(cb[c]==gid for c,gid in ca.items())
    need={ord(c) for row in specs for c in row['TR'] if c not in '\r\n'}
    assert need<=set(cb) and len(cb)-len(ca)==4;glyphs+=4
    fa,fb=gfx.Font(v),gfx.Font(out);fa.cmap=ca;fb.cmap=cb
    for gid in set(ca.values()):assert fa.matris(gid)==fb.matris(gid) and fa.metrik(gid)==fb.metrik(gid)
    assert all(any(map(any,fb.matris(gid))) for c,gid in cb.items() if c not in ca)
   else: assert v==out,(path,k)
  assert changed==ll.keys()
  restore_archive(old,new,changed)
 print('HOME HATA 0: 16 EN prompts, 29 physical native labels,',glyphs,'RFNT glyphs,',members,'U8 members; non-English fields, BOM/format, original glyphs and other members exact;',total,'B')
 return total
