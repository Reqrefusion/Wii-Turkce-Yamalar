"""R69P36's own verified HOME source selector (only three WBFS assets)."""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/R69P36'
PREFIX='WiiResources/hbm/HomeButton2/'
EXTRACT_ROOT=TEMP/'home-source'
DEFAULT=EXTRACT_ROOT/'DATA/files'/PREFIX
BASE=Path(os.environ.get('R69P36_HOME_SOURCE',str(DEFAULT)))
WIT=ROOT.parent/'araclar/wit/wit.exe'
IMAGE=Path(r'E:\wbfs\Dirt 2 [R69P36]\R69P36.wbfs')
MANIFEST=ROOT/'varliklar/home_source_manifest.json'
def manifest():
    m=json.loads(MANIFEST.read_text(encoding='utf8'))
    assert m['title_id']=='R69P36' and m['prefix']==PREFIX
    assert set(m['files'])=={'home.csv','home_nosave.csv','homeBtn_ENG.arc'}
    return m['files']
NAMES={n:r['sha256'] for n,r in manifest().items()}

def source(name,base=None):
    assert name in NAMES
    p=(base or BASE)/name
    if not p.is_file():
        raise FileNotFoundError(f'{p}: run araclar/home_source.py --extract or supply --home-source / R69P36_HOME_SOURCE')
    b=p.read_bytes();r=manifest()[name]
    assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256'],p
    return b

def select(base=None):
    global BASE
    p=Path(base).resolve() if base is not None else BASE.resolve()
    for n in NAMES:source(n,p)
    BASE=p
    return BASE

def extract(image=IMAGE,dest=EXTRACT_ROOT):
    image=Path(image).resolve();dest=Path(dest).resolve()
    assert image.is_file() and dest.is_relative_to(TEMP.resolve()) and dest!=TEMP.resolve()
    # Verify exact title FST paths before writing selected files into the transient source folder.
    listing=subprocess.run([str(WIT),'files','--recurse',str(image)],check=True,capture_output=True,text=True,encoding='utf8',errors='replace').stdout
    paths={l.strip() for l in listing.splitlines()}
    assert {'DATA/files/'+PREFIX+n for n in NAMES}<=paths
    subprocess.run([str(WIT),'extract',str(image),'--dest',str(dest),*('--files=+/files/'+PREFIX+n for n in NAMES),'--overwrite'],check=True)
    p=dest/'DATA/files'/PREFIX
    return select(p)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('--extract',action='store_true')
    a.add_argument('--image',type=Path,default=IMAGE)
    a.add_argument('--extract-root',type=Path,default=EXTRACT_ROOT)
    a.add_argument('--source',type=Path,help='Existing extracted directory containing the three HOME files')
    x=a.parse_args()
    if x.extract:
        assert x.source is None
        p=extract(x.image,x.extract_root)
    else:p=select(x.source)
    print('R69P36 HOME source hash HATA 0:',p,', '.join(NAMES))
if __name__=='__main__':main()
