"""Native source locale identity audit; graphics metadata only, no original graphics copied."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,re
import stpl
ROOT=stpl.ROOT;OUT=ROOT/'ceviri';BASE=Path.home()/'AppData/Local/Temp/opencode/wii/RMAP01'
SOURCE=BASE/'kaynak/files';SAMPLE=BASE/'locale-audit/files'
LOCALES={'noaeng':('EN','Main Menu','Options'),'noafra':('FR','Menu principal','Options'),'noaspa':('ES','Menú principal','Opciones'),'noeeng':('EN','Main Menu','Options'),'noefra':('FR','Menu principal','Options'),'noeger':('DE','Hauptmenü','Optionen'),'noeita':('IT','Menu Principale','Opzioni'),'noespa':('ES','Menú principal','Opciones')}
def sha(d):return hashlib.sha256(d).hexdigest()
def read_csv(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def csv_data(rows):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode('utf-8')
def locname(s):
 p=s.split('/')
 if p[0].startswith('grp_') and p[0][4:] in LOCALES:return p[0][4:],'grp','/'.join(p[1:])
 if p[0]=='textures_l10n' and p[1] in LOCALES:return p[1],'textures_l10n','/'.join(p[2:])
 return '','common_graphics',s
def sourcepath(bank):
 p=SOURCE/bank
 if p.is_file():return p
 p=SAMPLE/bank
 if p.is_file():return p
 return None
def home_rows():
 rows=[];meta=[];hashes={r['member']:r['source_sha256']for r in read_csv(OUT/'home.csv')};cols=('JP','EN','DE','FR','ES','IT','NL','ZH','EN_variant','KO')
 for d in ('HomeButton2','HomeButton3'):
  for idx,n in enumerate(('home.csv','home_nosave.csv','network.csv')if d=='HomeButton3' else ('home.csv','home_nosave.csv')):
   path=f'hbm/{d}/{n}';raw=(SOURCE/path).read_bytes();assert sha(raw)==hashes[str(idx)] and raw[:2]==b'\xfe\xff'
   t=raw[2:].decode('utf-16be');parsed=list(csv.reader(io.StringIO(t,newline=''),delimiter='\t'));lex=list(re.finditer(r'"(?:[^"]|"")*"[ ]*(?=\t|\r\n|$)',t));assert len(lex)==sum(map(len,parsed));k=0
   rebuilt=bytearray(raw)
   for i,rr in enumerate(parsed):
    for j,text in enumerate(rr):
     m=lex[k];k+=1;q=2+len(t[:m.start()].encode('utf-16be'));rb=m.group().encode('utf-16be');assert raw[q:q+len(rb)]==rb and list(csv.reader(io.StringIO(m.group()),delimiter='\t'))==[[text]]
     rebuilt[q:q+len(rb)]=rb
     markers=[(len(text[:x.start()].encode('utf-16be')),x.group().encode('utf-16be').hex())for x in re.finditer(r'[\r\n\t]|①|②|\?',text)]
     rows.append({'path':path,'row':i,'column':j,'language':cols[j],'offset':q,'raw_hex':rb.hex(),'text':text,'controls':json.dumps(markers,separators=(',',':'))})
   assert rebuilt==raw
   meta.append({'path':path,'sha256':sha(raw),'size':len(raw),'rows':len(parsed),'columns':len(parsed[0])})
 return rows,meta
def make():
 fst=(ROOT.parent/'raporlar/dosya-listeleri/RMAP01.txt').read_bytes();paths=[x[8:]for x in fst.decode('utf-8-sig').splitlines()if x.startswith('./files/')and not x.endswith('/')]
 assert len(paths)==3694;stp=[x for x in paths if x.endswith('.stpl')];assert len(stp)==2631
 paths_set=set(paths)
 sampled={f'grp_{locale}/menu/mainmenu/mainmenu.stpl':locale for locale in LOCALES}
 # Native primary/alias/regional targets already have validated human transcriptions; retain source identity only.
 donors={(r['bank'],int(r['texture'])):r for r in read_csv(OUT/'raster.csv')}
 aliases={(r['bank'],int(r['texture'])):r for r in read_csv(OUT/'regional_alias.csv')}
 regional={(r['bank'],int(r['texture'])):r for r in read_csv(OUT/'regional_text.csv')}
 assert len(donors)==839 and len(aliases)==765 and len(regional)==62 and not set(donors)&set(aliases) and not set(donors)&set(regional) and not set(aliases)&set(regional)
 audit=collections.defaultdict(list)
 for bank,k in set(donors)|set(aliases)|set(regional):audit[bank].append(k)
 fst_rows=[];meta=[];physical=[];witness=[];local_count=0;locale_counts=collections.Counter();families=collections.defaultdict(set)
 for bank in stp:
  locale,family,rel=locname(bank);locale_counts[(locale,family)]+=1
  if locale:families[(family,rel)].add(locale)
  p=sourcepath(bank);status='fst_only';digest='';rawsha='';n=''
  if p and (bank in audit or bank in sampled):
   b=p.read_bytes();raw=stpl.decompress(b);rr=stpl.entries(raw);digest=sha(b);rawsha=sha(raw);n=len(rr);status='native_source_metadata';local_count+=1
   for k in sorted(set(audit[bank])|({1,10} if bank in sampled else set())):
    _,w,h,fmt,o,sz=rr[k];hash_=sha(raw[o:o+sz]);key=(bank,k);proof='visual_witness_only';en='';donor_bank='';donor_index=''
    if key in donors:
     r=donors[key];assert hash_==r['original_sha256'];en=r['EN'];proof='canonical_EN_raster';donor_bank=bank;donor_index=k
    elif key in aliases:
     r=aliases[key];dk=(r['donor_bank'],int(r['donor_texture']));assert hash_==r['source_sha256']==donors[dk]['original_sha256'];en=donors[dk]['EN'];proof='byte_identical_EN_donor';donor_bank,donor_index=dk
    elif key in regional:
     r=regional[key];assert hash_==r['original_sha256'] and (w,h,fmt)==tuple(int(r[x])for x in ('width','height','format'));en=r['EN'];proof='canonical_regional_EN_raster';donor_bank=bank;donor_index=k
    if bank in sampled and k in (1,10):
     loc=sampled[bank];label=LOCALES[loc][1 if k==1 else 2];witness.append({'locale':loc,'language':LOCALES[loc][0],'bank':bank,'texture':k,'observed_text':label,'width':w,'height':h,'format':fmt,'offset':o,'bytes':sz,'source_texture_sha256':hash_,'source_bank_sha256':digest,'proof':'visual decode, matching native slot only for these labels'})
     if not en and LOCALES[loc][0]=='EN':en=label
    physical.append({'bank':bank,'locale':locale,'texture':k,'width':w,'height':h,'format':fmt,'offset':o,'size':sz,'source_texture_sha256':hash_,'source_bank_sha256':digest,'native_EN_transcription':en,'proof':proof,'donor_bank':donor_bank,'donor_texture':donor_index})
  fst_rows.append({'bank':bank,'locale':locale,'language':LOCALES[locale][0]if locale else '', 'family':family,'relative_path':rel,'source_status':status,'source_bank_sha256':digest,'decoded_sha256':rawsha,'native_texture_count':n})
 assert set(audit)<=set(stp) and len(witness)==16
 assert {(r['bank'],r['texture'])for r in physical if r['proof']!='visual_witness_only'}==set(donors)|set(aliases)|set(regional)
 # Compare matching relative path identity only: no per-texture semantic alignment implied.
 fam=[{'family':family,'relative_path':rel,'present_locales':','.join(x for x in LOCALES if x in ll),'missing_locales':','.join(x for x in LOCALES if x not in ll)}for (family,rel),ll in sorted(families.items())]
 home,home_meta=home_rows()
 text_direct=[x for x in paths if Path(x).suffix.lower()in ('.csv','.txt','.bmg','.msg','.msbt','.msbf','.lng','.str','.xml','.dat')]
 assert {x for x in text_direct if x.endswith('.csv')}=={x['path']for x in home_meta}
 proof={'source_fst_inventory_sha256':sha(fst),'FST_files':len(paths),'all_STPL':len(stp),'locale_counts':[{ 'locale':a,'family':b,'banks':n}for (a,b),n in sorted(locale_counts.items())],'languages':LOCALES,'native_checked_banks':local_count,'native_selected_texture_rows':len(physical),'graphical_witnesses':len(witness),'explicit_source_text_fields':len(home),'HOME':home_meta,'direct_text_candidate_paths':text_direct,'scope':'Only direct FST candidate inventory and actual selected STPL native texture metadata; opaque unrelated game containers are not claimed text-free. Other locale source banks listed by FST, only 16 visual witness labels transcribed.'}
 return {'dil_gorsel_fst.csv':csv_data(fst_rows),'dil_gorsel_kaynak.csv':csv_data(physical),'dil_gorsel_esleri.csv':csv_data(fam),'dil_gorsel_tanik.csv':csv_data(witness),'dil_home_fiziksel.csv':csv_data(home),'dil_kaynak.json':(json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode('utf-8')},proof
def main():
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args();files,proof=make()
 for n,d in files.items():
  q=OUT/n
  if a.export:q.write_bytes(d)
  else:assert q.read_bytes()==d,n
 home=collections.defaultdict(list)
 for r in read_csv(OUT/'dil_home_fiziksel.csv'):home[r['path']].append(r)
 for path,rows in home.items():
  b=(SOURCE/path).read_bytes();rebuilt=bytearray(b)
  for r in rows:
   q=int(r['offset']);raw=bytes.fromhex(r['raw_hex']);rebuilt[q:q+len(raw)]=raw
  assert rebuilt==b
 print('DIL HATA 0',proof['all_STPL'],'FST STPL',proof['native_checked_banks'],'native banks',proof['native_selected_texture_rows'],'native records',proof['graphical_witnesses'],'visual witnesses',proof['explicit_source_text_fields'],'HOME fields')
if __name__=='__main__':main()
