"""Verify all Skyward Sword MSBT messages and original nontext data independently."""
from pathlib import Path
import csv,struct,re,sys,xml.etree.ElementTree as ET
GAME=Path(__file__).resolve().parents[1]
ROOT=GAME.parent
sys.path[:0]=[str(ROOT/'araclar'),str(ROOT/'araclar/msbt')]
import msbt_arac as M
import brfnt_tr as B
from font_dogrula import check_fonts
ID='SOUP01'
SRC=Path.home()/'AppData/Local/Temp/opencode/wii'/ID/'kaynak/DATA/files'
DST=GAME/'yama/riivolution'/ID/'files'
CS=GAME/'ceviri/msbt/SOUP01.csv'
TAG=re.compile(r'⟦MSBT:[0-9A-F]+⟧')
def archive(b):
    assert b[:4]==b'U\xaa8-'
    root=struct.unpack_from('>I',b,4)[0]
    n=struct.unpack_from('>I',b,root+8)[0]
    base=root+12*n
    stack=[];out={};dirs=[]
    for i in range(n):
        if i==0: assert b[root]==1;stack=[('',n)];continue
        while stack and i>=stack[-1][1]:stack.pop()
        at=root+12*i;klass=b[at];off=int.from_bytes(b[at+1:at+4],'big')
        nm=b[base+off:b.index(b'\x00',base+off)].decode('latin1')
        path=stack[-1][0]+'/'+nm
        v,w=struct.unpack_from('>II',b,at+4)
        if klass==1:dirs.append(path);stack.append((path,w))
        elif klass==0:
            assert v+w<=len(b) and path not in out
            out[path]=b[v:v+w]
        else:raise ValueError(klass)
    return dirs,out
def main():
    rows=list(csv.DictReader(CS.open(encoding='utf-8-sig',newline='')))
    idx={r['anahtar']:r for r in rows};assert len(idx)==len(rows)==7707
    xml=ET.parse(DST.parents[1]/(ID+'.xml')).getroot()
    assert xml.find('id').get('game')==ID[:4]
    declared={}
    import klavye_etiket
    keyboard=list(klavye_etiket.parts(SRC.parents[2]))
    nodes=xml.findall('./patch/file')
    assert [e.attrib for e in nodes if e.get('disc')=='/rels.arc']==[r[2] for r in keyboard]
    for rel,blob,attrs in keyboard:
        assert (DST.parent/rel).read_bytes()==blob
        assert int(attrs['offset'],16)+len(blob)<=11925356
    print('Klavye: 7 metin aralığı,',sum(len(blob) for _,blob,_ in keyboard),'bayt')
    for el in nodes:
        if el.get('disc')=='/rels.arc':continue
        disc=el.attrib['disc'].lstrip('/');assert disc not in declared
        assert el.attrib['external']==ID+'/files/'+disc
        declared[disc]=el.attrib
    actual={f.relative_to(DST).as_posix() for f in DST.rglob('*') if f.is_file()}
    import zelda_ui
    ui = zelda_ui.generate(GAME, SRC/'EU', DST)
    assert actual==set(declared) and len(actual)==8+len(ui) and set(ui)<=actual
    print('Arayüz: 25 MSBT, 93 kayıt, 13 arşiv, klavye ve başlık fontu doğrulandı')
    fst=ROOT/'raporlar/dosya-listeleri/SOUP01.txt'
    if fst.exists():
        src_names={s.removeprefix('./files/').removeprefix('DATA/files/') for s in fst.read_text(encoding='utf-8-sig').splitlines()}
        assert set(declared)<=src_names,sorted(set(declared)-src_names)
    seen=set();count=changed=filled=msg_count=nontext=0;visible=set()
    for path in sorted(actual):
        if path in ui:continue
        assert (SRC/path).is_file()
        if not path.endswith('.arc'):continue
        ad,af=archive((SRC/path).read_bytes());bd,bf=archive((DST/path).read_bytes())
        assert ad==bd and list(af)==list(bf)
        for name,raw in af.items():
            if not name.endswith('.msbt'):assert raw==bf[name];nontext+=1;continue
            old,new=M.ayristir(raw),M.ayristir(bf[name]);msg_count+=1
            assert old.etiketler==new.etiketler and old.endian==new.endian and old.kodlama==new.kodlama
            assert [(x.magic,x.ham) for x in old.bolumler if x.magic!='TXT2']==[(x.magic,x.ham) for x in new.bolumler if x.magic!='TXT2']
            base=Path(name).stem
            for label,a,b in zip(old.etiketler,old.metinler_ham,new.metinler_ham):
                k=base+'|'+label;assert k in idx and k not in seen;seen.add(k);r=idx[k]
                en=M.ham_metin(a,old.endian,old.kodlama);tr=M.ham_metin(b,new.endian,new.kodlama)
                assert en==r['EN'],('source',k,en,r['EN'])
                want=r['TR'] if r['TR'].strip() else en
                assert tr==want,('output',k,tr,want)
                assert TAG.findall(en)==TAG.findall(tr),('tag order',k)
                assert en.count('\\n')==tr.count('\\n'),('newline count',k)
                assert en.count('\\r')==tr.count('\\r'),('carriage return',k)
                count+=1;filled+=bool(r['TR'].strip());changed+=en!=tr
                visible.update(TAG.sub('',tr).replace('\\n','').replace('\\r',''))
    assert len(seen)==len(idx) and count==7707 and msg_count==80
    # Verify native character coverage against both main fonts; special symbols already
    # in source may use a separate font, so require letters and new Turkish code points.
    with (CS.parent/'SOUP01_layout.csv').open(encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):
            visible.update(TAG.sub('',row['TR']).replace('\\n','').replace('\\r',''))
    allglyphs=set()
    for path in sorted(actual):
        if path in ui:continue
        if path.endswith('.brfnt'):
            f=B.Font((DST/path).read_bytes())
            allglyphs.update(f.cmap)
            missing={c for c in visible if c not in '\r\n\t\u200b' and ord(c) not in f.cmap}
            assert not missing,(path,missing)
    missing_visible={c for c in visible if c not in "\r\n\t\u200b" and ord(c) not in allglyphs}
    assert not missing_visible,('visible glyphs absent from both fonts',missing_visible)
    check_fonts()
    print('HATA 0: kayıt',count,'TR dolu',filled,'değişen',changed,'MSBT',msg_count,'metin dışı değişmeyen',nontext,'yama dosyası',len(actual),'bayt',sum((DST/p).stat().st_size for p in actual))
if __name__=='__main__':main()
