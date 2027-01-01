"""RMVE69 native structural repair; original user CSV payload reproduced exactly."""
from pathlib import Path
import csv,html,re,json,hashlib,os,tempfile,sys,argparse
import gfn_native,loc_native
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT.parent;sys.path.insert(0,str(REPO/'araclar'));import riivolution_xml
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMVE69/kaynak/files/data';OUT=ROOT/'yama/riivolution/RMVE69/files/data';WORK=ROOT/'varliklar/gfn';GUARD=ROOT/'ceviri/viv_guard.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def atomic(p,b):
 if p.exists() and p.read_bytes()==b:return
 p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(b);q=Path(f.name)
 try:os.replace(q,p)
 finally:q.unlink(missing_ok=True)
def viv_payload(b,tr):
 assert b[:2]==bytes.fromhex('c0fb') and len(b)-28==int.from_bytes(b[9:12],'big') and b[28:30]==bytes.fromhex('fffe')
 x=b[28:].decode('utf-16-le');q=re.sub(r'<english value="([^"]*)"',lambda m:'<english value="'+(html.escape(tr[m[1]],quote=True).replace('&#x27;','&apos;') if m[1] in tr else m[1])+'"',x).encode('utf-16-le')
 return q
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=SOURCE);p.add_argument('--loc-source',type=Path,default=loc_native.SOURCE);a=p.parse_args();src=a.source;guard=json.loads(GUARD.read_text(encoding='utf8'));outputs={}
 for name,r in guard['fonts'].items():
  q=src/name;assert sha(q.read_bytes())==r['source_sha256'];outputs[OUT/name]=gfn_native.build(q,WORK/q.stem)
 with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:tr={r['EN']:r['TR'] for r in csv.DictReader(f) if r['TR'].strip()}
 for name,r in guard['viv'].items():
  b=(src/name).read_bytes();assert sha(b)==r['source_sha256'];payload=viv_payload(b,tr);assert sha(payload)==r['payload_sha256'] and len(payload)==r['translated_payload_size']
  header=bytearray(b[:28]);header[9:12]=len(payload).to_bytes(3,'big');outputs[OUT/name]=bytes(header)+payload
 prior=json.loads(loc_native.GUARD.read_text(encoding='utf8'))['prior_payloads']
 assert len(outputs)==27 and {p.relative_to(OUT).as_posix():sha(v) for p,v in outputs.items()}==prior
 outputs.update({OUT/name:data for name,data in loc_native.outputs(a.loc_source).items()})
 assert len(outputs)==34 and not [p for p in OUT.rglob('*') if p.is_file() and p not in outputs]
 # All source/translation/plan guards run before any output file is replaced.
 for p,data in outputs.items():atomic(p,data)
 riivolution_xml.uret('RMVE69',ROOT/'yama','Medal of Honor Heroes 2 Türkçe Yama','GFN + strings.viv + LOCL çevirisi')
 print('34 files; 8 native fonts, 19 guarded VIV payloads, 7 LOCL banks')
if __name__=='__main__':main()
