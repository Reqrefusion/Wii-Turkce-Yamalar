#!/usr/bin/env python3
'''Bağımsız Yaz0/U8/BMG/BRFNT/XML doğrulaması.'''
import csv,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
from font_dogrula import compare,font
G=Path(__file__).resolve().parent.parent
K=Path.home()/'AppData/Local/Temp/opencode/wii/RHAP01/kaynak/files'
Y=G/'yama/riivolution'
P=Y/'RHAP01/files'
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
def signature(s):return re.findall(r'\[\[\d+\]\]',s),re.findall('[\ue000-\uf8ff㌧]',s),s.count('\n')
def main():
    rows=list(csv.DictReader((G/'ceviri/msbt/RHAP01.csv').open(encoding='utf-8-sig',newline='')))
    by={r['anahtar']:r for r in rows};assert len(by)==len(rows)==714
    a,ma,ha=u8(yaz0((K/'EN/Message/message.carc').read_bytes()))
    assert set(a)=={'/common_message.bmg','/party_message.bmg'}
    filled=changed=controls=count=zeros=explicit_empty=0
    expected={}
    used=set()
    for name,blob in a.items():
        prefix=name.lstrip('/').split('_')[0]
        src,cs,attrs,absent,mid=bmg(blob)
        assert len(src)==(133 if prefix=='common' else 581)
        texts=[]
        for i,t in enumerate(src):
            r=by[f'{prefix}_{i}'];assert r['EN']==t and r['dosya']==prefix
            tr=r['TR'] if r['TR'].strip() else t
            assert signature(t)==signature(tr)
            texts.append(tr);filled+=bool(r['TR'].strip());changed+=t!=tr
            used.update(tr)
        expected[name]=(texts,cs,attrs,absent,mid)
        count+=len(src);controls+=sum(len(x) for x in cs);zeros+=sum(absent)
        explicit_empty+=sum(not x and not off for x,off in zip(src,absent))
    for lang in LANGS:
        rel=f'{lang}/Message/message.carc'
        if (K/rel).is_file():
            local,_,_=u8(yaz0((K/rel).read_bytes()))
            assert local.keys()==a.keys()
            for name,b in local.items():
                tx,esc,attrs,absent,mid=bmg(b)
                assert len(tx)==len(expected[name][0]) and absent==expected[name][3] and mid==expected[name][4]
        patched,mb,hb=u8(yaz0((P/rel).read_bytes()))
        assert patched.keys()==a.keys() and ma==mb and ha==hb
        for name,b in patched.items():
            assert bmg(b)==expected[name]
    assert (count,filled,zeros,explicit_empty)==(714,572,140,2)
    print(f'{count} kaynak, {filled} dolu, {changed} farklı Türkçe; {count*5} fiziksel; {controls} escape, {zeros} sıfır ofset, {explicit_empty} açık boş kayıt; INF1/MID1/PUA/satır sonu birebir')
    used-=set('\r\n\t')
    original=yaz0((K/'EN/Font/font.carc').read_bytes())
    fa,_,_=u8(original);before=None
    for lang in LANGS:
        raw=(P/lang/'Font/font.carc').read_bytes()
        if before is not None:assert raw==before
        before=raw
        data=yaz0(raw);fb,_,_=u8(data);assert fa.keys()==fb.keys()
        compare(original,data,used)
        for path,b in fb.items():
            if b is not None and path.endswith('.brfnt'):
                cmap,_=font(b);assert all(ord(c) in cmap for c in 'çÇğĞıİöÖşŞüÜ')
                if path.endswith('pac_nRodDb_32_I4.brfnt'):
                    assert set(map(ord,used))<=set(cmap)
    entries=ET.parse(Y/'RHAP01.xml').getroot()
    assert entries.find('id').get('game')=='RHAP'
    fs=entries.findall('.//file');paths={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
    assert len(fs)==len(paths)==10
    assert {e.get('external') for e in fs}=={'RHAP01/files/'+p for p in paths}
    for e in fs:
        name=e.get('external').removeprefix('RHAP01/files/')
        assert e.get('disc') in ('/'+name,'/files/'+name)
    print(f'{len(paths)} hedef; {sum((P/p).stat().st_size for p in paths)} B; HATA 0')
if __name__=='__main__':main()
