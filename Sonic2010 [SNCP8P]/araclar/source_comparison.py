"""SNCP8P native XTB locale source comparison, CPK/U8 provenance, HOME SDK separate."""
import argparse,csv,hashlib,io,json,re,struct
from collections import Counter,defaultdict
from pathlib import Path
from colours_codec import cpk,layla,u8,xtb
from metin_parcala import ROOT,SOURCE
OUT=ROOT/'varliklar/source_comparison'
FST=SOURCE.parents[2]/'locale-audit/DATA/sys/fst.bin'
LOCALES={'e':'en','f':'fr','g':'de','i':'it','j':'ja','s':'es','x':'en-x'}
def sha(b):return hashlib.sha256(b).hexdigest()
def readcsv(path):
 with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csvbytes(rows):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows);return f.getvalue().encode('utf-8')
def ctl(t):
 return json.dumps([m.group(0) for m in re.finditer(r'@@c#[0-9a-fA-F]+\||@@|[\x00-\x1f\u0080-\u009f]|[①②]',t)],ensure_ascii=False,separators=(',',':'))
def fst_proof(raw,size):
 n=struct.unpack_from('>I',raw,8)[0];stack=[(n,'')];files=[]
 for i in range(1,n):
  while i>=stack[-1][0]:stack.pop()
  a,c,d=struct.unpack_from('>III',raw,i*12);o=n*12+(a&0xffffff);name=raw[o:raw.index(0,o)].decode('ascii');path=stack[-1][1]+'/'+name
  if a>>24:stack.append((d,path))
  else:files.append(dict(fst_id=i,path=path,data_offset=c,size=d))
 c=[x for x in files if x['path']=='/sonic2010_0.cpk'];assert len(c)==1 and c[0]['size']==size
 return files,c[0]
