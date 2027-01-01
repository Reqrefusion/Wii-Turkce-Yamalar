"""Native source localization archive, no patch writes."""
from format import *
import argparse,io
GROUPS={'EN':(289,746),'FR':(751,1208),'DE':(1210,1667),'IT':(1690,2147),'ES':(2544,3001),'EN_variant':(3039,3496),'FR_variant':(3498,3955),'ES_variant':(3957,4414)}
WITNESSES={'EN':('Back','Confirm'),'FR':('Retour','Confirmer'),'DE':('Zurück','Bestätigen'),'IT':('Indietro','Conferma'),'ES':('Confirmar','Saltar'),'EN_variant':('Back','Confirm'),'FR_variant':('Retour','Confirmer'),'ES_variant':('Confirmar','Saltar')}
OUT=ROOT/'ceviri'
def sha(d):return hashlib.sha256(d).hexdigest()
def markers(s,codec):
 return json.dumps([(len(s[:m.start()].encode(codec)),m.group().encode(codec).hex()) for m in re.finditer(r'%[-+0# .\d]*[sdifuxXc]|\{[^{}]*\}|<[^<>]*>|\[[^\[\]]*\]|[\x00-\x1f\x7f\\]',s)],ensure_ascii=False,separators=(',',':'))
def native(d):
 end=endian(d);codec='utf-16-'+('be' if end=='>' else 'le');rows=[]
 for j,(key,ss) in enumerate(parse(d)):
  base=20+j*12;c,k,o=struct.unpack_from(end+'III',d,base);assert c==len(ss) and k==key;o+=base
  for h,s in enumerate(ss):
   q=struct.unpack_from(end+'I',d,o+h*4)[0]+base;raw=s.encode(codec)+b'\0\0';assert d[q:q+len(raw)]==raw
   rows.append((j,key,h,q,raw,s,markers(s,codec)))
 return rows
def rebuild(d,spans):
 out=bytearray(d);prev=0
 for q,raw in sorted(set(spans)):
  assert q>=prev and q+len(raw)<=len(d);out[q:q+len(raw)]=raw;prev=q+len(raw)
 assert bytes(out)==d
def csv_bytes(rows,fields):
 f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode('utf-8')
