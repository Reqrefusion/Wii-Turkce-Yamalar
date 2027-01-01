"""Native BMG source corpus: two aligned PAL banks and separate unlabeled JP-script bank."""
from pathlib import Path
import argparse,csv,json,hashlib,re,struct,collections,subprocess
from dogrula import rarc,sections,u32,K as SRC
ROOT=Path(__file__).resolve().parents[1];WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/dil_kaynaklari.json';OUT=ROOT/'ceviri/dil_karsilastirma.csv';JP=ROOT/'ceviri/dil_karsilastirma_jp_bagimsiz.csv'
MAP={'EN':('engEU','EngEU'),'FR':('fraEU','FreEU'),'DE':('gerEU','GerEU'),'IT':('itaEU','ItaEU'),'ES':('spaEU','SpaEU')};LANGS=('EN','FR','DE','IT','ES','NL','JP');FIELDS=['dosya','anahtar','native_bank','native_ID','EN','TR','FR','DE','IT','ES','NL','JP']+[f'{l}_{k}' for l in LANGS for k in ('durum','header_encoding','codec','dat_offset','inf_attr_hex','kontrol_hex')]
JFIELDS=['source_disc','native_bank','native_index','native_ID','JP','header_encoding','codec','durum','dat_offset','inf_attr_hex','kontrol_hex','story_ID_overlap','common_ID_overlap','alignment']
def sha(b):return hashlib.sha256(b).hexdigest()
def metadata():
 m=json.loads(RECIPE.read_text(encoding='utf8'));assert m['game']=='R92P01' and m['missing_aligned_locales']==['NL','JP'] and len(m['entries'])==11 and m['independent_source']=='/pikmin2/message/pik12message.bmg';return m
