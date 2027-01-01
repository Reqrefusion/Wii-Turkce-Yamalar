"""C'deki üretilmiş yamaları denetler. Özgün disk karşılaştırması yapmaz."""
import csv, hashlib, json, sys, subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
GAMES=('RVYP52','RZJP69','S2EP41','SMOY41','SF8P01','SC2E8P')

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def ff(v):
    records=rows(v.CSV)
    tr={r['ANAHTAR']:(r['EN'],v.Y.tr_kodla(r['TR'])) for r in records}
    assert len(tr)==len(records)>0
    seen=set()
    for path in v.CIKTI.glob('*.ff'):
        data=v.ff_coz(path.read_bytes())
        assert int.from_bytes(data[:4],'big')+40==len(data),path
        for a,b,c,n in v.Y.localize_bul(data,tr=True):
            key=data[c:c+n].decode('ascii')
            en,encoded=tr[key]
            value=data[a:a+b]
            if len(encoded)<=b:
                assert value==encoded.ljust(b,b' '),(path.name,key)
            else:
                assert value.decode('latin1')==en,(path.name,key,value,en)
            seen.add(key)
    assert seen==set(tr),(len(seen),len(tr),sorted(set(tr)-seen)[:5])
    return len(seen)

def abe(v):
    expected=Counter((r['Dosya'],int(r['Nesne']),int(r['Sira']),int(r['Key'],16),r['TR']) for r in rows(v.CSV))
    found=Counter()
    with v.DST.open('rb') as f:
        if hasattr(v,'abe_sabitler'):
            count,start=v.abe_sabitler(f.read(64))
            records=v.abe_kayitlar(v.blok_oku(f,0,start),count)
        else:
            start=0x36FEC
            records=v.abe_kayitlar(f.read(start))
        assert start+sum(e['slot'] for e in records)==v.DST.stat().st_size
        for key in v.HEDEFLER:
            entry,=[r for r in records if r['ad']==key+'.bin']
            data=v.abe_veri(f,entry)
            assert len(data)+96==entry['slot'],key
            for i,obj in enumerate(v.metin_oku(data)):
                if obj['kind']=='stub':continue
                for j,(k,off,_) in enumerate(obj['entries']):
                    found[key,i,j,k,obj['phys'][off]]+=1
    assert not v.hata and found==expected and found,(v.hata,len(found),len(expected))
    for name in v.FONTLAR:
        b=v.BK.brfnt_bul((v.RI/'files'/name).read_bytes())
        cm=v.BK.cmap_oku(b,v.BK.bloklar(b))
        assert all(ord(c) in cm for c in 'ğĞıİşŞçÇöÖüÜ'),name
    return sum(found.values())

def geom(v):
    folder=v.PATCH/'RZJP69/files'
    data=v.native((folder/'Filelist.000.text').read_bytes()[2048:])
    font=v.native((folder/'Filelist.000.font').read_bytes())
    table=(folder/'Filelist.bin').read_bytes()
    assert v.four(table,20+2*28)==len(font)
    assert len(data)>80
    expected=Counter((int(r['BOLUM'],16),int(r['SIRA']),int(r['HASH'],16),r['TR']) for r in rows(v.ROOT/'ceviri/strings.csv'))
    for lang in (0x0801,0x0803):
        actual=Counter((k&65535,i,h,s) for k,(_,_,items) in v.parse(data).items() if k>>16==lang for i,(h,s,_) in enumerate(items))
        assert expected==actual and actual,(lang,len(expected),len(actual))
    return sum(expected.values())

def sha(b):
    return hashlib.sha256(b).hexdigest()

def parts(v,game,root,files):
    m=json.loads((root.parent/'manifest.json').read_text('utf8'))
    records,hashes=v.y.rows() if game=='SF8P01' else v.y.input_rows()
    assert m['csv']==hashes and m['keys']==len(records)
    assert m['source_refs']==sha((root.parents[1]/'ceviri/source_refs.json').read_bytes())
    entries={e.attrib['external']:e for e in files}
    assert len(entries)==len(files)
    size=0
    for a in m['archives']:
        name=a.get('path',a.get('name'))
        end=0
        for part in a['parts']:
            path=part['file']
            e=entries.pop(path)
            b=(root/path).read_bytes()
            pos=int(e.get('offset'),0)
            assert e.get('disc').lstrip('/')==name,(name,e.get('disc'))
            assert pos==part['offset']>=end and pos%4==0
            assert len(b)==part['length']==int(e.get('length'),0) and sha(b)==part['sha'],path
            assert e.get('resize')==('true' if part['resize'] else 'false')
            end=pos+len(b)
            size+=len(b)
        assert end<=a.get('size',a.get('patch_length'))
    assert not entries and size==m['bytes'],(len(entries),size,m['bytes'])
    return len(records)

def check(game):
    folder,=(x for x in ROOT.iterdir() if x.name.endswith('['+game+']'))
    sys.path.insert(0,str(folder/'araclar'))
    import dogrula as v
    root=folder/'yama/riivolution'
    xml=ET.parse(root/(game+'.xml'))
    ident=xml.find('id')
    assert ident.get('game')==game[:4] and ident.get('developer',game[4:])==game[4:]
    files=xml.findall('./patch/file')
    if game=='RZJP69':
        table=(root/game/'files/Filelist.bin').read_bytes()
        eof=v.four(table,20+13*28+20)
        assert len(files)==3 and [e.get('disc') for e in files]==['/Filelist.bin','/Filelist.000','/Filelist.000']
        for e,start,resize,suffix in zip(files[1:],(262144,eof-2048),('false','true'),('font','text')):
            assert e.get('external')==game+'/files/Filelist.000.'+suffix
            assert int(e.get('offset'),0)==start and e.get('resize')==resize
            assert (root/e.get('external')).stat().st_size==int(e.get('length'),0)
    actual={p.relative_to(root).as_posix() for p in (root/game).rglob('*') if p.is_file()}
    assert len(actual)==len(files) and actual and actual=={e.attrib['external'].lstrip('/') for e in files}
    if game in ('S2EP41','SMOY41','RVYP52'):
        assert all(e.get('external')==game+'/files'+e.get('disc') for e in files)
    if game in GAMES[-2:]:
        count=parts(v,game,root,files)
    else:
        count={'RVYP52':ff,'RZJP69':geom,'SMOY41':abe,'S2EP41':abe}[game](v)
    print(game,'YEREL OK',len(files),'XML',count,'CSV')

if __name__=='__main__':
    if not __debug__:raise SystemExit('Python -O desteklenmiyor')
    if len(sys.argv)==1:
        results=[subprocess.call([sys.executable,'-B',__file__,g]) for g in GAMES]
        sys.exit(int(any(results)))
    if len(sys.argv)!=2 or sys.argv[1] not in GAMES:raise SystemExit(str(GAMES))
    check(sys.argv[1])
