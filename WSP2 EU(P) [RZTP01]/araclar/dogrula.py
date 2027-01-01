#!/usr/bin/env python3
'''Bağımsız Yaz0/U8/BMG/BRFNT/XML doğrulaması.'''
import csv,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
from font_dogrula import compare,font
G=Path(__file__).resolve().parent.parent
K=Path.home()/'AppData/Local/Temp/opencode/wii/RZTP01/kaynak/DATA/files'
Y=G/'yama/riivolution'
P=Y/'RZTP01/files'
LANGS=('EN','FR','GE','IT','SP')
def u32(b,i):return struct.unpack_from('>I',b,i)[0]
def yaz0(raw):
    assert raw[:4]==b'Yaz0'
    n=u32(raw,4);i=16;out=bytearray()
    while len(out)<n:
        flag=raw[i];i+=1
        for mask in (128,64,32,16,8,4,2,1):
            if len(out)==n:break
            if flag&mask:out.append(raw[i]);i+=1
            else:
                w=struct.unpack_from('>H',raw,i)[0];i+=2
                d=(w&4095)+1;m=w>>12
                if m:m+=2
                else:m=raw[i]+18;i+=1
                assert d<=len(out) and len(out)+m<=n
                for _ in range(m):out.append(out[-d])
    assert not any(raw[i:])
    return bytes(out)
def u8(b):
    assert b[:4]==b'U\xaa8-'
    root,header,data=struct.unpack_from('>III',b,4)
    n=u32(b,root+8);strings=root+n*12;end=root+header
    assert root==32 and strings<=end<=data<=len(b) and data%32==0
    assert b[root]==1 and u32(b,root+4)==0
    paths={};stack=[('',n)];metadata=[]
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        at=root+i*12;kind=b[at];nameoff=int.from_bytes(b[at+1:at+4],'big')
        name=b[strings+nameoff:b.index(0,strings+nameoff,end)].decode('latin1')
        key=stack[-1][0]+'/'+name;off,size=struct.unpack_from('>II',b,at+4)
        assert key not in paths
        if kind==1:
            assert i<size<=stack[-1][1];paths[key]=None;stack.append((key,size))
        else:
            assert kind==0 and off>=data and off+size<=len(b)
            paths[key]=b[off:off+size]
        metadata.append((key,kind,nameoff))
    return paths,metadata,(root,header,data,b[strings:end])
def bmg(b):
    assert b[:8]==b'MESGbmg1' and u32(b,8)==len(b) and b[16]==2
    sections={}; p=32
    for _ in range(u32(b,12)):
        tag=b[p:p+4];n=u32(b,p+4)
        assert n>=8 and n%32==0 and p+n<=len(b) and tag not in sections
        sections[tag]=b[p:p+n];p+=n
    assert p==len(b) and list(sections)==[b'INF1',b'DAT1',b'MID1']
    inf,dat,mid=[sections[x] for x in sections]
    n,es=struct.unpack_from('>HH',inf,8)
    assert es==12 and struct.unpack_from('>H',mid,8)[0]==n
    messages=[];controls=[];attrs=[];absent=[]
    for i in range(n):
        p=16+es*i;off=u32(inf,p);attrs.append(inf[p+4:p+es])
        absent.append(off==0)
        if not off:messages.append('');controls.append([]);continue
        pos=8+off;assert off%2==0 and pos<len(dat)
        text=[];esc=[];raw=bytearray()
        while True:
            assert pos+2<=len(dat)
            x=dat[pos:pos+2]
            if x==b'\0\0':break
            if x==b'\0\x1a':
                size=dat[pos+2];assert size>=4 and size%2==0 and pos+size<=len(dat)
                if raw:text.append(raw.decode('utf-16-be'));raw.clear()
                esc.append(dat[pos:pos+size]);text.append(f'[[{len(esc)-1}]]');pos+=size
            else:raw+=x;pos+=2
        if raw:text.append(raw.decode('utf-16-be'))
        messages.append(''.join(text));controls.append(esc)
    return messages,controls,attrs,absent,mid
def signature(s):return re.findall(r'\[\[\d+\]\]',s),re.findall('[\ue000-\uf8ff]',s),s.count('\n')
def main():
    rows=list(csv.DictReader((G/'ceviri/msbt/RZTP01.csv').open(encoding='utf-8-sig',newline='')))
    a,ma,ha=u8(yaz0((K/'EN/Message/message.carc').read_bytes()))
    assert set(a)=={'/sports2.bmg'}
    src,cs,attrs,absent,mid=bmg(a['/sports2.bmg'])
    assert len(src)==len(rows)==3398
    expected=[]
    for i,(r,s) in enumerate(zip(rows,src)):
        assert (r['anahtar'],r['EN'])==(f'sports2_{i}',s)
        t=r['TR'] if r['TR'].strip() else s
        assert signature(s)==signature(t);expected.append(t)
    # The patch deliberately uses the English source layout/escape template for
    # all five languages, with identical native MID1 IDs across the PAL sources.
    for lang in LANGS:
        rel=f'{lang}/Message/message.carc'
        if (K/rel).is_file():
            l,_,_=u8(yaz0((K/rel).read_bytes()))
            ls,lc,la,lb,lm=bmg(l['/sports2.bmg'])
            assert len(ls)==3398 and lm==mid and lb==absent
        b,mb,hb=u8(yaz0((P/rel).read_bytes()))
        assert set(b)==set(a) and ma==mb and ha==hb
        assert bmg(b['/sports2.bmg'])==(expected,cs,attrs,absent,mid)
    filled=sum(bool(r['TR'].strip()) for r in rows)
    changed=sum(s!=t for s,t in zip(src,expected))
    print(f'BMG: {len(src)} kaynak, {filled} dolu, {changed} farklı TR; {len(src)*5} fiziksel; kontrol/PUA/satır sonu/INF1/MID1 birebir')
    fa,_,_=u8(yaz0((K/'EN/Font/font.carc').read_bytes()))
    original=yaz0((K/'EN/Font/font.carc').read_bytes());before=None
    used=set(''.join(expected))-set('\r\n\t')
    for lang in LANGS:
        raw=(P/lang/'Font/font.carc').read_bytes()
        if before is not None:assert before==raw
        before=raw
        data=yaz0(raw);fb,_,_=u8(data);assert fa.keys()==fb.keys()
        compare(original,data,used)
        for path,blob in fb.items():
            if blob is not None and path.endswith('.brfnt'):
                cmap,_=font(blob)
                assert all(ord(c) in cmap for c in 'çÇğĞıİöÖşŞüÜ')
    entries=ET.parse(Y/'RZTP01.xml').getroot()
    assert entries.find('id').get('game')=='RZTP'
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import strap_ortak;strap_ortak.dogrula('RZTP01')
    fs=[e for e in entries.findall('.//file') if not strap_ortak.strap_mi(e.get('disc'))]
    paths={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file() and not strap_ortak.strap_mi(p)}
    assert len(fs)==len(paths)==10
    assert {e.get('external') for e in fs}=={'RZTP01/files/'+p for p in paths}
    for e in fs:
        name=e.get('external').removeprefix('RZTP01/files/')
        assert e.get('disc') in ('/'+name,'/files/'+name)
    print(f'{len(paths)} hedef; {sum((P/p).stat().st_size for p in paths)} B; HATA 0')
if __name__=='__main__':main()
