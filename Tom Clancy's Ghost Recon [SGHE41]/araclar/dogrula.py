"""Independent SGHE41 native NLOC, font resources, editable inputs and Riivolution checks."""
from pathlib import Path
import csv,struct,collections,xml.etree.ElementTree as ET
from font_uret import load
from font_dogrula import verify_pair,verify_source

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SGHE41/kaynak/DATA/files'
OUT=ROOT/'yama/riivolution/SGHE41/files'

def parse_loc(b,packed=False):
    assert b[:4]==b'NLOC' and len(b)>=20
    n=int.from_bytes(b[12:16],'big');assert n==771
    base=20+8*n;assert base<=len(b)
    table=[struct.unpack_from('>II',b,20+8*i) for i in range(n)]
    unique={}
    for off in sorted({o for h,o in table}):
        pos=base+off*2;assert pos+2<=len(b)
        end=pos
        while end+2<=len(b) and b[end:end+2]!=b'\0\0':end+=2
        assert end+2<=len(b)
        unique[off]=(b[pos:end].decode('utf-16-be','strict'),end+2)
    if packed:
        expect=base
        for off,(text,end) in unique.items():
            assert base+2*off==expect
            expect=end
        assert expect==len(b)
    return table,[unique[o][0] for h,o in table]

def verify():
    src=(SOURCE/'art/FE/english.loc').read_bytes();dst=(OUT/'art/FE/english.loc').read_bytes()
    a,s=parse_loc(src);b,t=parse_loc(dst,True)
    assert src[:20]==dst[:20] and [x[0] for x in a]==[x[0] for x in b]
    alias={};reverse={}
    for x,y in zip(a,b):
        assert alias.setdefault(x[1],y[1])==y[1] and reverse.setdefault(y[1],x[1])==x[1]
    rows=list(csv.DictReader((ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==len(s)==len(t)==771
    assert [r['EN'] for r in rows]==s
    assert [(r['TR'] if r['TR'].strip() else r['EN']) for r in rows]==t
    print('NLOC HATA 0',len(s),'physical',len(set(s)),'source unique',sum(x!=y for x,y in zip(s,t)),'changed; hash/offset/UTF16BE exact')
    plan=load();cnt=collections.Counter();coverage={}
    for name in plan.fonts:
        sp=SOURCE/'art/FE/fonts'/name;raw=sp.read_bytes();e,strip=plan.source_and_strip(name,raw)
        if e is None:
            cov=verify_source(raw);assert len(cov)==12 and not (OUT/'art/FE/fonts'/name).exists()
            print(name,'source-exact',len(cov),'/12')
        else:
            q=(OUT/'art/FE/fonts'/name).read_bytes();assert plan.rebuild(name,raw)==q
            old,added,cov,bp,mp=verify_pair(raw,q,e,strip)
            cnt['fonts']+=1;cnt['added']+=added;cnt['base_pixels']+=bp;cnt['mip_pixels']+=mp
            print(name,old,'original',added,'new',len(cov),'/12 coverage, base/mip texels',bp,mp)
        coverage[name]=cov
    assert cnt['fonts']==3 and cnt['added']==28
    expected={'/art/FE/english.loc'}|{'/art/FE/fonts/'+name for name,e in plan.fonts.items() if e['strip']}
    xml=ET.parse(ROOT/'yama/riivolution/SGHE41.xml').getroot();assert xml.find('id').get('game')=='SGHE'
    nodes=xml.findall('./patch/file')
    assert len(nodes)==len(expected)==4 and {n.get('disc') for n in nodes}==expected
    assert all(n.get('external')=='SGHE41/files'+n.get('disc') and (SOURCE/n.get('disc').lstrip('/')).is_file() for n in nodes)
    actual={'/'+x.relative_to(OUT).as_posix() for x in OUT.rglob('*') if x.is_file()}
    assert actual==expected
    print('FONT HATA 0',dict(cnt),'coverage',coverage)
    print('HATA 0',len(actual),'FST',sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()),'B; residual Turkish font coverage documented')
if __name__=='__main__':verify()
