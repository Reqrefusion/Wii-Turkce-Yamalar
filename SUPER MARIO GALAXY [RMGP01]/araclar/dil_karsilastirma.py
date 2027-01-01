"""RMGP01 lossless comparison corpus from six actual PAL RARC/BMG sources."""
from pathlib import Path
import argparse,csv,json,hashlib,struct,collections,subprocess
from dogrula import archive,bmg,encode,u32,LOCALES
ROOT=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RMGP01/kaynak/DATA/files';WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/dil_kaynaklari.json';CANON=ROOT/'ceviri/message_tr.csv';OUT=ROOT/'ceviri/dil_karsilastirma.csv'
MAP={'EN':'English','FR':'French','DE':'German','IT':'Italian','ES':'Spanish','NL':'Dutch'};LANGS=('EN','FR','DE','IT','ES','NL','JP')
FIELDS=['ID','native_key','native_key_offset','EN','TR','FR','DE','IT','ES','NL','JP']+[f'{l}_{k}' for l in LANGS for k in ('durum','dat_offset','inf_attr_hex','kontrol_hex')]
def sha(b):return hashlib.sha256(b).hexdigest()
def metadata():
 m=json.loads(RECIPE.read_text(encoding='utf8'));assert m['game']=='RMGP01' and m['count']==2464 and set(m['entries'])==set(MAP) and m['missing_locales']==['JP'];return m
def fst(m):
 lines=subprocess.check_output([str(WIT),'FILES',m['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={s[len('./files'):] for s in lines if s.startswith('./files/') and s.endswith('/MessageData/Message.arc')};assert paths=={f'/Eu{folder}/MessageData/Message.arc' for folder in MAP.values()}=={r['disc'] for r in m['entries'].values()}
 return paths
def extract(m):
 fst(m);args=[str(WIT),'extract',m['wbfs'],'--dest',str(SRC.parent),'--overwrite','--psel','DATA']
 for r in m['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)

def keytable(b):
 n,f,off,st=struct.unpack_from('>4I',b);assert (n,f,off,st)==(2464,2,40,8) and [struct.unpack_from('>IIHBB',b,16+12*i) for i in range(f)]==[(0x219d4362,0xffffffff,4,0,6),(0x043838b2,0xffffffff,0,0,0)]
 pool=off+n*st;out=[]
 for i in range(n):
  key_idx,s=struct.unpack_from('>II',b,off+i*st);assert key_idx==i and pool+s<len(b);j=pool+s;name=b[j:b.index(0,j)].decode('ascii');out.append((i,name,s))
 assert len({r[1] for r in out})==n and out[0][1]=='';return out

def records(raw):
 meta,flow,msgs=bmg(raw);n=len(msgs);out=[];dat=32+u32(raw,36);end=dat+u32(raw,dat+4)
 for i,(present,text,esc,body) in enumerate(msgs):
  e=64+12*i;off=u32(raw,e+8);assert present==bool(off);attrs=raw[e:e+8]
  if not present:assert text=='' and not esc and body==b'';status='inactive'
  else:
   status='active_empty' if not text else 'active';assert encode(text,esc)==body and raw[dat+8+off:dat+8+off+len(body)+2]==body+b'\x00\x00' and dat+8+off+len(body)+2<=end
  out.append({'text':text,'durum':status,'dat_offset':f'0x{off:08x}','inf_attr_hex':attrs.hex(),'kontrol_hex':json.dumps([c.hex() for c in esc],separators=(',',':'))})
 return meta,flow,out

def corpus():
 m=metadata();fst(m);tables={};keys=None;ref=None
 for l,folder in MAP.items():
  r=m['entries'][l];p=SRC/f'Eu{folder}/MessageData/Message.arc';q=p.read_bytes();assert len(q)==r['archive_size'] and sha(q)==r['archive_sha256'];a,_=archive(q);raw=a['message.bmg'];kt=a['messageid.tbl'];st=a['struct.tbl'];assert sha(raw)==r['native_bmg_sha256'] and sha(kt)==r['messageid_sha256'] and sha(st)==r['struct_sha256']
  this=keytable(kt);meta,flow,rows=records(raw);assert sha(flow)==r['flow_sha256'] and len(rows)==len(this)==2464
  if keys is None:keys=this;ref=(kt,st,meta,flow)
  else:assert keys==this and ref==(kt,st,meta,flow)
  tables[l]=rows
 with CANON.open(encoding='utf-8-sig',newline='') as f:canon=list(csv.DictReader(f))
 assert len(canon)==len(keys)==2464;out=[]
 for i,(r,(_,key,offset)) in enumerate(zip(canon,keys)):
  assert r['ID']==str(i) and r['EN']==tables['EN'][i]['text'];row={'ID':r['ID'],'native_key':key,'native_key_offset':f'0x{offset:08x}','TR':r['TR']}
  for l in LANGS:
   data=tables[l][i] if l in tables else {'text':'','durum':'missing_locale','dat_offset':'','inf_attr_hex':'','kontrol_hex':'[]'};row[l]=data['text']
   for field in ('durum','dat_offset','inf_attr_hex','kontrol_hex'):row[f'{l}_{field}']=data[field]
  out.append(row)
 for l in LANGS:print(l,dict(collections.Counter(r[f'{l}_durum'] for r in out)),'native controls',sum(len(json.loads(r[f'{l}_kontrol_hex'])) for r in out))
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.extract:extract(metadata())
 rows=corpus()
 if a.export:
  with OUT.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
 with OUT.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);assert r.fieldnames==FIELDS and list(r)==rows
 print('DIL KARSILASTIRMA HATA 0: 2464 native BCSV IDs+keys; six source locales; JP missing; canonical EN/TR, native controls/text bytes and metadata exact')
if __name__=='__main__':main()
