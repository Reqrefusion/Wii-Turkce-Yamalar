#!/usr/bin/env python3
"""Independent native BMG/font and Riivolution target checks."""
import csv,struct,re,os
from pathlib import Path
from xml.etree import ElementTree as ET
from font_dogrula import verify
G=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/R9IP01/kaynak/DATA/files/pikmin12'
Y=G/'yama/riivolution/R9IP01'
LANG=('EngEU','FreEU','GerEU','ItaEU','SpaEU')
def u32(b,i):return struct.unpack_from('>I',b,i)[0]
def parse(b):
    assert b[:8]==b'MESGbmg1' and u32(b,8)==len(b) and b[16]==2
    parts={};p=32
    for _ in range(u32(b,12)):
        t=b[p:p+4];n=u32(b,p+4)
        assert n>=8 and n%32==0 and p+n<=len(b) and t not in parts
        parts[t]=b[p:p+n];p+=n
    assert p==len(b) and set(parts)=={b'INF1',b'DAT1',b'MID1'}
    inf=parts[b'INF1'];dat=parts[b'DAT1'];n,w=struct.unpack_from('>HH',inf,8)
    texts=[];escapes=[]
    for i in range(n):
        p=8+u32(inf,16+i*w);buf=[];esc=[]
        while p+2<=len(dat):
            unit=dat[p:p+2]
            if unit==b'\0\0':break
            if unit==b'\0\x1a':
                size=dat[p+2];assert size>=4 and p+size<=len(dat)
                buf.append(f'[[{len(esc)}]]');esc.append(dat[p:p+size]);p+=size
            else:
                buf.append(unit.decode('utf-16-be'));p+=2
        else:raise ValueError('unterminated message')
        texts.append(''.join(buf));escapes.append(esc)
    # Remove only mutable offset fields; native metadata/padding remain exact.
    meta=bytearray(inf)
    for i in range(n):meta[16+i*w:20+i*w]=b'\0'*4
    return b[:8]+b[12:32],parts[b'MID1'],bytes(meta),texts,escapes
def main():
    source=(S/'EngEU/message/pik12message.bmg').read_bytes()
    a=parse(source)
    with (G/'ceviri/msbt/R9IP01.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==137==len(a[3]) and [r['EN'] for r in rows]==a[3]
    assert [r['anahtar'] for r in rows]==[f'pik12message_{i}' for i in range(137)]
    expected=[r['TR'] if r['TR'].strip() else r['EN'] for r in rows]
    for en,tr in zip(a[3],expected):
        assert en.count('\n')==tr.count('\n')
        assert re.findall(r'\[\[\d+\]\]',en)==re.findall(r'\[\[\d+\]\]',tr)
    font=(S/'EngEU/font/pikmin12.brfnt').read_bytes()
    outputs=[];targets=[]
    for d in LANG:
        p=Y/'files/pikmin12'/d/'message/pik12message.bmg';b=parse(p.read_bytes())
        assert a[:3]==b[:3] and b[3]==expected and a[4]==b[4],d
        f=Y/'files/pikmin12'/d/'font/pikmin12.brfnt';outputs.append(f.read_bytes())
        targets.extend([p,f])
    assert len(set(outputs))==1
    verify(font,outputs[0])
    from gameplay_ascii_dogrula import real_fst
    from gameplay_full import verify as verify_ascii
    targets.extend(verify_ascii())
    adlar=sorted((Y/'files/pikmin1/EU/dataDir/intro/eng_tex').glob('map*.bti'));assert len(adlar)==5;targets.extend(adlar)  # bolge_adlari.py
    # Bilek kayışı ve HOME dosyaları kendi araçlarınca üretilir.
    for kok in ('Wii_Strap_Reminder','hbm'):
        targets.extend(p for p in (Y/'files'/kok).rglob('*') if p.is_file())
    xml=ET.parse(Y.with_suffix('.xml'))
    disc=[n.attrib['disc'] for n in xml.iter('file')]
    assert set(disc)=={'/'+p.relative_to(Y/'files').as_posix() for p in targets} and len(disc)==len(targets) and set(disc)<=real_fst()
    assert {n.attrib['external'] for n in xml.iter('file')}=={p.relative_to(Y.parent).as_posix() for p in targets}
    assert set(targets)=={p for p in (Y/'files').rglob('*') if p.is_file()}
    print('HATA 0 |',len(rows),'source rows /',sum(a!=b for a,b in zip(a[3],expected)),'changed /',len(targets),'targets /',sum(p.stat().st_size for p in targets),'bytes')
if __name__=='__main__':main()