def make():
 src=(S/'files/MENU.MIX').read_bytes();fst=(S/'sys/fst.bin').read_bytes();items=archive(src)
 assert sha(src)==json.loads((OUT/'common_extra_sources.json').read_text(encoding='utf-8'))['source_sha256']
 assert repack(src,{})==src
 f=set(dict(fallback(items)));c=set(dict(common_extra(items))); selected=set(dict(english(items)))|f|c
 groups={};proof={};allids=set()
 for lang,(lo,hi) in GROUPS.items():
  rr={i-lo:i for i,(n,m,d) in enumerate(items) if lo<=i<=hi and endian(d)}
  assert len(rr)==306 and not allids&set(rr.values());allids.update(rr.values());groups[lang]=rr
  vocabulary={s for i in rr.values() for _,ss in parse(items[i][2]) for s in ss}
  assert all(w in vocabulary for w in WITNESSES[lang]),(lang,WITNESSES[lang])
  pair=list(rr.values());assert all(endian(items[x][2])!=endian(items[y][2]) and parse(items[x][2])==parse(items[y][2]) for x,y in zip(pair[::2],pair[1::2]))
  proof[lang]={'range':[lo,hi],'member_count':len(rr),'witness':WITNESSES[lang]}
 assert all(set(x)==set(groups['EN']) for x in groups.values())
 physical=[];wide=[];bankmeta=[];cells={};aux=[];missing=sourceonly=0
 parsed_banks={i:parse(d) for i,(n,m,d) in enumerate(items) if endian(d)}
 which={i:(lang,rel) for lang,rr in groups.items() for rel,i in rr.items()}
 for i,(name,meta,d) in enumerate(items):
  end=endian(d)
  if not end:continue
  lang,rel=which.get(i,('EN_fallback' if i in f else 'EN_common' if i in c else 'unassigned_aux',None))
  rows=native(d);spans=[(q,raw) for j,k,h,q,raw,s,mark in rows];rebuild(d,spans)
  # Gaps remain original non-text bytes, proved by offset and bank hash; no native source archive copied.
  bankmeta.append({'index':i,'name_hex':name.hex(),'meta_hex':meta.hex(),'sha256':sha(d),'size':len(d),'endian':end,'language':lang,'relative':rel,'records':len(parse(d)),'fields':len(rows),'header_hex':d[:20].hex()})
  for j,k,h,q,raw,s,mark in rows:
   physical.append({'member':i,'language':lang,'relative':rel if rel is not None else '', 'endian':end,'ordinal':j,'key':f'{k:08x}','slot':h,'offset':q,'raw_hex':raw.hex(),'text':s,'controls':mark,'canonical_EN':str(i in selected)})
   if rel is not None:cells.setdefault((rel,j,k,h),{})[lang]=s
 for key,rr in sorted(cells.items()):
  rel,j,k,h=key
  # Same physical relative index and ordered native key are verified independently; repeat keys keep row ordinal.
  for lang,member in groups.items():
   records=parsed_banks[member[rel]]
   if j<len(records):assert records[j][0]==k,(lang,rel,j,k)
  en=rr.get('EN')
  missing+=sum(lang not in rr for lang in groups)
  sourceonly+=sum(bool(s.strip()) and not (en or '').strip() for lang,s in rr.items() if lang!='EN')
  wide.append({'relative':rel,'ordinal':j,'key':f'{k:08x}','slot':h,'present':','.join(rr),'missing':','.join(x for x in groups if x not in rr),**rr})
 for i in sorted(set(k['index'] for k in bankmeta)-allids-f-c):aux.append(i)
 assert len(aux)==8 and len(bankmeta)==2874
 # HOME is a different, explicitly ordered SDK CSV namespace.
 home=[];home_meta=[]
 hashes=json.loads((OUT/'home_sources.json').read_text(encoding='utf-8'))
 cols=('JP','EN','DE','FR','ES','IT','NL','ZH','EN_variant','KO')
 for path,digest in sorted(hashes.items()):
  if not path.endswith('.csv'):continue
  raw=(S.parent/'home/files'/path).read_bytes();assert sha(raw)==digest and raw[:2]==b'\xfe\xff'
  t=raw[2:].decode('utf-16be');parsed=list(csv.reader(io.StringIO(t,newline=''),delimiter='\t'));lex=list(re.finditer(r'"(?:[^"]|"")*"[ ]*(?=\t|\r\n|$)',t))
  assert len(lex)==sum(map(len,parsed));spans=[];idx=0
  for row,ss in enumerate(parsed):
   for col,s in enumerate(ss):
    m=lex[idx];idx+=1;q=2+len(t[:m.start()].encode('utf-16be'));rb=m.group().encode('utf-16be')
    assert list(csv.reader(io.StringIO(m.group()),delimiter='\t'))==[[s]];spans.append((q,rb))
    home.append({'path':path,'row':row,'column':col,'language':cols[col],'offset':q,'raw_hex':rb.hex(),'text':s,'controls':markers(s,'utf-16be')})
  rebuild(raw,spans);home_meta.append({'path':path,'sha256':digest,'size':len(raw),'rows':len(parsed),'columns':len(parsed[0])})
 summary={'source_sha256':sha(src),'fst_sha256':sha(fst),'groups':proof,'native_banks':bankmeta,'home':home_meta,'unassigned_aux_members':aux,'counts':{'physical_cells':len(physical),'comparison_keys':len(wide),'missing_cells':missing,'source_only_nonempty':sourceonly,'HOME_cells':len(home),'markers':sum(len(json.loads(r['controls']))for r in physical+home)}}
 return {'dil_karsilastirma.csv':csv_bytes(wide,['relative','ordinal','key','slot','present','missing',*groups]),'dil_fiziksel.csv':csv_bytes(physical,list(physical[0])),'dil_home_fiziksel.csv':csv_bytes(home,list(home[0])),'dil_kaynak.json':(json.dumps(summary,ensure_ascii=False,indent=2)+'\n').encode('utf-8')},summary['counts']
def main():
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=ap.parse_args();files,counts=make()
 for n,data in files.items():
  p=OUT/n
  if args.export:p.write_bytes(data)
  else:assert p.read_bytes()==data,n
 source=archive((S/'files/MENU.MIX').read_bytes()); saved=collections.defaultdict(list)
 for r in csv.DictReader((OUT/'dil_fiziksel.csv').open(encoding='utf-8',newline='')):saved[int(r['member'])].append((int(r['offset']),bytes.fromhex(r['raw_hex'])))
 for i,(n,m,d) in enumerate(source):
  if endian(d):rebuild(d,saved[i])
 saved=collections.defaultdict(list)
 for r in csv.DictReader((OUT/'dil_home_fiziksel.csv').open(encoding='utf-8',newline='')):saved[r['path']].append((int(r['offset']),bytes.fromhex(r['raw_hex'])))
 for path,spans in saved.items():rebuild((S.parent/'home/files'/path).read_bytes(),spans)
 print('DIL HATA 0',counts)
if __name__=='__main__':main()