def fst(m):
 lines=subprocess.check_output([str(WIT),'FILES',m['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={s[len('./files'):] for s in lines if s.startswith('./files/') and re.search(r'(mesRes_[^/]+\.szs|/message/pik12message\.bmg)$',s)}
 assert paths=={r['disc'] for r in m['entries'].values()};return paths
def extract(m):
 fst(m);args=[str(WIT),'extract',m['wbfs'],'--dest',str(SRC.parent),'--overwrite','--psel','DATA']
 for r in m['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)

def read_bank(b):
 sec=sections(b);assert list(sec)==[b'INF1',b'DAT1',b'MID1'];inf,dat,mid=[sec[t] for t in sec];n,es=struct.unpack_from('>HH',inf,8);assert struct.unpack_from('>H',mid,8)[0]==n
 enc=b[16];assert enc in (1,2,3);codec='utf-16-be' if enc==2 else 'cp1252';unit=2 if enc==2 else 1;ids=list(struct.unpack_from('>'+str(n)+'I',mid,16));assert len(set(ids))==n;out={}
 zero=bytes(unit);escape=b'\x00\x1a' if unit==2 else b'\x1a'
 for i,k in enumerate(ids):
  p=16+i*es;off=u32(inf,p);attr=inf[p+4:p+es];start=off+8;pos=start;literal=bytearray();parts=[];controls=[];assert pos<len(dat) and (unit==1 or off%2==0)
  while True:
   assert pos+unit<=len(dat);word=dat[pos:pos+unit]
   if word==zero:pos+=unit;break
   if word==escape:
    parts.append(literal.decode(codec));literal.clear();ln=dat[pos+unit];assert ln>=unit+1 and pos+ln<=len(dat);controls.append(dat[pos:pos+ln]);parts.append(f'[[{len(controls)-1}]]');pos+=ln
   else:literal+=word;pos+=unit
  parts.append(literal.decode(codec));text=''.join(parts);state='inactive' if off==0 else 'active_empty' if not text else 'active'
  if state=='inactive':assert not text and not controls
  # Round trip all native source payload bytes with actual source codec and raw control lengths.
  rebuilt=bytearray();last=0;refs=[]
  for m in re.finditer(r'\[\[(\d+)\]\]',text):
   j=int(m.group(1));refs.append(j);rebuilt+=text[last:m.start()].encode(codec)+controls[j];last=m.end()
  rebuilt+=text[last:].encode(codec)+zero;assert refs==list(range(len(controls))) and bytes(rebuilt)==dat[start:pos]
  out[k]={'text':text,'durum':state,'header_encoding':str(enc),'codec':codec,'dat_offset':f'0x{off:08x}','inf_attr_hex':attr.hex(),'kontrol_hex':json.dumps([x.hex() for x in controls],separators=(',',':'))}
 return ids,mid,out

def corpus():
 m=metadata();fst(m);tables={};vectors={};mids={}
 for key,r in m['entries'].items():
  raw=(SRC/r['disc'].lstrip('/')).read_bytes();assert len(raw)==r['size'] and sha(raw)==r['sha256'];bank=r['bank'];l=r['locale']
  if bank=='story':a,_=rarc(raw);assert set(a)=={'pikmin2.bmc','pikmin2.bmg'} and sha(a['pikmin2.bmc'])==r['bmc_sha256'];b=a['pikmin2.bmg']
  else:b=raw
  assert sha(b)==r['bmg_sha256'];ids,mid,t=read_bank(b);assert sha(mid)==r['mid_sha256'];assert len(ids)=={'story':2047,'common':139,'independent':1150}[bank]
  if bank in vectors:assert ids==vectors[bank] and mid==mids[bank]
  else:vectors[bank]=ids;mids[bank]=mid
  tables[bank,l]=t
 jp=tables['independent','JP_script_unlabelled'];rows=[]
 for bank,stem,filename in [('story','pikmin2','R92P01.csv'),('common','pik12message','R92P01_ortak.csv')]:
  with (ROOT/'ceviri/msbt'/filename).open(encoding='utf-8-sig',newline='') as f:canon=list(csv.DictReader(f))
  assert len(canon)==len(vectors[bank]);native='pikmin2.bmg' if bank=='story' else 'pik12message.bmg'
  for i,(r,k) in enumerate(zip(canon,vectors[bank])):
   assert r['dosya']==stem and r['anahtar']==f'{stem}_{i}' and r['EN']==tables[bank,'EN'][k]['text'];row={'dosya':r['dosya'],'anahtar':r['anahtar'],'native_bank':native,'native_ID':f'0x{k:08x}','TR':r['TR']}
   for l in LANGS:
    if l in MAP:a=tables[bank,l][k]
    else:a={'text':'','durum':'independent_ID_overlap_uncertain' if l=='JP' and k in jp else 'missing_locale','header_encoding':'','codec':'','dat_offset':'','inf_attr_hex':'','kontrol_hex':'[]'}
    row[l]=a['text']
    for field in ('durum','header_encoding','codec','dat_offset','inf_attr_hex','kontrol_hex'):row[f'{l}_{field}']=a[field]
   rows.append(row)
 independent=[];story_ids=set(vectors['story']);common_ids=set(vectors['common'])
 for i,k in enumerate(vectors['independent']):
  a=jp[k];s=k in story_ids;c=k in common_ids;row={'source_disc':m['independent_source'],'native_bank':'pikmin2/message/pik12message.bmg','native_index':str(i),'native_ID':f'0x{k:08x}','JP':a['text'],'story_ID_overlap':str(int(s)),'common_ID_overlap':str(int(c)),'alignment':'ID_overlap_unverified' if s or c else 'independent_unaligned'}
  for field in ('durum','header_encoding','codec','dat_offset','inf_attr_hex','kontrol_hex'):row[field]=a[field]
  independent.append(row)
 assert len(rows)==2186 and len(independent)==1150 and sum(r['story_ID_overlap']=='1' for r in independent)==34 and sum(r['common_ID_overlap']=='1' for r in independent)==20
 for l in LANGS:print(l,dict(collections.Counter(r[f'{l}_durum'] for r in rows)),'native controls',sum(len(json.loads(r[f'{l}_kontrol_hex'])) for r in rows))
 print('independent JP-script',len(independent),dict(collections.Counter(r['alignment'] for r in independent)),'native controls',sum(len(json.loads(r['kontrol_hex'])) for r in independent));return rows,independent

def output(path,fields,rows,write):
 if write:
  with path.open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 with path.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);assert r.fieldnames==fields and list(r)==rows

def main():
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.extract:extract(metadata())
 rows,ind=corpus();output(OUT,FIELDS,rows,a.export);output(JP,JFIELDS,ind,a.export)
 print('DIL KARSILASTIRMA HATA 0: 2186 native IDs across two aligned banks x five PAL sources, 1150 independent JP-script records; bytes/controls exact; canonical EN/TR untouched')
if __name__=='__main__':main()
