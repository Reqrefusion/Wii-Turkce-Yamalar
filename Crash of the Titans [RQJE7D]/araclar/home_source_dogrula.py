"""Independent RQJE7D own-disc HOME recipe/identity verification."""
from pathlib import Path
import json,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RQJE7D/home/DATA/files/homebutton';WIT=ROOT.parent/'araclar/wit/wit.exe';DISC=Path(r'E:\wbfs\Crash of the Titans [RQJE7D]\RQJE7D.wbfs')
def _source_files():
    import os
    if os.environ.get("WII_RECORDED_FST") != "1":
        return subprocess.check_output([str(WIT),'FILES',str(DISC),'--psel','DATA']).decode('utf8','replace').splitlines()
    path = ROOT.parent / "raporlar/dosya-listeleri/RQJE7D.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    files = [s.replace("DATA/files/", "./files/", 1) if s.startswith("DATA/files/") else s
             for s in lines if s.startswith(("DATA/files/", "./files/")) and not s.endswith("/")]
    if not files:
        raise ValueError(f"Missing DATA entries in {path}")
    print("Recorded FST only, no live disc check:", path.name)
    return files

def verify():
 r=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf8'));assert r['game']=='RQJE7D' and Path(r['wbfs'])==DISC
 names={'home.csv','home_nosave.csv','homeBtn_ENG.arc'};assert set(r['entries'])==names
 lines=_source_files();paths={s[len('./files'):] for s in lines if s.startswith('./files/')}
 for name in names:
  a=r['entries'][name];assert a['disc']=='/homebutton/'+name and a['disc'] in paths
  data=(SOURCE/name).read_bytes();assert len(data)==a['size'] and hashlib.sha256(data).hexdigest()==a['sha256']
 print('HOME SOURCE HATA 0: three exact RQJE7D source paths / SHA256 / sizes')
