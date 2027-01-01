import csv,hashlib,re,collections
from knight_codec import *
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
d=collections.defaultdict(list)
for r in csv.DictReader((T/'knight_index.csv').open(encoding='utf-8-sig',newline='')):
 if r['scope']=='TR' and norm(r['EN']):d[norm(r['EN'])].append(r)
out=[]
for en,rr in d.items():
 scope='TR';tr=''
 if re.fullmatch(r'(?:(?:\d+)|[?!.\- ]+|[A-Z])',en):scope='original';tr=en
 out.append([hashlib.sha256(en.encode()).hexdigest()[:20],rr[0]['file'],rr[0]['fco'],rr[0]['group'],rr[0]['cell'],len(rr),en,scope,tr])
p=B/'ceviri';p.mkdir(exist_ok=True)
q=p/'metin.csv';assert not q.exists()
with q.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['id','ornek_dosya','fco','baglam','cell','adet','EN_OCR','scope','TR']);w.writerows(out)
print(q.name,len(out),sum(not x[-1] for x in out),hashlib.sha256(q.read_bytes()).hexdigest())
print('unique',len(out),'original',sum(x[-2]=='original' for x in out))

