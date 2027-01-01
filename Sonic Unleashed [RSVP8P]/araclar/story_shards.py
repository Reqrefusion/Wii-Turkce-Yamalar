import csv,collections,re,hashlib,json
from pathlib import Path
from yama_uret import B,DEFAULT,translations,textwrap_lines
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
with (T/'story_ocr.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
groups=collections.defaultdict(list)
for r in rows:
 if norm(r['EN']):groups[norm(r['EN'])].append(r)
core={norm(r['EN']):norm(r['TR']) for r in translations() if r['EN']!=r['TR']}
preserve={'ENG','test','aaa','aaaaa','-','????????????'}
out=[]
for en,rr in groups.items():
 # Label identifiers for named characters are genuine proper names.
 names=all(x['group'].lower()=='label' and 'npctalk' in x['file'] for x in rr)
 scope='original' if en in preserve or names and en not in ('Assistant','Professor PickIe','Professor Pickle') else 'TR'
 tr=en if scope=='original' else core.get(en,'')
 out.append([hashlib.sha256(en.encode()).hexdigest()[:20],rr[0]['file'],rr[0]['group'],len(rr),en,scope,tr])
print('distinct',len(out),'untranslated',sum(x[-1]=='' for x in out),'prefilled',sum(bool(x[-1]) and x[-1]!=x[-3] for x in out),'original',sum(x[-2]=='original' for x in out))
# Keep deterministic first occurrence order.
p=B/'ceviri'/'story.csv';assert not p.exists(),p
with p.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['id','ornek_dosya','baglam','adet','EN_OCR','scope','TR']);w.writerows(out)
print(p.name,len(out),sum(not x[-1] for x in out),hashlib.sha256(p.read_bytes()).hexdigest())

