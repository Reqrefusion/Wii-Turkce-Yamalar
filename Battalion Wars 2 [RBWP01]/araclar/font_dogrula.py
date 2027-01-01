#!/usr/bin/env python3
"""Read-only native FNC lookup + BTF atlas audit (not a font-coverage pass)."""
import argparse,collections,csv,struct
from pathlib import Path
from dogrula import str_parse,D,G
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01'
SOURCE=TEMP/'kaynak/DATA/files/Data/font'
ATLAS=TEMP/'font-audit/DATA/files/Data/font'
GLOBAL=('Chisel_CN','Chisel_CN_L','Chisel_CN_O','Debugging','Techno_HB')
MODEL=('ModelView/fonta','ModelView/tcktape')
BANKS=TEMP/'font-audit-alltext/DATA/files/Data/Strings'
DONORS='ÐðÞþØø'
TR='ÇçÖöÜüĞğİıŞş'
def le(b,o):return int.from_bytes(b[o:o+4],'little')
def be(b,o):return int.from_bytes(b[o:o+4],'big')
def lookup_font(b):
    assert b[:4]==b'fnc0' and int.from_bytes(b[4:6],'little')==1
    pages=int.from_bytes(b[6:8],'little')
    first=le(b,8);last=le(b,12)
    assert (first,last)==(32,246)
    off=len(b)-512
    lookup=struct.unpack_from('<256H',b,off)
    assert tuple(lookup[32:127])==tuple(range(32,127))
    assert sorted(x for x in lookup if x)==list(range(first,last+1))
    assert all(lookup[i]==0 for i in range(32))
    metrics={}
    for gid in range(first,last+1):
        adv,count,index=struct.unpack_from('<IHH',b,16+8*(gid-first))
        layer_count=count&255;kern_count=count>>8
        pos=24+index*8
        assert pos>=16+8*(last-first+1) and pos+8*layer_count+4*kern_count<=off
        if layer_count:
            records=[struct.unpack_from('<H6B',b,pos+8*i) for i in range(layer_count)]
            assert all(pg<pages and w and h for pg,x,y,xb,yb,w,h in records)
        else:records=[]
        metrics[gid]=(adv,records)
    return pages,lookup,metrics

def decode_atlas(b):
    assert b[:4] in (b'FTBG',b'FTBX') and le(b,4)==len(b)-8
    n=le(b,8);p=12;pages=[]
    for _ in range(n):
        tag=b[p:p+4];z=le(b,p+4);d=b[p+8:p+8+z];p+=8+z
        if tag==b'DXTG':
            w,h=struct.unpack_from('>2I',d,32)
            kind=d[52:56][-2:]
            assert kind in (b'8I',b'AI',b'XT')
            assert d[112:116]==b' PIM'
            raw=d[120:120+w*h]
            # This title's FNC glyph pages are I8/IA4; extra mip levels may
            # follow the first level. Some unused tiny atlas pages have other
            # encodings and are only dimension-validated below.
            fmt='I8' if kind==b'8I' else 'IA4' if kind==b'AI' else 'unproven'
        elif tag==b'TXET':
            w,h=struct.unpack_from('<2I',d,16)
            if d[32:34]==b'P8':
                assert d[84:88]==b' LAP' and le(d,88)==512 and d[604:608]==b' PIM'
                raw=d[612:612+w*h];fmt='P8'
            else:
                assert d[32:40]==b'A8R8G8B8' and d[84:88]==b' PIM'
                raw=d[92:92+4*w*h];fmt='RGBA8'
        else:raise AssertionError(tag)
        assert w>0 and h>0 and w%8==0 and h%4==0
        pages.append((w,h,fmt,raw))
    assert len(pages)==n and p==len(b)
    return pages

def pixels(pages,record):
    pg,x,y,xb,yb,w,h=record
    aw,ah,fmt,raw=pages[pg]
    assert x+w<=aw and y+h<=ah
    if fmt=='unproven':return None
    out=bytearray()
    for Y in range(y,y+h):
      for X in range(x,x+w):
        if fmt=='RGBA8':
            pos=((Y//4)*(aw//4)+X//4)*64+2*((Y%4)*4+X%4)
            val=raw[pos+1] # color plane: the opaque Debugging face
        else:
            pos=((Y//4)*(aw//8)+X//8)*32+(Y%4)*8+X%8
            val=raw[pos]
        out.append(val)
    return bytes(out)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=SOURCE)
    ap.add_argument('--atlas',type=Path,default=ATLAS)
    ap.add_argument('--banks',type=Path,default=BANKS)
    a=ap.parse_args()
    freq=collections.Counter()
    for path in D.glob('*.str'):
        _,_,records=str_parse(path.read_bytes())
        for row in records:
            if row[7]:freq.update(row[7])
    source_freq=collections.Counter(); bank_records=0
    banks=sorted(a.banks.glob('*.str'))
    for bank in banks:
        n,_,records=str_parse(bank.read_bytes()); bank_records+=n
        for row in records:
            for field in (1,2,3,7):
                if row[field]:source_freq.update(row[field])
    assert len(banks)==502 and bank_records==68582
    assert all(source_freq[c]==0 and freq[c]==0 for c in DONORS)
    with (G/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:
        translations=list(csv.DictReader(f))
    assert all(not any(c in row['TR'] for c in DONORS) for row in translations)
    print('Alias candidate audit:',len(banks),'native banks,',bank_records,'records; 6 donor characters unused')
    expected=None
    for name in GLOBAL+MODEL:
        raw=((a.source if name in GLOBAL else a.atlas)/(name+'0.fnc')).read_bytes()
        np,lookup,metrics=lookup_font(raw)
        if expected is None:expected=lookup
        assert lookup==expected
        for c in DONORS:
            gid=lookup[ord(c)]
            assert gid and len(metrics[gid][1])==1
            assert struct.unpack_from('<H',raw,16+8*(gid-32)+4)[0]==1
        pages=decode_atlas((a.atlas/(name+'.btf')).read_bytes())
        assert len(pages)>=np
        checked=0
        for c in 'AIgÇçÖöÜü':
            gid=lookup[ord(c)];adv,records=metrics[gid]
            assert adv and records
            layers=[pixels(pages,r) for r in records]
            assert all(layer is not None and any(layer) and len(set(layer))>1 for layer in layers),(name,c)
            checked+=len(layers)
        # Every actual atlas rectangle is in bounds even for blank and unused glyphs.
        for _,records in metrics.values():
            for pg,x,y,xb,yb,w,h in records:
                aw,ah,*_=pages[pg]
                assert x+w<=aw and y+h<=ah
        supported={c for c in TR if ord(c)<256 and lookup[ord(c)]}
        missing=[c for c in TR if c not in supported]
        assert set(missing)==set('ĞğİıŞş')
        print(name,np,'pages; 215 real lookups;',checked,'bitmap samples; missing:', ''.join(missing))
    unsupported={c:n for c,n in freq.items() if ord(c)>255}
    print('Unmapped U+0100+:',[(f'U+{ord(c):04X}',n) for c,n in sorted(unsupported.items())])
    print('ORIGINAL SOURCE FONT NOT COMPLETE:',sum(unsupported.values()),'physical characters in 70 STR; 6 missing Turkish glyph codes')
    print('Original-source FNC/BTF structure audit passed; actual additive patches separately validated by dogrula.py (all seven font pairs).')
if __name__=='__main__':main()
