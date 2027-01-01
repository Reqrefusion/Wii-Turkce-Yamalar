#!/usr/bin/env python3
"""Don King Boxing: user-editable CSV -> deterministic CP1252 alias patch."""
from pathlib import Path
import collections,csv,hashlib,os,re,sys,tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as B,riivolution_xml
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/R2KP54/kaynak/files'
DST=ROOT/'yama/riivolution/R2KP54/files'
FONT='WiiBitmapFontType1.brfnt'
FILES=('GP_Data/sections/fightgame/data/English-Ingame.xml','GP_Data/sections/global/data/MasterCommentary.xml')
PAT=re.compile(r'<(contents|TEXT)>(.*?)</\1>',re.S|re.I)
TOK=re.compile(r'\[[A-Z]+\]|\{[^}]*\}|%[sd]|\\[nrt]|\r\n|[\r\n]')
ALIAS=dict(zip('ğĞıİşŞ','¦¨¡¢£¥'));FOLD=str.maketrans(ALIAS)
def sha(b):return hashlib.sha256(b).digest()
def atomic(p,b):
    if p.exists() and p.read_bytes()==b:return
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(b);t=Path(f.name)
    try:os.replace(t,p)
    finally:
        if t.exists():t.unlink()
def main():
    p=ROOT/'ceviri/boxing.csv';h=sha(p.read_bytes());rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    grouped=collections.defaultdict(list)
    for r in rows:grouped[r['dosya']].append(r)
    assert set(grouped)==set(FILES)
    outputs={};used=set('çÇğĞıİöÖşŞüÜ')|set(ALIAS.values())|set(map(chr,range(32,127)))
    n=0
    for rel in FILES:
        s=(SRC/rel).read_bytes().decode('cp1252');source=list(PAT.finditer(s));rs=grouped[rel];assert len(source)==len(rs)
        for i,(m,r) in enumerate(zip(source,rs)):
            assert int(r['index'])==i and r['tag']==m[1] and r['EN']==m[2]
            tr=r['TR'] if r['TR'] else r['EN'];assert TOK.findall(tr)==TOK.findall(m[2]),(rel,i);assert not any(c in tr for c in ALIAS.values())
            used.update(tr);used.update(m[2]);n+=tr!=m[2]
        iterrows=iter(rs)
        def rep(m):
            r=next(iterrows);tr=(r['TR'] if r['TR'] else r['EN']).translate(FOLD)
            return '<'+m[1]+'>'+tr+'</'+m[1]+'>'
        out=PAT.sub(rep,s);assert PAT.sub('TOKEN',out)==PAT.sub('TOKEN',s)
        outputs[DST/rel]=out.encode('cp1252')
    original=(SRC/FONT).read_bytes();new,_=B.font_isle(original,used); f=B.Font(new);orig=B.Font(original)
    for tr,alias in ALIAS.items():
        B.write_planes(f,f.gid(alias),B.glyph_planes(f,f.gid(tr)))
        f.metrik_yaz(f.gid(alias),f.metrik(f.gid(tr)))
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
    f.arc[f.off:f.off+f.font_boyutu]=f.f;new=bytes(f.arc)
    from font_varliklari import apply
    new=apply(original,new,FONT);g=B.Font(new)
    for tr,alias in ALIAS.items():
        assert B.glyph_planes(g,g.gid(alias))==B.glyph_planes(g,g.gid(tr))
        assert g.metrik(g.gid(alias))==g.metrik(g.gid(tr))
    for c in set(used)-set(ALIAS.values()):
        if ord(c) in orig.cmap:
            gid=orig.gid(c);assert g.cmap.get(ord(c))==gid and orig.metrik(gid)==g.metrik(gid) and B.glyph_planes(orig,gid)==B.glyph_planes(g,gid),c
    from boxmenu import make, REL
    outputs[DST/REL]=make(ROOT)
    outputs[DST/FONT]=new
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    assert not [q for q in DST.rglob('*') if q.is_file() and q not in outputs and not strap_ortak.strap_mi(q) and q.suffix not in ('.srt','.pak') and q.name!='MasterPundit.xml']  # son üçü: araclar/r2kp54_ek.py
    assert h==sha(p.read_bytes()),'CSV changed'
    for dst,b in outputs.items():atomic(dst,b)
    riivolution_xml.uret('R2KP54',ROOT/'yama','Don King Boxing Türkçe Yama','CP1252 eşlemeli Türkçe metin ve font')
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("R2KP54")
    print(len(rows),'rows',n,'changed',len(outputs),'files')
if __name__=='__main__':main()
