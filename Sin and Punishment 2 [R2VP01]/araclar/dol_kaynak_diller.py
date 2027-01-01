"""Native R2VP01 language slot archive; preserve raw text/control bytes and runtime BSS slots."""
from pathlib import Path
import csv,hashlib,json,re,struct,argparse,collections
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2VP01/kaynak/DATA';DEST=ROOT/'ceviri/kaynak_diller';FST=ROOT.parent/'raporlar/dosya-listeleri/R2VP01.txt'
LANGS=['JP','EN','FR','ES','IT','DE'];BASE=0x311318;STRIDE=0x610;COUNT=388;WIDE={327,328};FIELDS=['slot','canonical_EN_ID']+[l+'_'+k for l in LANGS for k in ('pointer','target','kind','display','raw_hex')];TOKRE=re.compile(rb'[\x20-\x7e]+|[\x00-\x09\x0b-\x1f\x7f-\xff]+|\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def sections(b):
 h=struct.unpack_from('>54I',b);return [(h[i],h[18+i],h[36+i]) for i in range(18) if h[36+i]]
def target(s,v):return next((o+v-a for o,a,n in s if a<=v<a+n),None)
def prior():return {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted([p for p in (ROOT/'ceviri').glob('*') if p.is_file()]+[p for p in (ROOT/'yama').rglob('*') if p.is_file()])}

def lexical(q):
 # Keep non-ASCII native character/control codes unguessed and separately retain exact bytes.
 return ''.join(d.decode('ascii') if d==b'\n' or all(32<=x<127 for x in d) else '\u27e6'+d.hex().upper()+'\u27e7' for d in TOKRE.findall(q))

def collect(src):
 b=(src/'sys/main.dol').read_bytes();s=sections(b);assert 'DATA/sys/main.dol' in FST.read_text(encoding='utf-8-sig').splitlines();bs,bn=struct.unpack_from('>II',b,0xd8);rows=[];counts={l:collections.Counter() for l in LANGS};seen=collections.Counter();wide=[]
 with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:canon={int(r['ID'],16):r for r in csv.DictReader(f)}
 for i in range(COUNT):
  r={'slot':str(i),'canonical_EN_ID':''}
  for j,l in enumerate(LANGS):
   off=BASE+j*STRIDE+4*i;v=struct.unpack_from('>I',b,off)[0];t=target(s,v);r[l+'_pointer']=f'{v:08X}';r[l+'_target']='';r[l+'_display']='';r[l+'_raw_hex']=''
   if t is None:
    assert bs<=v<bs+bn;r[l+'_kind']='runtime_bss_pointer';r[l+'_target']=f'BSS+{v-bs:06X}'
   else:
    r[l+'_target']=f'{t:06X}';assert (0x2e0000<=t<0x2f8000 or 0x346000<=t<0x349000 or (l=='JP' and i in WIDE and 0x3112d0<=t<0x311318))
    if i in WIDE:
     z=t;assert t%2==0
     while b[z:z+2]!=bytes(2):z+=2;assert z-t<4096
     q=b[t:z];vtext=q.decode('utf-16-be');assert vtext.encode('utf-16-be')==q;r[l+'_kind']='utf16be';r[l+'_display']=vtext;r[l+'_raw_hex']=(q+bytes(2)).hex().upper()
    else:
     z=b.index(0,t,t+4096);q=b[t:z];r[l+'_kind']='native_nul8';r[l+'_display']=lexical(q);r[l+'_raw_hex']=(q+bytes(1)).hex().upper()
    if l=='EN' and t in canon:
     r['canonical_EN_ID']=f'{t:06X}';seen[t]+=1
     if i in WIDE:assert canon[t]['EN']==canon[t]['TR']==vtext;wide.append({'slot':i,'source_offset':f'{t:06X}','source_pointer':r[l+'_pointer'],'status':'canonical_source_preserved_utf16be'})
     else:assert r[l+'_display']==canon[t]['EN']
   counts[l][r[l+'_kind']]+=1
  rows.append(r)
 assert len(seen)==231 and sum(seen.values())==234 and set(seen)==set(canon) and len(wide)==2
 bank_hash={l:sha(b[BASE+j*STRIDE:BASE+(j+1)*STRIDE]) for j,l in enumerate(LANGS)}
 spec={'source_dol_sha256':sha(b),'source_dol_size':len(b),'base':BASE,'stride':STRIDE,'count':COUNT,'bss_base':bs,'bss_size':bn,'bank_sha256':bank_hash,'counts':{l:dict(x) for l,x in counts.items()},'canonical_physical_references':sum(seen.values()),'canonical_unique_offsets':len(seen),'wide_catalog_records':wide,'graphics_proof_sha256':sha((ROOT/'ceviri/ui_menu_locale_proofs.csv').read_bytes())}
 return rows,spec

def reconstruct(rows,spec,src):
 b=(src/'sys/main.dol').read_bytes();assert sha(b)==spec['source_dol_sha256'] and len(b)==spec['source_dol_size']
 for j,l in enumerate(LANGS):
  assert [int(r['slot']) for r in rows]==list(range(COUNT));bank=b''.join(bytes.fromhex(r[l+'_pointer']) for r in rows);assert bank==b[BASE+j*STRIDE:BASE+(j+1)*STRIDE] and sha(bank)==spec['bank_sha256'][l]
  for r in rows:
   k=r[l+'_kind'];raw=bytes.fromhex(r[l+'_raw_hex'])
   if k=='runtime_bss_pointer':assert not raw and r[l+'_target'].startswith('BSS+');continue
   t=int(r[l+'_target'],16);assert b[t:t+len(raw)]==raw
   if k=='utf16be':assert raw[-2:]==bytes(2) and raw[:-2].decode('utf-16-be')==r[l+'_display']
   else:assert k=='native_nul8' and raw[-1:]==bytes(1) and lexical(raw[:-1])==r[l+'_display']

def verify_graphics():
 from opening_dogrula import S,G,read_dir
 from ui_labels_dogrula import verify_menu_locales
 with (ROOT/'ceviri/ui_labels.csv').open(encoding='utf8',newline='') as f:rows=list(csv.DictReader(f))
 src=S/'texture_eu.arc';verify_menu_locales(rows,src,read_dir(src))

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--export',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args();assert not (a.export and a.check);rows,spec=collect(a.source)
 if a.export:
  DEST.mkdir(exist_ok=True);assert not (DEST/'dol_manifest.json').exists(),'existing source archive is not overwritten';baseline=prior()
  with (DEST/'dil_karsilastirma.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
  (DEST/'dol_manifest.json').write_text(json.dumps({'source':spec,'unchanged':baseline},indent=2)+'\n',encoding='utf8')
 m=json.loads((DEST/'dol_manifest.json').read_text(encoding='utf8'));post=m.get('post_wide_repair',{});assert not post or set(post)=={'ceviri/strings.csv','yama/riivolution/R2VP01/sys/main.dol'};assert m['source']==spec and (m['unchanged']|post)==prior()
 with (DEST/'dil_karsilastirma.csv').open(encoding='utf-8-sig',newline='') as f:actual=list(csv.DictReader(f))
 assert actual==rows;reconstruct(actual,spec,a.source);verify_graphics()
 print('HATA 0:',len(rows),'native slots x 6 languages; types',spec['counts'],'canonical',spec['canonical_unique_offsets'],spec['canonical_physical_references'],'physical; 12 wide originals; 2 canonical UTF16 source preserved; prior',len(m['unchanged'])-len(post),'SHA exact and',len(post),'approved repair hashes')
if __name__=='__main__':main()
