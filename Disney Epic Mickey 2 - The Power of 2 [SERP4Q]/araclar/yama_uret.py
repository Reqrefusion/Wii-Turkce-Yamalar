#!/usr/bin/env python3
"""Reproduce the official Turkish localisation without editing its content."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar')); import riivolution_xml

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Path.home()/'AppData/Local/Temp/opencode/wii/SERP4Q/kaynak/DATA/files'); a=ap.parse_args()
    manifest=json.loads((ROOT/'araclar/native_sources.json').read_text(encoding='utf8')); target=ROOT/'yama/riivolution/SERP4Q/files'; staged={}
    for name,info in manifest.items():
        assert (a.source/name).is_file(), name
        b=(a.source/info['source']).read_bytes();assert len(b)==info['size'] and hashlib.sha256(b).hexdigest()==info['sha256'], name
        from bind_font import bind_font
        staged[name]=bind_font(b) if name.endswith('UIfont_en.pak') else b
    existing={f.relative_to(target).as_posix() for f in target.rglob('*') if f.is_file()}
    if existing-set(staged): raise RuntimeError('Unexpected output preserved: '+str(existing-set(staged)))
    for name,b in staged.items():
        f=target/name; f.parent.mkdir(parents=True,exist_ok=True)
        if not f.is_file() or f.read_bytes()!=b: f.write_bytes(b)
    xml=target.parent.parent/'SERP4Q.xml'
    if not xml.is_file(): riivolution_xml.uret('SERP4Q',ROOT/'yama','Disney Epic Mickey 2 Türkçe Yama','araclar/yama_uret.py tarafından üretildi')
    print('4 native Turkish targets; source official bytes exact')

if __name__=='__main__':main()
