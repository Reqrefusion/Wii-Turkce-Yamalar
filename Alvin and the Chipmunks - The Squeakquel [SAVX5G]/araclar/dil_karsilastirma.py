"""Source-proven ordinary UI locale comparison, SAVX5G. Never touches patch files."""
import argparse,csv,collections,hashlib,io,json,re,struct,subprocess
from pathlib import Path
import yama_uret as lua
import ui_uret as ui
ROOT=Path(__file__).resolve().parents[1]
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SAVX5G'
OTHER=TEMP/'locale_ui/DATA/files/Platform/Wii/SumoTool'
LANGS=('EN','FR','GE','IT','SP','US','JP')
PREFIX='DATA/files/Platform/Wii/SumoTool/'
def sha(x):return hashlib.sha256(x).hexdigest()
def readcsv(name):
 with (ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csv_bytes(rows):
 o=io.StringIO(newline='');w=csv.writer(o,lineterminator='\n');w.writerows(rows);return o.getvalue().encode('utf8')
def source_ui():
 manifest=json.loads((ROOT/'ceviri/ui-source-sha.json').read_text(encoding='utf8'))
 allow={r['EN'] for r in readcsv('ui.csv') if r['scope']=='TR'}
 chosen={}
 for rel,h in manifest.items():
  if rel.startswith('Interstitials/'):continue
  raw=(ui.SRC/rel).read_bytes();assert sha(raw)==h
  selected=[]
  for ci,(tag,q,_) in enumerate(ui.chunks(raw)):
   if tag!=b'TEXT':continue
   for i,(key,off,text) in enumerate(ui.text_rows(q)):
    if text in allow:selected.append((ci,i,key,off,text))
  if selected:chosen[rel]=selected
 return chosen
def recipe(chosen):
 fs=set((ROOT.parent/'raporlar/dosya-listeleri/SAVX5G.txt').read_text(encoding='utf8').splitlines())
 return {rel:{lang:rel.replace('_EN.dat','_'+lang+'.dat') if PREFIX+rel.replace('_EN.dat','_'+lang+'.dat') in fs else None for lang in LANGS} for rel in chosen}
def extract(chosen):
 rec=recipe(chosen);paths=[PREFIX+x for d in rec.values() for lang,x in d.items() if lang!='EN' and x]
 image=Path('E:/wbfs')/ROOT.name/'SAVX5G.wbfs';assert image.is_file()
 target=OTHER.parents[3];assert target==TEMP/'locale_ui/DATA'
 args=[str(ROOT.parent/'araclar/wit/wit.exe'),'extract',str(image),'--psel','DATA','--dest',str(target),'--overwrite']
 for p in paths:args+=['--files','+'+p.removeprefix('DATA')]
 subprocess.run(args,check=True)
 assert {p.relative_to(target).as_posix() for p in target.rglob('*.dat')}=={x.removeprefix('DATA/') for x in paths}
def lua_export():
 raw=lua.SOURCE.read_bytes();assert sha(raw)==lua.SHA
 text=raw.decode('utf8');bank={}
 for m in re.finditer(r'language\.(\w+)\s*=\s*\{(.*?)\r?\n\}',text,re.S):
  b={}
  for i,r in enumerate(lua.LINE.finditer(m[2])):
   k,v=r.groups();assert k not in b
   off=len(text[:m.start(2)+r.start(2)].encode('utf8'));rb=v.encode('utf8');assert raw[off:off+len(rb)]==rb
   b[k]=(i,off,v)
  bank[m[1]]=b
 rows=[('en_language','key','source_language','native_index','byte_offset','source_literal','raw_hex','control_tokens','status')]
 c=collections.Counter()
 for r in readcsv('language.csv'):
  if r['scope']!='TR':continue
  k=r['key'];l=r['language']
  if not (re.match(r'^(MSG|TutorialText|MultiplayerText|MenuText|WorldMap|JukeboxText|MultiplayerMenuText)',k) or k in {'ReasonToCancelShutDown','Good','Nice','Great','Awesome','Perfect','Miss','Ouch','NiceMove','OOPS','TryAvoid','GREAT','CONGRATS','Duet','NunchuckMissing'}):continue
  assert bank[l][k][2]==r['EN']
  for lang in ('English','English_UK','French','German'):
   v=bank[lang].get(k)
   if v is None:rows.append((l,k,lang,'','','','','','missing_key'));c['missing_key']+=1;continue
   i,off,txt=v;status='key_exact' if lua.TOK.findall(txt)==lua.TOK.findall(r['EN']) else 'key_controls_differ'
   rows.append((l,k,lang,i,off,txt,txt.encode('utf8').hex(),json.dumps(lua.TOK.findall(txt),ensure_ascii=False),status));c[status]+=1
 return csv_bytes(rows),dict(source='language.lua',sha256=sha(raw),native_bank_counts={k:len(v) for k,v in bank.items()},counts=dict(c),rows=len(rows)-1)
def ui_export(chosen):
 rec=recipe(chosen);rows=[('en_file','en_chunk','en_index','native_hash','locale','source_file','source_chunk','source_index','source_offset','source_text','raw_hex','status')]
 counts=collections.Counter();files={}
 for rel,selected in chosen.items():
  for lang,loc in rec[rel].items():
   if loc is None:
    for ci,i,k,off,t in selected:rows.append((rel,ci,i,f'{k:08x}',lang,'','','','','','','missing_file'));counts['missing_file']+=1
    continue
   p=(ui.SRC if lang=='EN' else OTHER)/loc;raw=p.read_bytes();files[loc]=dict(sha256=sha(raw),size=len(raw));by=collections.defaultdict(list)
   for ci,(tag,q,_) in enumerate(ui.chunks(raw)):
    if tag!=b'TEXT':continue
    n=struct.unpack_from('>I',q,8)[0]
    for i in range(n):
     k,off=struct.unpack_from('>II',q,12+8*i);assert off>=12+8*n and off<len(q)
     by[(ci,k)].append((i,off,q[off:q.index(0,off)]))
   for ci,i,k,off,t in selected:
    v=by.get((ci,k),[])
    if len(v)!=1:
     status='missing_key' if not v else 'ambiguous_key';rows.append((rel,ci,i,f'{k:08x}',lang,loc,ci,'','','','',status));counts[status]+=1;continue
    si,so,b=v[0];txt=b.decode('utf8');assert txt.encode('utf8')==b
    if lang=='EN':assert (si,so,txt)==(i,off,t)
    status='native_key_controls_differ' if lua.TOK.findall(txt)!=lua.TOK.findall(t) else 'native_key_exact'
    rows.append((rel,ci,i,f'{k:08x}',lang,loc,ci,si,so,txt,b.hex(),status));counts[status]+=1
 return csv_bytes(rows),dict(files=files,recipe=rec,counts=dict(counts),rows=len(rows)-1,english_records=sum(map(len,chosen.values())))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--extract',action='store_true');m=ap.add_mutually_exclusive_group();m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 chosen=source_ui()
 if a.extract:extract(chosen)
 if not(a.export or a.check):return
 l,lm=lua_export();u,um=ui_export(chosen)
 files={'dil_lua_karsilastirma.csv':l,'dil_ui_karsilastirma.csv':u,'dil_kaynaklari.json':(json.dumps(dict(lua=lm,ui=um),ensure_ascii=False,indent=2)+'\n').encode('utf8')}
 for name,data in files.items():
  p=ROOT/'ceviri'/name
  if a.export:p.write_bytes(data)
  else:assert p.read_bytes()==data,name
 print('DIL HATA 0',lm['rows'],lm['counts'],um['rows'],um['counts'])
if __name__=='__main__':main()
