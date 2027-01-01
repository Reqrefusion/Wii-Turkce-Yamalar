"""Game-local HOME source resolver: exact own-disc extraction, no sibling fallback."""
from pathlib import Path
import hashlib,json,subprocess,argparse
ROOT=Path(__file__).resolve().parents[1];WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/home_sources.json'
MANIFEST=json.loads(RECIPE.read_text(encoding='utf8'));assert MANIFEST['game']=='RQJE7D';NAMES={k:v['sha256'] for k,v in MANIFEST['entries'].items()};assert set(NAMES)=={'home.csv','home_nosave.csv','homeBtn_ENG.arc'}
DEST=Path.home()/'AppData/Local/Temp/opencode/wii/RQJE7D/home/DATA';BASE=DEST/'files/homebutton'
def sha(data):return hashlib.sha256(data).hexdigest()
def guarded(name,data):
 r=MANIFEST['entries'][name];assert r['disc']=='/homebutton/'+name and len(data)==r['size'] and sha(data)==r['sha256'],name+' source SHA/size mismatch';return data
def fst():
 lines=subprocess.check_output([str(WIT),'files',MANIFEST['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={x[len('./files'):] for x in lines if x.startswith('./files/')};assert {r['disc'] for r in MANIFEST['entries'].values()}<=paths
 return paths
def prepare():
 fst();args=[str(WIT),'extract',MANIFEST['wbfs'],'--dest',str(DEST),'--overwrite','--psel','DATA']
 for r in MANIFEST['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)
 for name in NAMES:guarded(name,(BASE/name).read_bytes())
def source(name,allow_extract=True):
 assert name in NAMES
 if not (BASE/name).is_file():
  if not allow_extract:raise FileNotFoundError('Run araclar/home_source.py --extract to prepare the three RQJE7D sources')
  prepare()
 return guarded(name,(BASE/name).read_bytes())
def verify():
 fst()
 for name in NAMES:source(name,allow_extract=False)
 print('HOME source RQJE7D: 3 FST paths / source sizes and SHA256 exact; no other source')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');a=p.parse_args()
 if a.extract:prepare()
 verify()
