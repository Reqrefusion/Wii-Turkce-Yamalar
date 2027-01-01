"""Independent read-only verification of actual native MSBT and ALFT/ALIG patch."""
import csv, collections, hashlib, re, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import yama_uret as y

def main():
    source=y.KAYNAK/'DATA/files'; root=y.YAMA/'riivolution'; payload=root/y.ID6
    groups=collections.defaultdict(list)
    with (y.CEVIRI/'SX3P01.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f): groups[r['dosya']].append(r)
    sig=lambda s:re.findall(r'%l\[[0-9]+\]|%ls|\[[0-9]+\]',s)
    expected=set(); messages=0; sources=0; changed=0
    for rel,rows in groups.items():
        original,_=y.msbt_arac.dosya_oku(source/rel)
        raw=[y.msbt_arac.ham_metin(h,original.endian,original.kodlama) for h in original.metinler_ham]
        assert list(zip(original.etiketler,raw))==[(r['anahtar'],r['EN']) for r in rows],rel
        if not any(r['TR'].strip() for r in rows):continue
        new=[]
        for en,r in zip(raw,rows):
            tr=r['TR']; assert not tr.strip() or (sig(tr)==sig(en) and tr.count('\\n')==en.count('\\n')),(rel,r['anahtar'])
            new.append(''.join(y.ALIAS.get(c,c) for c in tr) if tr.strip() else en)
        for lang in y.DILLER:
            path='files/'+rel.replace('/ENG/',f'/{lang}/');expected.add(path)
            patch,_=y.msbt_arac.dosya_oku(payload/path)
            actual=[y.msbt_arac.ham_metin(h,patch.endian,patch.kodlama) for h in patch.metinler_ham]
            assert patch.etiketler==original.etiketler and actual==new,path
        sources+=1;messages+=len(new);changed+=sum(a!=b for a,b in zip(raw,new))
    # Independent FST source completeness: omitted native English files must
    # contain no actual visible source message; avoid silently skipping unseen files.
    empty_source_files=0
    for f in source.rglob('*.msbt'):
        rel=f.relative_to(source).as_posix()
        if '/ENG/' not in rel or 'files/'+rel in expected:continue
        original,_=y.msbt_arac.dosya_oku(f)
        raw=[y.msbt_arac.ham_metin(h,original.endian,original.kodlama) for h in original.metinler_ham]
        assert not any(s.strip() for s in raw),('unpatched source message',rel)
        empty_source_files+=1
    print('Source coverage:',empty_source_files,'empty English MSBT intentionally unpatched')
    font='files/main/font.aft';expected.add(font)
    old=(source/'main/font.aft').read_bytes();new=(payload/font).read_bytes();assert len(old)==len(new)
    orig=y.alig_coz(old);rendered=y.alig_coz(new);mask=np.zeros(orig.shape,dtype=bool)
    for ch,gid in y.GID.items():
        r,c=divmod(gid,8);x=1+c*y.HUCRESI_X;z=r*y.HUCRESI_Y
        mask[z:z+y.HUCRE_H,x:x+y.HUCRE_W]=True
        cell=rendered[z:z+y.HUCRE_H,x:x+y.HUCRE_W]
        assert cell.any() and not np.array_equal(cell,orig[z:z+y.HUCRE_H,x:x+y.HUCRE_W]) and new[0x160+gid]==y.GENISLIK[ch],ch
    assert np.array_equal(orig[~mask],rendered[~mask]);
    allowed=set(0x160+gid for gid in y.GID.values());start=y.ALIG_OFF+0x60;end=start+orig.size//2
    assert all(i in allowed or start<=i<end or a==b for i,(a,b) in enumerate(zip(old,new)))
    xml=ET.parse(root/(y.ID6+'.xml'));paths=xml.findall('.//patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    import sxbuild
    sxbuild.build(y,source/'pac',payload/'files/pac',y.CEVIRI/'PAC.csv',check=True)
    expected.update({'files/pac/pac_base.aar','files/pac/pac_base_lang.aar'})
    assert len(paths)==len(expected)
    observed=set()
    for e in paths:
        external=e.attrib['external'].lstrip('/');prefix=y.ID6+'/'
        assert external.startswith(prefix),external
        rel=external[len(prefix):];assert rel in expected and rel not in observed;observed.add(rel)
        assert e.attrib['disc']==y.riivolution_xml.disc_yolu(rel,env),(rel,e.attrib['disc'])
    actual={x.relative_to(payload).as_posix() for x in payload.rglob('*') if x.is_file()}
    assert observed==expected==actual,(len(observed),len(expected),len(actual))
    print(f'HATA 0: {sources} source MSBT, {messages} messages, {changed} changed; {len(paths)} FST targets, {len(y.GID)} native font glyphs')
if __name__=='__main__': main()
