"""R7GPAF original per-locale Resident/SubResident offset-table comparison."""
from pathlib import Path
import argparse,csv,json,hashlib,struct,re,subprocess,collections
ROOT=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/R7GPAF/locale_audit/files';WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/dil_kaynaklari.json';CANON=ROOT/'ceviri/strings.csv';OUT=ROOT/'ceviri/dil_karsilastirma.csv'
MAP={'EN':'B_ENG','FR':'B_FRE','DE':'B_GER','IT':'B_ITA','ES':'B_SPA'};LANGS=('EN','FR','DE','IT','ES','NL','JP');FILES=('Resident.bin','SubResident.bin');FIELDS=['Dosya','Sira','native_key','scope','EN','TR','FR','DE','IT','ES','NL','JP']+[f'{l}_{k}' for l in LANGS for k in ('durum','relative_offset','absolute_offset','byte_length_with_NUL','controls_hex')]
TOKEN=re.compile(r'[\x0e\x10][0-9]{2}|%[sd%]|\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def metadata():
 m=json.loads(RECIPE.read_text(encoding='utf8'));assert m['game']=='R7GPAF' and set(m['entries'])=={f'{l}:{n}' for l in MAP for n in FILES} and m['missing_locales']==['NL','JP'];return m
def fst(m):
 lines=subprocess.check_output([str(WIT),'FILES',m['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={s[len('./files'):] for s in lines if s.startswith('./files/') and re.search(r'/EVNT/(Resident|SubResident)\.bin$',s)}
 assert paths=={f'/{folder}/EVNT/{n}' for folder in MAP.values() for n in FILES}=={r['disc'] for r in m['entries'].values()}
 return paths
def extract(m):
 fst(m);args=[str(WIT),'extract',m['wbfs'],'--dest',str(SRC.parent),'--overwrite','--psel','DATA']
 for r in m['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)

def records(b):
 hdr,z=struct.unpack_from('<II',b);assert z==0 and hdr>=12 and (hdr-8)%4==0 and b[hdr:hdr+2]==b'\x00\x00';n=(hdr-8)//4;offsets=struct.unpack_from('<'+str(n)+'I',b,8);assert offsets[0]==2 and list(offsets)==sorted(set(offsets))
 result=[];rebuilt=bytearray(b[:hdr+2])
 for i,o in enumerate(offsets):
  at=hdr+o;end=at;assert at==len(rebuilt) and o%2==0
  while end+2<=len(b) and b[end:end+2]!=b'\x00\x00':end+=2
  assert end+2<=len(b);raw=b[at:end];text=raw.decode('utf-16be');encoded=text.encode('utf-16be')+b'\x00\x00';assert encoded==b[at:end+2];rebuilt+=encoded
  controls=[]
  for m in TOKEN.finditer(text):
   start=len(text[:m.start()].encode('utf-16be'));token=m.group().encode('utf-16be');assert raw[start:start+len(token)]==token
   controls.append([start,token.hex()])
  rest=re.sub(r'[\x0e\x10][0-9]{2}','',text);assert not any(ord(c)<32 and c!='\n' for c in rest)
  result.append({'text':text,'durum':'active' if text else 'active_empty','relative_offset':str(o),'absolute_offset':str(at),'byte_length_with_NUL':str(len(encoded)),'controls_hex':json.dumps(controls,separators=(',',':'))})
 assert bytes(rebuilt)==b;return result

def corpus():
 m=metadata();fst(m);tables={}
 for l,folder in MAP.items():
  for n in FILES:
   r=m['entries'][f'{l}:{n}'];data=(SRC/folder/'EVNT'/n).read_bytes();assert len(data)==r['size'] and sha(data)==r['sha256'];rows=records(data);assert len(rows)==(1149 if n=='Resident.bin' else 559);tables[l,n]=rows
 with CANON.open(encoding='utf-8-sig',newline='') as f:canon=list(csv.DictReader(f))
 assert len(canon)==1708;seen=set();out=[]
 for r in canon:
  n,i=r['Dosya'],int(r['Sira']);assert n in FILES and (n,i) not in seen and r['EN']==tables['EN',n][i]['text'];seen.add((n,i));scope='source_only_music_gallery_title' if n=='Resident.bin' and 339<=i<=375 else 'source_text'
  if scope=='source_only_music_gallery_title':assert r['EN']==r['TR']
  row={'Dosya':n,'Sira':r['Sira'],'native_key':f'{n}:{i}','scope':scope,'TR':r['TR']}
  for l in LANGS:
   a=tables[l,n][i] if l in MAP else {'text':'','durum':'missing_locale','relative_offset':'','absolute_offset':'','byte_length_with_NUL':'','controls_hex':'[]'};row[l]=a['text']
   for field in ('durum','relative_offset','absolute_offset','byte_length_with_NUL','controls_hex'):row[f'{l}_{field}']=a[field]
  out.append(row)
 assert seen=={(n,i) for n in FILES for i in range(1149 if n=='Resident.bin' else 559)}
 for l in LANGS:print(l,dict(collections.Counter(r[f'{l}_durum'] for r in out)),'native tokens',sum(len(json.loads(r[f'{l}_controls_hex'])) for r in out))
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.extract:extract(metadata())
 rows=corpus()
 if a.export:
  with OUT.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
 with OUT.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);assert r.fieldnames==FIELDS and list(r)==rows
 print('DIL KARSILASTIRMA HATA 0: 1708 exact native index x five actual source locales, full source binary roundtrip; missing NL/JP explicit, source-only gallery titles unchanged')
if __name__=='__main__':main()
