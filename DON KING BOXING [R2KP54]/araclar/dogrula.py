from pathlib import Path
import csv,sys,re,collections,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as B
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/R2KP54/kaynak/files';DST=ROOT/'yama/riivolution/R2KP54/files'
PAT=re.compile(r'<(contents|TEXT)>(.*?)</\1>',re.S|re.I)
TOK=re.compile(r'\[[A-Z]+\]|\{[^}]*\}|%[sd]|\\[nrt]|\r\n|[\r\n]')
A=dict(zip('ğĞıİşŞ','¦¨¡¢£¥')); REV=str.maketrans({v:k for k,v in A.items()})
def main():
    d=collections.defaultdict(list)
    with (ROOT/'ceviri/boxing.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):d[r['dosya']].append(r)
    used=set(map(chr,range(32,127)));n=0;changed=0
    for name,rs in d.items():
        source=(SRC/name).read_bytes().decode('cp1252');output=(DST/name).read_bytes().decode('cp1252')
        assert PAT.sub('TOKEN',source)==PAT.sub('TOKEN',output)
        a,b=PAT.findall(source),PAT.findall(output);assert len(a)==len(b)==len(rs)
        for i,(x,y,r) in enumerate(zip(a,b,rs)):
            assert x[0]==y[0]==r['tag'] and x[1]==r['EN'] and i==int(r['index'])
            tr=y[1].translate(REV);expected=r['TR'] or r['EN'];assert tr==expected and TOK.findall(x[1])==TOK.findall(tr)
            if name.endswith('English-Ingame.xml') and i in [331, 332, 333, 334, 336, 337, 340, 471, 472, 473, 474, 476, 477, 480]:
                assert '\u00ef\u00bf\u00bd' in x[1] and '\u00ef\u00bf\u00bd' not in tr
            n+=1;changed+=x[1]!=tr;used.update(x[1]);used.update(tr)
    assert n==3214
    a,b=B.Font((SRC/'WiiBitmapFontType1.brfnt').read_bytes()),B.Font((DST/'WiiBitmapFontType1.brfnt').read_bytes())
    from font_varliklari import verify as verify_asset
    assert verify_asset((SRC/"WiiBitmapFontType1.brfnt").read_bytes(),(DST/"WiiBitmapFontType1.brfnt").read_bytes(),"WiiBitmapFontType1.brfnt")==6
    for tr,alias in A.items():
        assert B.glyph_planes(b,b.gid(tr))==B.glyph_planes(b,b.gid(alias)) and b.metrik(b.gid(tr))==b.metrik(b.gid(alias))
        assert B.glyph_planes(b,b.gid(tr))!=B.glyph_planes(a,a.gid(B.KAYNAK[tr]))
    for c in used-set(A.values()):
        if ord(c) in a.cmap:
            i=a.gid(c);assert b.cmap.get(ord(c))==i and a.metrik(i)==b.metrik(i) and B.glyph_planes(a,i)==B.glyph_planes(b,i)
    xml=ROOT/'yama/riivolution/R2KP54.xml';nodes=list(ET.parse(xml).iter('file'))
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import strap_ortak;strap_ortak.dogrula('R2KP54')
    nodes=[x for x in nodes if not strap_ortak.strap_mi(x.get('disc'))]
    assert {x.get('disc') for x in nodes}=={('/'+x) for x in list(d)+['WiiBitmapFontType1.brfnt','_Res/Language/English.txt']}
    from boxmenu import make, REL
    assert (ROOT/'yama/riivolution/R2KP54/files'/REL).read_bytes()==make(ROOT)
    assert all((xml.parent/x.get('external')).is_file() for x in nodes)
    print('HATA 0',n,'XML records',changed,'TR replacements, 6 actual alias glyphs')
if __name__=='__main__':main()
