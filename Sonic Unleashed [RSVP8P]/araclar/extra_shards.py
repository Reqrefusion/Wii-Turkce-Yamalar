import csv,re,collections,hashlib
from yama_uret import B,DEFAULT
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
groups=collections.defaultdict(list)
for r in csv.DictReader((T/'extras_ocr.csv').open(encoding='utf-8-sig',newline='')):groups[norm(r['EN'])].append(r)
out=[]
for en,rr in groups.items():
 key=hashlib.sha256(en.encode()).hexdigest()[:20]
 scope='TR';tr=''
 if en=='????':scope='original';tr=en
 m=re.fullmatch(r'(Sound|Document|Illustration|Movie) (\d+)',en)
 if m:tr={'Sound':'Müzik','Document':'Belge','Illustration':'Çizim','Movie':'Video'}[m[1]]+' '+m[2]
 m=re.fullmatch(r'(\d+)(?:st|nd|rd|th) Continent, (.+)',en)
 if m:
  d={'Day Stage':'Gündüz Bölümü','Night Stage':'Gece Bölümü','Special Mission':'Özel Görev','Gaia Gate':'Gaia Kapısı','Boss Stage':'Patron Bölümü','Boss':'Patron'}
  if m[2] in d:tr=m[1]+'. Kıta, '+d[m[2]]
 if all('Gallery_mv_bgm' in r['file'] and r['cell']=='on' for r in rr):scope='original';tr=en # original musical track title metadata
 out.append([key,rr[0]['file'],rr[0]['group'],rr[0]['cell'],len(rr),en,scope,tr])
p=B/'ceviri'/'extra.csv';assert not p.exists()
with p.open('w',encoding='utf-8-sig',newline='') as fp:
 w=csv.writer(fp);w.writerow(['id','ornek_dosya','baglam','cell','adet','EN_OCR','scope','TR']);w.writerows(out)
print(p.name,len(out),sum(not x[-1] for x in out),hashlib.sha256(p.read_bytes()).hexdigest())

