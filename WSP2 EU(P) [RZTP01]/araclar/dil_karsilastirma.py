"""Read-only PAL BMG source corpus; locale text, native IDs and control bytes."""
from pathlib import Path
import argparse,csv,json,hashlib,re,struct,subprocess,collections
from dogrula import yaz0,u8,bmg,u32
ROOT=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RZTP01/kaynak/DATA/files';WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/dil_kaynaklari.json';CANON=ROOT/'ceviri/msbt/RZTP01.csv';OUT=ROOT/'ceviri/dil_karsilastirma.csv'
LOCALES=('EN','FR','DE','IT','ES','NL');MAP={'EN':'EN','FR':'FR','DE':'GE','IT':'IT','ES':'SP'}
FIELDS=['dosya','anahtar','MID1_ID','EN','TR','FR','DE','IT','ES','NL']+[f'{l}_{k}' for l in LOCALES for k in ('durum','dat_offset','inf_attr_hex','kontrol_hex')]
def sha(b):return hashlib.sha256(b).hexdigest()
def metadata():
 m=json.loads(RECIPE.read_text(encoding='utf8'));assert m['game']=='RZTP01' and m['count']==3398 and set(m['entries'])==set(MAP) and m['missing_locales']==['NL'];return m
def fst(m):
 lines=subprocess.check_output([str(WIT),'FILES',m['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={s[len('./files'):] for s in lines if s.startswith('./files/') and s.endswith('/Message/message.carc')}
 expected={f'/{folder}/Message/message.carc' for folder in MAP.values()};assert paths==expected and paths=={r['disc'] for r in m['entries'].values()};return paths

def extract(m):
 fst(m);args=[str(WIT),'extract',m['wbfs'],'--dest',str(SRC.parent),'--overwrite','--psel','DATA']
 for r in m['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)

def records(raw):
 # Native IDs and message boundaries obtained independently of canonical CSV.
 msg,esc,attrs,inactive,mid=bmg(raw);n=len(msg);ids=list(struct.unpack_from('>'+str(n)+'I',mid,16));assert len(set(ids))==n
 inf_off=32;inf_len=u32(raw,inf_off+4);dat_off=inf_off+inf_len;dat_end=dat_off+u32(raw,dat_off+4);out={}
 for i,k in enumerate(ids):
  off=u32(raw,inf_off+16+i*12);text=msg[i];controls=esc[i];a=attrs[i]
  assert inactive[i]==(off==0) and len(a)==8
  if not off:assert text=='' and controls==[];status='inactive'
  else:
   status='active_empty' if not text else 'active';pos=dat_off+8+off;end=pos
   while True:
    assert end+2<=dat_end;v=raw[end:end+2]
    if v==b'\x00\x00':end+=2;break
    if v==b'\x00\x1a':length=raw[end+2];assert length>=4 and length%2==0;end+=length
    else:end+=2
   # Tokens plus raw control bytes reconstruct the exact native UTF-16BE record.
   converted=bytearray();prev=0;refs=[]
   for m in re.finditer(r'\[\[(\d+)\]\]',text):
    j=int(m.group(1));refs.append(j);converted+=text[prev:m.start()].encode('utf-16be')+controls[j];prev=m.end()
   converted+=text[prev:].encode('utf-16be')+b'\x00\x00';assert refs==list(range(len(controls))) and bytes(converted)==raw[pos:end]
  out[k]={'text':text,'durum':status,'dat_offset':f'0x{off:08x}','inf_attr_hex':a.hex(),'kontrol_hex':json.dumps([v.hex() for v in controls],separators=(',',':'))}
 return ids,out

def corpus():
 m=metadata();fst(m);tables={};ids0=None
 for locale,folder in MAP.items():
  r=m['entries'][locale];p=SRC/folder/'Message/message.carc';data=p.read_bytes();assert len(data)==r['archive_size'] and sha(data)==r['archive_sha256']
  a,*_=u8(yaz0(data));assert set(a)=={'/sports2.bmg'};raw=a['/sports2.bmg'];assert sha(raw)==r['native_bmg_sha256'];ids,t=records(raw);assert len(ids)==m['count']
  if ids0 is None:ids0=ids
  else:assert ids==ids0
  tables[locale]=t
 with CANON.open(encoding='utf-8-sig',newline='') as f:canon=list(csv.DictReader(f))
 assert len(canon)==len(ids0)==3398;rows=[]
 for i,(c,k) in enumerate(zip(canon,ids0)):
  assert c['dosya']=='sports2' and c['anahtar']==f'sports2_{i}' and c['EN']==tables['EN'][k]['text']
  row={'dosya':c['dosya'],'anahtar':c['anahtar'],'MID1_ID':f'0x{k:08x}','TR':c['TR']}
  for l in LOCALES:
   if l=='NL':r={'text':'','durum':'missing_locale','dat_offset':'','inf_attr_hex':'','kontrol_hex':'[]'}
   else:r=tables[l][k]
   row[l]=r['text']
   for field in ('durum','dat_offset','inf_attr_hex','kontrol_hex'):row[f'{l}_{field}']=r[field]
  rows.append(row)
 for l in LOCALES:
  counts=collections.Counter(r[f'{l}_durum'] for r in rows);esc=sum(len(json.loads(r[f'{l}_kontrol_hex'])) for r in rows);print(l,dict(counts),'native controls',esc)
 return rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.extract:extract(metadata())
 rows=corpus()
 if a.export:
  with OUT.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
 with OUT.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);assert r.fieldnames==FIELDS and list(r)==rows
 print('DIL KARSILASTIRMA HATA 0: 3398 unique IDs, five source locales, missing NL explicit; canonical EN/TR exact; native controls/attributes/state exact')
if __name__=='__main__':main()
