"""STKE08 source text inventory: native FST/FPK identities, exact SEQ slots and HOME auxiliary locales."""
import argparse,csv,hashlib,io,json,re,struct
from collections import Counter
from pathlib import Path
from gorsel_yama_uret import ROOT,WORK,members,prs

OUT=ROOT/'varliklar/source_comparison'
OP=b'\x2c\xbe\0\0'
def sha(x):return hashlib.sha256(x).hexdigest()
def readcsv(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csvbytes(rows):
 assert rows
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 return f.getvalue().encode('utf-8')
def fst_entries(b):
 n=struct.unpack_from('>I',b,8)[0];stack=[(n,'')];out={}
 for i in range(1,n):
  while i>=stack[-1][0]:stack.pop()
  a,c,d=struct.unpack_from('>III',b,i*12);off=n*12+(a&0xffffff);name=b[off:b.index(0,off)].decode('ascii');p=stack[-1][1]+'/'+name
  if a>>24:stack.append((d,p))
  else:out[p]=(i,c,d)
 return out
def controls(t):
 return ';'.join(hex(ord(c)) for c in t if ord(c)<32 or c in '①②')
def produce(src,extra):
 fst=(src.parent/'sys/fst.bin').read_bytes();efst=extra.parent/'sys/fst.bin'
 if efst.exists():assert efst.read_bytes()==fst
 fs=fst_entries(fst)
 canonical={(r['fpk'],int(r['member']),int(r['offset'],0)):r for r in readcsv(ROOT/'ceviri/seq_inceleme.csv')}
 homes={(int(r['member']),int(r['row'])):r for r in readcsv(ROOT/'ceviri/home.csv')}
 seq=[];home=[];inventory=[];containers=[];graphic=[];src_counts=Counter();cache={};seen=set();japanese=[]
 for path,(fi,disc_off,disc_size) in sorted(fs.items()):
  if not path.endswith('.fpk'):continue
  rel=path[1:];p=src/rel
  if not p.is_file():p=extra/rel
  assert p.is_file(),rel
  b=p.read_bytes();assert len(b)==disc_size
  containers.append(dict(fst_id=fi,path=rel,size=len(b),sha256=sha(b)))
  for i,name,o,s,r in members(b):
   ext=Path(name).suffix.lower();src_counts[ext]+=1
   assert o+s<=len(b)
   if '/jp/' in name:
    japanese.append(dict(fpk=rel,member=i,name=name,raw_size=r,compressed_sha256=sha(b[o:o+s]),classification='jp-named graphic resource, language not established'))
   if ext not in ('.seq','.csv'):continue
   comp=b[o:o+s];cs=sha(comp)
   k=(cs,r)
   if k not in cache:cache[k]=prs(comp,r)[0] if r else b''
   raw=cache[k];rs=sha(raw)
   if ext=='.seq':
    offsets=[m.end() for m in re.finditer(re.escape(OP),raw)]
    inventory.append(dict(fst_id=fi,fpk=rel,member=i,name=name,member_offset=o,compressed_size=s,raw_size=r,compressed_sha256=cs,raw_sha256=rs,opcode_count=len(offsets)))
    for po in offsets:
     en=raw[po:raw.index(0,po)];end=(po+len(en)+4)//4*4;slot=raw[po:end];cap=end-po-1
     key=(rel.removeprefix('fpack/'),i,po);record=canonical.get(key)
     if record:
      assert record['name']==name and record['raw_sha256']==rs
      assert int(record['capacity'])==cap and en==record['EN'].encode('ascii') and slot==en+b'\0'*(cap+1-len(en))
      seen.add(key);kind='canonical_'+record['kind'];literal=record['EN'];locale='en' if record['kind']=='metin' else 'not-language-control'
     else:
      # The additional mini-demo is gameplay bytecode metadata only. No new content expansion.
      technical=name=='mini/022/sht/demo.seq'
      kind='source_only_gameplay_proof' if technical else 'source_only_ordinary_EN';literal='' if technical else en.decode('ascii');locale='not-assigned' if technical else 'en'
     seq.append(dict(fst_id=fi,fpk=rel,member=i,name=name,offset=hex(po),capacity=cap,opcode=OP.hex(),classification=kind,locale=locale,text=literal,slot_sha256=sha(slot),slot_bytes=len(slot),nul_padding=len(slot)-len(en),control_hex=controls(literal),raw_sha256=rs))
   else:
    assert rel=='fpack/cmn/0000.fpk' and raw[:2]==b'\xfe\xff'
    rows=list(csv.reader(io.StringIO(raw[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
    langs=['ja','en','de','fr','es','it','nl','zh-Hans','en-col8-region-unassigned','ko']
    for j,row in enumerate(rows):
     c=homes[i,j];assert c['source_sha256']==rs and row[1]==c['EN']
     for col,t in enumerate(row):
      home.append(dict(fst_id=fi,fpk=rel,member=i,name=name,row=j,column=col,locale=langs[col],text=t,control_hex=controls(t),value_sha256=sha(t.encode('utf-16-be')),raw_sha256=rs))
 assert seen==set(canonical)
 for ordinal,r in enumerate(readcsv(ROOT/'ceviri/gorseller.csv')):
  hashes=dict(x.split('=',1) for x in r['sha256'].split(';'))
  for target in r['targets'].split(';'):
   rel,idx=target.split('@');assert '/'+rel in fs
   graphic.append(dict(canonical_row=ordinal,locale='en-graphic-label',group=r['group'],native_path=r['path'],fpk=rel,member=idx,source_sha256=hashes[target],text=r['EN']))
 files={'seq_source.csv':csvbytes(seq),'seq_inventory.csv':csvbytes(inventory),'fpk_inventory.csv':csvbytes(containers),'home_source_only.csv':csvbytes(home),'graphic_source_proof.csv':csvbytes(graphic),'jp_resource_inventory.csv':csvbytes(japanese)}
 stats={'fst_files':len(fs),'fpk_files':len(containers),'non_fpk_extensions':dict(Counter(Path(p).suffix for p in fs if not p.endswith('.fpk'))),'member_extensions':dict(src_counts),'seq_physical_members':len(inventory),'seq_empty_members':sum(int(x['raw_size'])==0 for x in inventory),'seq_opcode_rows':len(seq),'seq_classification':dict(Counter(x['classification'] for x in seq)),'home_fields':len(home),'graphic_physical':len(graphic),'jp_named_resources':len(japanese)}
 manifest={'title':'STKE08','fst_sha256':sha(fst),'source_native_game_locale':'en; no aligned secondary lexical SEQ bank found, region USA','scope':'All FST FPK members inventoried; audio and video untouched, raster locale name not treated as language identity. HOME SDK auxiliary separate.','stats':stats,'files':{k:{'size':len(v),'sha256':sha(v)} for k,v in files.items()}}
 files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
 return files
def archive_check():
 m=json.loads((OUT/'manifest.json').read_text('utf-8'))
 for k,v in m['files'].items():
  raw=(OUT/k).read_bytes();assert len(raw)==v['size'] and sha(raw)==v['sha256'],k
 seq=readcsv(OUT/'seq_source.csv');canon={(r['fpk'],r['member'],r['offset']):r for r in readcsv(ROOT/'ceviri/seq_inceleme.csv')}
 found=set()
 for x in seq:
  if x['classification']=='source_only_ordinary_EN':
   assert sha(x['text'].encode('ascii')+b'\0'*int(x['nul_padding']))==x['slot_sha256']
   continue
  if not x['classification'].startswith('canonical_'):continue
  k=(x['fpk'].removeprefix('fpack/'),x['member'],x['offset']);r=canon[k];found.add(k)
  assert x['text']==r['EN'] and x['raw_sha256']==r['raw_sha256'] and x['capacity']==r['capacity']
  assert sha(x['text'].encode('ascii')+b'\0'*int(x['nul_padding']))==x['slot_sha256']
 assert found==set(canon)
 home=readcsv(OUT/'home_source_only.csv')
 for x in home:assert sha(x['text'].encode('utf-16-be'))==x['value_sha256'] and controls(x['text'])==x['control_hex']
 assert len(seq)==m['stats']['seq_opcode_rows'] and len(home)==m['stats']['home_fields']
 print('HATA=0 SOURCE ARCHIVE',m['stats'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=WORK/'kaynak/files');p.add_argument('--extra',type=Path,default=WORK/'locale-audit/files');p.add_argument('--export',action='store_true');p.add_argument('--source-check',action='store_true');a=p.parse_args()
 if a.export or a.source_check:
  files=produce(a.source,a.extra)
  if a.export:
   OUT.mkdir(parents=True,exist_ok=True)
   for k,b in files.items():(OUT/k).write_bytes(b)
  else:
   for k,b in files.items():assert (OUT/k).read_bytes()==b,k
 archive_check()
if __name__=='__main__':main()
