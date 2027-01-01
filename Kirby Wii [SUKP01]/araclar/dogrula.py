"""Independent source/translation/control and native MSBT metadata verifier."""
import csv,re,struct,xml.etree.ElementTree as ET
import yama_uret as y
from font_dogrula import verify as verify_font
SIG=re.compile(r'⟦MSBT:[0-9A-F]+⟧')
def native(path):
    data=path.read_bytes();assert data[:10]==b'MsgStdBn\xfe\xff' and data[12]==1
    assert struct.unpack_from('>I',data,18)[0]==len(data) and struct.unpack_from('>H',data,14)[0]==3
    pos=32;blocks={}
    for _ in range(3):
        tag=data[pos:pos+4];size=struct.unpack_from('>I',data,pos+4)[0];end=pos+16+size;aligned=(end+15)//16*16
        assert tag not in blocks and end<=len(data) and aligned<=len(data)
        blocks[tag]=(data[pos:pos+16],data[pos+16:end],data[end:aligned]);pos=aligned
    assert pos==len(data) and set(blocks)=={b'LBL1',b'ATR1',b'TXT2'}
    txt=blocks[b'TXT2'][1];n=struct.unpack_from('>I',txt)[0];offsets=list(struct.unpack_from('>'+str(n)+'I',txt,4));assert offsets==sorted(offsets) and all(4+4*n<=o<len(txt) and o%2==0 for o in offsets)
    assert all(txt[o-2:o]==b'\x00\x00' for o in offsets[1:]) and txt[-2:]==b'\x00\x00'
    # Independently parse TXT2 raw control fields via the MSBT codec, without invoking the producer.
    m,sik=y.msbt_arac.dosya_oku(path);assert not sik and m.endian=='>' and m.kodlama==1 and len(m.etiketler)==len(m.metinler_ham)==n
    rows={k:y.msbt_arac.ham_metin(h,m.endian,m.kodlama) for k,h in zip(m.etiketler,m.metinler_ham)};assert len(rows)==n
    return data,blocks,rows

def main():
    base=y.YAMA/'riivolution'/y.ID6;src=y.KAYNAK/'DATA';tags=controls=changed=translated=0;expected=set()
    for f in sorted(y.CEVIRI.glob('*.csv')):
        with f.open(encoding='utf-8-sig',newline='') as h:spec=list(csv.DictReader(h))
        ids=[r['anahtar'] for r in spec];assert len(set(ids))==len(ids);english=None
        for col,lang in zip(('EN','FR','DE','IT','ES'),y.DILLER):
            data,blocks,rows=native(src/y.DISC_MSG/lang/(f.stem+'.msbt'))
            assert set(rows)==set(ids) and all(rows[r['anahtar']]==r[col] for r in spec),(f,col)
            if col=='EN':assert list(rows)==ids;english=(data,blocks,rows)
        old,ob,orows=english;new={r['anahtar']:r['TR'] if r['TR'].strip() else r['EN'] for r in spec}
        for r in spec:
            t=new[r['anahtar']];assert SIG.findall(t)==SIG.findall(r['EN']),(f,r['anahtar']);controls+=len(SIG.findall(t));changed+=t!=r['EN'];translated+=bool(r['TR'].strip());tags+=1
        for lang in y.DILLER:
            rel=f'{y.DISC_MSG}/{lang}/{f.stem}.msbt';data,b,rows=native(base/rel);expected.add(rel)
            assert rows==new and list(rows)==ids,(f,lang)
            assert data[:18]==old[:18] and data[22:32]==old[22:32]
            assert b[b'LBL1']==ob[b'LBL1'] and b[b'ATR1']==ob[b'ATR1'],(f,lang)
    used=y.kullanilan_karakterler();glyphs=0
    for name in y.FONTLAR:
        rel=f'{y.DISC_FONT}/{name}';expected.add(rel);glyphs+=verify_font(name,(src/rel).read_bytes(),(base/rel).read_bytes(),used)
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='SUKP';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"));import strap_ortak
    strap_ortak.dogrula('SUKP01');nodes=[n for n in nodes if not strap_ortak.strap_mi(n.get('disc'))]
    assert len(nodes)==len(expected)==109 and {n.get('external') for n in nodes}=={y.ID6+'/'+p for p in expected} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() and not strap_ortak.strap_mi(p)}==expected
    print(f'HATA 0: 100 source MSBT, {tags} EN records, {translated} nonblank TR, {changed} source-different; {controls} exact control tokens x5, 100 output MSBT + 9 fonts ({glyphs} glyphs), 109 FST targets')
if __name__=='__main__':main()
