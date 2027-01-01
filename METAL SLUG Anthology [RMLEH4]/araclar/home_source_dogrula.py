"""Independent RMLEH4 HOME source recipe / real-disc FST verification."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMLEH4/home/DATA/files';WIT=ROOT.parent/'araclar/wit/wit.exe';DISC=Path(r'E:\wbfs\METAL SLUG Anthology [RMLEH4]\RMLEH4.wbfs')
def _source_files():
    import os
    if os.environ.get("WII_RECORDED_FST") != "1":
        return subprocess.check_output([str(WIT),'FILES',str(DISC),'--psel','DATA']).decode('utf8','replace').splitlines()
    path = ROOT.parent / "raporlar/dosya-listeleri/RMLEH4.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    files = [s.replace("DATA/files/", "./files/", 1) if s.startswith("DATA/files/") else s
             for s in lines if s.startswith(("DATA/files/", "./files/")) and not s.endswith("/")]
    if not files:
        raise ValueError(f"Missing DATA entries in {path}")
    print("Recorded FST only, no live disc check:", path.name)
    return files

def verify():
 r=json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf8'));assert r['game']=='RMLEH4' and Path(r['wbfs'])==DISC
 entries={f'{pre}/{n}' for pre in ('HomeButton2','HomeButton3') for n in ('home.csv','home_nosave.csv','homeBtn_ENG.arc')};assert set(r['entries'])==entries
 lines=_source_files();fst={p[len('./files'):] for p in lines if p.startswith('./files/')}
 for path in entries:
  a=r['entries'][path];assert a['disc']=='/'+path and a['disc'] in fst;data=(SOURCE/path).read_bytes();assert len(data)==a['size'] and hashlib.sha256(data).hexdigest()==a['sha256']
 print('HOME SOURCE HATA 0: six own-disc source paths / SHA256 / sizes')