def source_rows(source,fst):
 canonical=[r for p in sorted((ROOT/'ceviri').glob('metin.csv')) for r in readcsv(p)]
 ids={r['EN']:r['ID'] for r in canonical};assert len(ids)==len(canonical)==651
 fs,fstcpk=fst_proof(fst.read_bytes(),source.stat().st_size)
 banks={};bank_copies=[];archive_copies=[];home_banks={};home_copies=[];aux=[];first={};cache={};names_inspected=set()
 with source.open('rb') as f:
  hdr,toc=cpk(f);assert len(toc)==3180
  f.seek(0);meta=f.read(hdr['ContentOffset']);toc_sha=sha(meta)
  for r in toc:
   n=r['FileName']
   is_text=bool(re.fullmatch(r'ev\d+_seq\.arc|warning\.arc|hint_stg_.\.arc',n))
   is_home=bool(re.fullmatch(r'hbm_.\.arc',n))
   is_other=bool(re.fullmatch(r'ui_name_entry_.\.arc',n))
   if not(is_text or is_home or is_other):continue
   names_inspected.add(n)
   f.seek(r['offset']);d=f.read(r['FileSize']);cs=sha(d);assert len(d)==r['FileSize']
   if cs not in cache:
    b=layla(d);assert len(b)==r['ExtractSize'];cache[cs]=(sha(b),[(p,o,l,node,b[o:o+l]) for p,o,l,node in u8(b) if p.endswith(('.xtb','.csv','.txt'))])
   ars,mem=cache[cs]
   archive_copies.append(dict(cpk_index=r['index'],directory=r['DirName'],archive=n,cpk_offset=r['offset'],packed_size=r['FileSize'],raw_size=r['ExtractSize'],compressed_sha256=cs,u8_sha256=ars))
   for p,o,l,node,b in mem:
    bs=sha(b)
    if p.endswith('.xtb'):
     group='hint_stg' if n.startswith('hint_stg') else n
     letter=n[-5] if n.startswith('hint_stg') else p[-5]
     assert letter in LOCALES
     locale=LOCALES[letter];k=(group,locale)
     parsed=xtb(b);keys=[x[:3] for x in parsed];assert len(keys)==len(set(keys))
     if k in banks:assert banks[k]['sha']==bs
     else:
      banks[k]={'raw':b,'sha':bs,'rows':parsed,'archive':n,'member':p}
      if locale=='en':
       for g,i,key,style,t,at,end in parsed:
        if t and t not in first:first[t]=(n,p,g,str(i),key,style)
     bank_copies.append(dict(logical_group=group,locale=locale,native_locale_code=letter,cpk_index=r['index'],directory=r['DirName'],archive=n,member=p,u8_member_node=node,u8_data_offset=o,bank_size=l,bank_sha256=bs,u8_sha256=ars,record_count=len(parsed)))
    elif is_home and p.endswith('.csv'):
     assert b[:2]==b'\xfe\xff';rows=list(csv.reader(io.StringIO(b[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
     assert len(rows)==4 and all(len(x)==10 for x in rows)
     if p in home_banks:assert home_banks[p][0]==bs
     else:home_banks[p]=(bs,rows)
     home_copies.append(dict(cpk_index=r['index'],archive=n,directory=r['DirName'],member=p,u8_member_node=node,u8_data_offset=o,bank_size=l,bank_sha256=bs,u8_sha256=ars))
    else:
     aux.append(dict(cpk_index=r['index'],archive=n,directory=r['DirName'],member=p,u8_data_offset=o,raw_size=l,raw_sha256=bs,classification='config_or_profanity_metadata_only'))
 assert len(first)==len(canonical) and set(first)==set(ids)
 for idx,r in enumerate(canonical):
  assert int(r['ID'])==idx and first[r['EN']]==tuple(r[k] for k in ('ARCHIVE','MEMBER','GROUP','INDEX','KEY','STYLE'))
 aligned=[];variant=[];group_inventory=[];differences=Counter();blank=Counter();marker_counts=Counter()
 for (group,locale),v in sorted(banks.items()):
  en=banks[group,'en'];base={x[:3]:x for x in en['rows']};current={x[:3]:x for x in v['rows']}
  assert set(base)==set(current) and [x[:3] for x in v['rows']]==[x[:3] for x in en['rows']]
  group_inventory.append(dict(logical_group=group,locale=locale,archive=v['archive'],member=v['member'],bank_sha256=v['sha'],bank_size=len(v['raw']),native_key_order_sha256=sha(json.dumps(list(current),ensure_ascii=False,separators=(',',':')).encode('utf-8')),record_count=len(current),empty_records=sum(not a[4] for a in current.values())))
  for n,(g,i,k,s,t,at,end) in enumerate(v['rows']):
   enr=base[g,i,k];r=v['raw'][at:end];bs,cs=struct.unpack_from('<II',r)
   assert bs==len(r)-8 and bs==cs*2 and r[8:]==t.encode('utf-16le')
   cid=ids[enr[4]] if enr[4] else ''
   classification='source_variant_only' if locale=='en-x' else 'native_aligned'
   row=dict(logical_group=group,locale=locale,archive=v['archive'],member=v['member'],ordinal=n,group=g,index=i,key=k,style=s,record_offset=at,value_offset=at+8,value_bytes=bs,utf16_units=cs,classification=classification,canonical_EN_id=cid,text=t,control_sequence=ctl(t),control_hex=';'.join(m.group(0).encode('utf-16le').hex() for m in re.finditer(r'@@c#[0-9a-fA-F]+\||@@|[\x00-\x1f\u0080-\u009f]|[①②]',t)),record_sha256=sha(r),value_sha256=sha(r[8:]),bank_sha256=v['sha'])
   (variant if locale=='en-x' else aligned).append(row)
   blank[locale]+=not t;differences[locale]+=t!=enr[4];marker_counts[locale]+=len(json.loads(row['control_sequence']))
 home=[];langs=['ja','en','de','fr','es','it','nl','zh-Hans','en-col8-region-unassigned','ko']
 for p,(bs,rows) in sorted(home_banks.items()):
  for j,row in enumerate(rows):
   for col,t in enumerate(row):home.append(dict(member=p,row=j,column=col,locale=langs[col],text=t,control_sequence=ctl(t),value_sha256=sha(t.encode('utf-16-be')),bank_sha256=bs))
 stats={'fst_files':len(fs),'cpk_entries':len(toc),'source_game_groups':len(set(x[0] for x in banks)),'logical_banks':len(banks),'physical_xtb_banks':len(bank_copies),'logical_aligned_records':len(aligned),'source_variant_only_records':len(variant),'physical_records':sum(x['record_count'] for x in bank_copies),'physical_EN_records':sum(x['record_count'] for x in bank_copies if x['locale']=='en'),'physical_en_x_records':sum(x['record_count'] for x in bank_copies if x['locale']=='en-x'),'unaligned_native_keys':0,'canonical_EN_unique':len(ids),'empty_logical_per_locale':dict(blank),'different_from_e_per_locale':dict(differences),'marker_count_per_locale':dict(marker_counts),'home_distinct_fields':len(home),'home_physical_csv_copies':len(home_copies),'home_physical_fields':len(home_copies)*40,'aux_metadata_copies':len(aux)}
 files={'native_aligned.csv':csvbytes(aligned),'native_variant_x.csv':csvbytes(variant),'native_bank_inventory.csv':csvbytes(group_inventory),'native_bank_copies.csv':csvbytes(bank_copies),'cpk_text_archive_copies.csv':csvbytes(archive_copies),'home_source_only.csv':csvbytes(home),'home_bank_copies.csv':csvbytes(home_copies),'aux_metadata.csv':csvbytes(aux)}
 manifest={'title':'SNCP8P','fst_sha256':sha(fst.read_bytes()),'cpk_fst_entry':fstcpk,'cpk_header_toc_sha256':toc_sha,'cpk_header_toc_bytes':len(meta),'scope':'Every event, warning, hint locale bank and HOME SDK CSV native source; username profanity/config metadata-only. Other raster U8 and media not copied, separate language scopes. English x has two Colour spelling variants, no definitive region label.','source_locales':LOCALES,'stats':stats,'files':{n:{'size':len(b),'sha256':sha(b)} for n,b in files.items()}}
 files['manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
 return files
def archive_check():
 m=json.loads((OUT/'manifest.json').read_text('utf-8'))
 for n,v in m['files'].items():
  b=(OUT/n).read_bytes();assert len(b)==v['size'] and sha(b)==v['sha256'],n
 can={r['ID']:r['EN'] for p in sorted((ROOT/'ceviri').glob('metin.csv')) for r in readcsv(p)}
 rows=readcsv(OUT/'native_aligned.csv')+readcsv(OUT/'native_variant_x.csv')
 en={(r['logical_group'],r['group'],r['index'],r['key']):r for r in rows if r['locale']=='en'}
 found=set()
 for r in rows:
  t=r['text'];raw=t.encode('utf-16le');assert len(raw)==int(r['value_bytes']) and len(raw)//2==int(r['utf16_units']) and sha(raw)==r['value_sha256']
  assert sha(struct.pack('<II',len(raw),len(raw)//2)+raw)==r['record_sha256'] and ctl(t)==r['control_sequence']
  assert ';'.join(x.encode('utf-16le').hex() for x in json.loads(r['control_sequence']))==r['control_hex']
  e=en[r['logical_group'],r['group'],r['index'],r['key']];cid=r['canonical_EN_id'];assert cid==e['canonical_EN_id']
  if cid:assert can[cid]==e['text'];found.add(cid)
  else:assert not e['text']
 assert found==set(can)
 assert len(rows)==m['stats']['logical_aligned_records']+m['stats']['source_variant_only_records']
 for r in readcsv(OUT/'home_source_only.csv'):assert sha(r['text'].encode('utf-16-be'))==r['value_sha256'] and ctl(r['text'])==r['control_sequence']
 print('HATA=0 SOURCE ARCHIVE',m['stats'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--fst',type=Path,default=FST);p.add_argument('--export',action='store_true');p.add_argument('--source-check',action='store_true');a=p.parse_args()
 if a.export or a.source_check:
  files=source_rows(a.source,a.fst)
  if a.export:
   OUT.mkdir(parents=True,exist_ok=True)
   for n,b in files.items():(OUT/n).write_bytes(b)
  else:
   for n,b in files.items():assert (OUT/n).read_bytes()==b,n
 archive_check()
if __name__=='__main__':main()
