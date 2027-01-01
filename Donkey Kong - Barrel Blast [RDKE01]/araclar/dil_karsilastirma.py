#!/usr/bin/env python3
"""Lossless existing English native text inventory. No imaginary extra locales."""
from pathlib import Path
import argparse,csv,hashlib,io,json,struct
import dogrula as native
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def wordhex(a):return ''.join(f'{x:04X}' for x in a)
def export():
    lines=(ROOT.parent/'raporlar/dosya-listeleri/RDKE01.txt').read_text(encoding='utf8').splitlines()
    files={x for x in lines if x.startswith('./files/data/text/') and x.lower().endswith('.bin')}
    source=list(sorted(native.y.KAYNAK.glob('*.bin')))
    assert files=={'./files/data/text/'+f.name for f in source}
    with native.y.CSV.open(encoding='utf-8-sig',newline='') as f:canonical={r['EN']:r['TR'] for r in csv.DictReader(f)}
    rows=[];manifest=[];keys=set()
    for f in source:
        b=f.read_bytes();prefix,rr=native.native(b);n=len(rr);base=4+4*n;offsets=struct.unpack_from('>'+str(n)+'I',b,4)
        pool=list(prefix)
        for i,(units,tail,controls) in enumerate(rr):
            assert len(pool)==offsets[i]
            key=native.source_text(units);assert key in canonical;keys.add(key)
            rows.append((f.name,i,offsets[i],base+2*offsets[i],key,canonical[key],wordhex(units),wordhex(tail),json.dumps([wordhex(x) for x in controls],separators=(',',':')),'DEBUG_SOURCE' if f.name in native.y.DEBUG_FILES else 'SOURCE'))
            pool.extend(units);pool.extend(tail)
        rebuilt=struct.pack('>I',n)+struct.pack('>'+str(n)+'I',*offsets)+struct.pack('>'+str(len(pool))+'H',*pool)
        assert rebuilt==b
        manifest.append(dict(disc='/files/data/text/'+f.name,sha256=sha(b),size=len(b),records=n,prefix_hex=wordhex(prefix)))
    assert len(rows)==453 and len(keys)==len(canonical)==338
    dest=io.StringIO(newline='');w=csv.writer(dest,lineterminator='\n');w.writerow(['FILE','ORDINAL','UTF16_OFFSET','ABSOLUTE_OFFSET','EN','TR','RAW_UTF16_UNITS','TAIL_UTF16_UNITS','CONTROLS','STATE']);w.writerows(rows)
    meta=dict(game='RDKE01',source_language='EN',scope='All 70 original text BINs in FST; other source locale bank not identified in this USA disc. Developer test records kept separately by STATE.',files=manifest)
    print('DIL HATA 0',len(source),'native source BINs',len(rows),'physical records; full native bytes exact; no extra locale asserted')
    return {'dil_karsilastirma_fiziksel.csv':dest.getvalue().encode('utf8'),'dil_kaynaklari.json':(json.dumps(meta,indent=2)+'\n').encode('utf8')}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    for name,data in export().items():
        p=ROOT/'ceviri'/name
        if a.check:
            if p.suffix=='.csv':assert list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))==list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline='')))
            else:assert json.loads(data)==json.loads(p.read_bytes())
        else:p.write_bytes(data)
if __name__=='__main__':main()
