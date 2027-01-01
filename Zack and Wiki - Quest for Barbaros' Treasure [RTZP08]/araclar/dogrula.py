from pathlib import Path
import csv,re,collections,xml.etree.ElementTree as ET
from font_dogrula import check_fonts,SRC,DST,ROOT

def parse(b):
    assert b[:4]==b'TRES'; base=int.from_bytes(b[8:12],'big')+16
    assert 32<=base<=len(b)-16 and (base-32)%16==0
    assert len(b)%16==0
    count=(base-32)//16
    assert int.from_bytes(b[4:8],'big')==count+1 and int.from_bytes(b[12:16],'big')==base-16
    rows=[]; offsets=[]
    for o in range(32,base,16):
        off=int.from_bytes(b[o:o+4],'big'); pos=base+off
        assert base+16<=pos<len(b) and off%16==0
        end=b.index(0,pos); rows.append((b[o+4:o+16],b[pos:end].decode('utf-8'))); offsets.append(off)
    assert offsets==sorted(set(offsets)) and offsets[0]>=16
    for i,off in enumerate(offsets):
        end=b.index(0,base+off)+1
        stop=base+offsets[i+1] if i+1<len(offsets) else len(b)
        assert stop==(end+15)&~15 and not any(b[end:stop])
    return (b[:32],b[base:base+offsets[0]],rows)

def main():
    orig=parse((SRC/'Message/msgENG.dat').read_bytes()); new=parse((DST/'Message/msgENG.dat').read_bytes()); assert orig[:2]==new[:2]
    with (ROOT/'ceviri/msbt/RTZP08.csv').open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
    assert len(r)==len(orig[2])==len(new[2]);n=0
    for i,(a,b,row) in enumerate(zip(orig[2],new[2],r)):
        assert a[0]==b[0] and row['anahtar']==f'msg_{i}' and row['EN']==a[1]
        expected=row['TR'] if row['TR'].strip() else row['EN'];assert expected==b[1].translate(str.maketrans('åÅìÌñÑ','ğĞıİşŞ'))
        def tok(t):
            tokens=re.findall(r'<[^<>]+>|\\n|\n|\r',t)
            return collections.Counter(tokens),[x for x in tokens if x not in ('<L>','<R>')]
        assert tok(a[1])==tok(b[1]);n+=a[1]!=b[1]
    # Other PAL editions retain the same table metadata and are not replaced.
    for lang in ('BRI','FRN','GER','ITA','SPA'):
        path=SRC/f'Message/msg{lang}.dat'
        if path.is_file():
            l=parse(path.read_bytes())
            assert l[0]==orig[0] and [x[0] for x in l[2]]==[x[0] for x in orig[2]]
    check_fonts(); x=ROOT/'yama/riivolution/RTZP08.xml';p=ET.parse(x)
    paths={e.get('disc') for e in p.iter('file')};assert paths=={'/Message/msgBRI.dat','/Message/msgENG.dat','/Message/Font/UNBlew.brfnt'},paths
    assert p.find('id').get('game')=='RTZP'
    for e in p.iter('file'): assert (x.parent/e.get('external')).is_file()
    assert {q.relative_to(DST).as_posix() for q in DST.rglob('*') if q.is_file()}=={'Message/msgBRI.dat','Message/msgENG.dat','Message/Font/UNBlew.brfnt'}
    assert (DST/'Message/msgBRI.dat').read_bytes()==(DST/'Message/msgENG.dat').read_bytes()
    print('HATA 0',len(r),'TRES kayıt,',n,'değişen')
if __name__=='__main__':main()
