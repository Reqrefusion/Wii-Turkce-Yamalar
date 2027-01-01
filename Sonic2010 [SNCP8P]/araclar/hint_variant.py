"""Map the independently proven English X hint locale to the existing canonical Turkish rows."""
import csv,hashlib,re,struct
from pathlib import Path
from colours_codec import xtb
def sha(b):return hashlib.sha256(b).hexdigest()
def load(root,tr):
 with (root/'ceviri/hint_stg_x.csv').open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
 base={}
 for p in sorted((root/'ceviri').glob('metin.csv')):
  with p.open(encoding='utf-8-sig',newline='') as f:
   for r in csv.DictReader(f):base[r['ID']]=r
 result={}
 for r in rs:
  k=(r['GROUP'],int(r['INDEX']),r['KEY']);assert k not in result
  c=base[r['CANONICAL_ID']];assert c['EN']==r['EN_BASE'] and c['TR']==tr[c['EN']]
  assert r['EN_X'] and c['TR']
  sig=lambda t:re.findall(r'@@c#[0-9A-Fa-f]+\||@@|[\r\n]',t)
  assert sig(r['EN_X'])==sig(r['EN_BASE'])==sig(c['TR'])
  result[k]=(r,c['TR'])
 assert len(result)==170
 return result
def translations(raw,rows):
 result={}
 v=xtb(raw);assert len(v)==len(rows)
 raw_sha=sha(raw)
 for g,i,k,style,t,at,end in v:
  key=(g,i,k);r,tr=rows[key]
  assert raw_sha==r['X_BANK_SHA256'] and style==r['STYLE'] and t==r['EN_X'] and at==int(r['X_RECORD_OFFSET']) and sha(raw[at:end])==r['X_RECORD_SHA256']
  assert key not in result;result[key]=tr
 assert set(result)==set(rows)
 return result

def verify_e(raw,rows):
 v=xtb(raw);assert len(v)==len(rows)
 bank_sha=sha(raw);seen=set()
 for g,i,k,style,t,at,end in v:
  key=(g,i,k);r,_=rows[key]
  assert key not in seen;seen.add(key)
  assert bank_sha==r['E_BANK_SHA256'] and style==r['STYLE'] and t==r['EN_BASE'] and at==int(r['E_RECORD_OFFSET']) and sha(raw[at:end])==r['E_RECORD_SHA256']
 assert seen==set(rows)
