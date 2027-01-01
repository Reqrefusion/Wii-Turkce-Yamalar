"""Strict source-backed ordinary UI redaction and inherited credits restoration."""
import csv,json,hashlib,re,struct,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
META=json.loads((HERE/'ui_baseline.json').read_text(encoding='utf8'))
CSV=HERE.parent/'ceviri/ui_redaksiyon.csv'
BASECSV=HERE.parent/'ceviri/localisation.csv'
TOK=re.compile(r'//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|[√≈◊π‡‰¤°©’]|\\.|#(?:[A-Z]{3})+')
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
 assert sha(BASECSV.read_bytes())==META['csv_sha']
 rows={(int(r['BOLUM']),int(r['ID'],16)):r for r in csv.DictReader(BASECSV.open(encoding='utf-8-sig',newline=''))};fix={}
 for r in csv.DictReader(CSV.open(encoding='utf-8-sig',newline='')):
  key=(int(r['BOLUM']),int(r['ID'],16));x=rows[key];assert key not in fix and key[0] in (3,4,5) and sha(x['EN'].encode())==r['EN_SHA'] and x['TR']==r['ESKI']
  assert r['YENI'] and r['YENI']!=r['ESKI'] and '\0' not in r['YENI'] and TOK.findall(r['ESKI'])==TOK.findall(r['YENI']) and r['YENI'].count('\n')==r['ESKI'].count('\n')==x['EN'].count('\n')
  fix[key]=r['YENI']
 return rows,fix
def recover(data):
 n=META['base_size'];assert len(data)>=n
 base=bytearray(data[:n])
 for m in META['entries'].values():base[m['rec']:m['rec']+200]=bytes.fromhex(m['record'])
 base=bytes(base);assert sha(base)==META['base_sha']
 return base
def values(raw):
 # Independent reader, separate from the game builder.
 from dogrula import loc_oku,sec_strs
 return {(i,k):v for i,s in enumerate(loc_oku(raw)) for k,v in sec_strs(s).items()}
def proof(oldraw,srcraw,n,rows,fix):
 m=META['entries'][n];assert sha(oldraw)==m['base_table_sha'] and sha(srcraw)==m['source_table_sha'];old=values(oldraw);source=values(srcraw);assert old.keys()==source.keys()
 protected={k:v for k,v in source.items() if k[0] in (1,2,7,8)}
 assert len(protected)==m['protected_count']==2334 and sha(json.dumps([[i,k,v] for (i,k),v in sorted(protected.items())],ensure_ascii=False,separators=(',',':')).encode())==m['protected_sha']
 restore={k:v for k,v in protected.items() if old[k]!=v};assert len(restore)==m['restore_count']==251 and all(k[0]==8 and v is not None for k,v in restore.items())
 assert all((v or '')==rows[k]['EN'] for k,v in protected.items()) and all(source[k]==rows[k]['EN'] and old[k]==rows[k]['TR'] for k in fix)
 return {**fix,**restore},old,source,protected

def verify(data,source):
 from dogrula import abe_tablo,abe_oku,NAME_TAB,NAME_REC
 assert sha(source)==META['source_sha']
 rows,fix=load();base=recover(data)
 from font_dogrula import verify_snapshot
 verify_snapshot(base);a=abe_tablo(base);b=abe_tablo(data);s={x['ad']:x for x in abe_tablo(source)};assert len(a)==len(b)==1299
 cursor=len(base);ui=credits=0
 for x,y in zip(a,b):
  n=x['ad'];o=NAME_TAB+NAME_REC*x['k'];assert n==y['ad'] and x['k']==y['k']
  if n not in META['entries']:
   assert x==y and base[o:o+200]==data[o:o+200] and base[x['off']:x['off']+x['depo']]==data[y['off']:y['off']+y['depo']];continue
  for lo,hi in ((0,100),(104,120),(124,128),(132,200)):assert base[o+lo:o+hi]==data[o+lo:o+hi]
  pad=(-cursor)%4;assert data[cursor:cursor+pad]==bytes(pad);cursor+=pad;assert y['off']==cursor and y['depo']==32+y['usize']+64
  assert struct.unpack_from('<4I',data,cursor)==(y['usize'],y['usize'],0,2) and data[cursor+16:cursor+32]==b'\xaa'*16 and data[cursor+y['depo']-64:cursor+y['depo']]==bytes(64);cursor+=y['depo']
  expected,old,original,protected=proof(abe_oku(base,x),abe_oku(source,s[n]),n,rows,fix);new=values(abe_oku(data,y));assert new.keys()==old.keys()
  assert all(new[k]==expected.get(k,old[k]) for k in old) and all(new[k]==v for k,v in protected.items())
  ui+=sum(old[k]!=new[k] for k in fix);credits+=sum(old[k]!=new[k] for k in protected)
 assert cursor==len(data) and ui==3*len(fix) and credits==753
 print(f'UI HATA 0: {len(fix)} verified UI corrections, {ui} physical; 251 original credits restored, {credits} physical; 7002 source-exact protected fields and 1296 other BF records exact')
 return base

def patch_archive(data,source):
 from yama_uret import abe_kayitlar,abe_veri_oku,abe_blok_ham,loc_oku,loc_yaz,NAME_TAB,NAME_REC
 assert sha(data)==META['base_sha'] and sha(source)==META['source_sha'];rows,fix=load();entries=abe_kayitlar(data);src={x['ad']:x for x in abe_kayitlar(source)};out=bytearray(data)
 for e in entries:
  n=e['ad']
  if n not in META['entries']:continue
  raw=abe_veri_oku(data,e);expected,*_=proof(raw,abe_veri_oku(source,src[n]),n,rows,fix);new=loc_yaz(raw,loc_oku(raw),expected);payload=abe_blok_ham(new)
  while len(out)%4:out.append(0)
  off=len(out);out+=payload;o=NAME_TAB+NAME_REC*e['k'];struct.pack_into('<I',out,o+100,len(payload));struct.pack_into('<I',out,o+120,off);struct.pack_into('<I',out,o+128,len(new))
 result=bytes(out);verify(result,source);return result

def apply(path,source):
 data=path.read_bytes()
 if sha(data)!=META['base_sha']:
  base=verify(data,source);assert patch_archive(base,source)==data;return
 out=patch_archive(data,source);tmp=path.with_suffix('.bf.tmp');assert not tmp.exists();tmp.write_bytes(out);assert sha(tmp.read_bytes())==sha(out);os.replace(tmp,path)
 print('UI patched',len(out),sha(out))
