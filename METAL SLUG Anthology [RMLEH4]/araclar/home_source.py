"""RMLEH4 game-local HOME source resolver; no sibling source dependency."""
from pathlib import Path
import hashlib,json,subprocess,argparse
ROOT=Path(__file__).resolve().parents[1];WIT=ROOT.parent/'araclar/wit/wit.exe';RECIPE=ROOT/'ceviri/home_sources.json';MANIFEST=json.loads(RECIPE.read_text(encoding='utf8'));assert MANIFEST['game']=='RMLEH4'
PATHS={f'{p}/{n}' for p in ('HomeButton2','HomeButton3') for n in ('home.csv','home_nosave.csv','homeBtn_ENG.arc')};assert set(MANIFEST['entries'])==PATHS
DEST=Path.home()/'AppData/Local/Temp/opencode/wii/RMLEH4/home/DATA';BASE=DEST/'files'
def guarded(path,data):
 r=MANIFEST['entries'][path];assert r['disc']=='/'+path and len(data)==r['size'] and hashlib.sha256(data).hexdigest()==r['sha256'],path+' source SHA/size mismatch';return data
def fst():
 lines=subprocess.check_output([str(WIT),'files',MANIFEST['wbfs'],'--psel','DATA']).decode('utf8','replace').splitlines();paths={s[len('./files'):] for s in lines if s.startswith('./files/')};assert {r['disc'] for r in MANIFEST['entries'].values()}<=paths
 return paths
def prepare():
 fst();args=[str(WIT),'extract',MANIFEST['wbfs'],'--dest',str(DEST),'--overwrite','--psel','DATA']
 for r in MANIFEST['entries'].values():args+=['--files','+/files'+r['disc']]
 subprocess.run(args,check=True)
 for path in PATHS:guarded(path,(BASE/path).read_bytes())
def source(path,allow_extract=True):
 assert path in PATHS
 if not (BASE/path).is_file():
  if not allow_extract:raise FileNotFoundError('Run araclar/home_source.py --extract to prepare six RMLEH4 sources')
  prepare()
 return guarded(path,(BASE/path).read_bytes())
def verify():
 fst()
 for path in PATHS:source(path,allow_extract=False)
 print('HOME source RMLEH4: six true FST paths / SHA256 / sizes exact')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--extract',action='store_true');a=p.parse_args()
 if a.extract:prepare()
 verify()
