#!/usr/bin/env python3
"""Independent check: every official Turkish byte and real target path."""
import argparse,hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Path.home()/'AppData/Local/Temp/opencode/wii/SERP4Q/kaynak/DATA/files'); a=ap.parse_args()
    base=ROOT/'yama/riivolution'; manifest=json.loads((ROOT/'araclar/native_sources.json').read_text(encoding='utf8')); xml=ET.parse(base/'SERP4Q.xml').getroot(); actual={}
    assert xml.find('id').attrib['game']=='SERP'
    for entry in xml.findall('./patch/file'):
        d=entry.attrib['disc'].lstrip('/');e=entry.attrib['external'];assert d not in actual and e=='SERP4Q/files/'+d;actual[d]=e
    assert set(actual)==set(manifest) and len(actual)==4
    count=0
    for d,e in actual.items():
        m=manifest[d];assert (a.source/d).is_file();s=(a.source/m['source']).read_bytes();b=(base/e).read_bytes();from bind_font import bind_font
        assert (bind_font(s) if d.endswith('UIfont_en.pak') else s)==b and len(s)==m['size'] and hashlib.sha256(s).hexdigest()==m['sha256'];count+=len(b)
    assert {p.relative_to(base).as_posix() for p in (base/'SERP4Q').rglob('*') if p.is_file()}==set(actual.values())
    print(f'HATA 0: 4 official Turkish FST targets, {count} bytes verified with English font binding')

if __name__=='__main__':main()
