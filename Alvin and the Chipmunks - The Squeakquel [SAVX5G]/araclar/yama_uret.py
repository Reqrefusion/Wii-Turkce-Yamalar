"""SAVX5G: replace only English and English_UK Lua string literals from CSV."""
import argparse, csv, hashlib, pathlib, re, subprocess, sys, xml.etree.ElementTree as ET
BASE=pathlib.Path(__file__).resolve().parents[1]
SOURCE=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAVX5G\kaynak\DATA\files\language.lua')
SHA='6e5e79353e54ee1166e1cc69bfa49764c2517840f7b3447f9c04ddacd6ec3978'
LINE=re.compile(r'^[ \t]*(\w+)[ \t]*=[ \t]*"((?:[^"\\\r\n]|\\.)*)",?',re.M)
TOK=re.compile(r'\\[nrt"\\]|\{\d+\}|%[sdif]|¶')
XML='''<?xml version="1.0" encoding="UTF-8"?>
<wiidisc version="1" root="/riivolution">
  <id game="SAVX" developer="5G"/>
  <options>
    <section name="Alvin ve Sincaplar 2 Türkçe Yama">
      <option name="Türkçe metin (İngilizce)" id="tr_yama" default="1">
        <choice name="Açık"><patch id="tr_patch"/></choice>
      </option>
    </section>
  </options>
  <patch id="tr_patch">
    <file disc="/language.lua" external="SAVX5G/files/language.lua"/>
  </patch>
</wiidisc>
'''
def checked_write(p, data, force):
    assert p.resolve().is_relative_to(BASE)
    if p.exists():
        if p.read_bytes()==data: return
        if not force: raise SystemExit(f'Existing output differs, use --overwrite explicitly: {p}')
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=pathlib.Path,default=SOURCE)
    ap.add_argument('--ui-source',type=pathlib.Path,default=SOURCE.parents[3]/'ui-kaynak/DATA/files/Platform/Wii/SumoTool')
    ap.add_argument('--overwrite',action='store_true',help='replace game-specific generated outputs only')
    args=ap.parse_args()
    raw=args.source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SHA, 'Source hash mismatch'
    s=raw.decode('utf-8')
    rows=list(csv.DictReader((BASE/'ceviri/language.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==852 and len({(r['language'],r['key']) for r in rows})==852
    by={(r['language'],r['key']):r for r in rows}; edits=[]; used=set()
    for lang in ['English_UK','English']:
        m=re.search(r'language\.'+lang+r'\s*=\s*\{(.*?)\r?\n\}',s,re.S)
        assert m
        for match in LINE.finditer(m[1]):
            k,v=match.groups()
            row=by[(lang,k)]
            assert row['EN']==v,(lang,k,'source changed')
            t=row['TR']
            assert row['scope'] in ('TR','original')
            assert row['scope']!='original' or v==t
            assert '\n' not in t and '\r' not in t
            assert TOK.findall(v)==TOK.findall(t),(lang,k,'tokens')
            assert re.fullmatch(r'(?:[^"\\\r\n]|\\.)*',t),(lang,k,'invalid Lua literal')
            used.add((lang,k))
            if t!=v: edits.append((m.start(1)+match.start(2),m.start(1)+match.end(2),t))
    assert used==set(by)
    for a,b,t in sorted(edits,reverse=True): s=s[:a]+t+s[b:]
    out=s.encode('utf-8')
    assert out.count(b'\r\n')==raw.count(b'\r\n') and out.count(b'\n')==raw.count(b'\n')
    p=BASE/'yama/riivolution/SAVX5G/files/language.lua'
    xp=BASE/'yama/riivolution/SAVX5G.xml'
    checked_write(p,out,args.overwrite)
    if not xp.exists(): checked_write(xp,XML.encode('utf-8'),args.overwrite)
    else:
        root=ET.parse(xp).getroot()
        assert root.find('id').attrib=={'game':'SAVX','developer':'5G'}
        assert root.find('patch/file').attrib=={'disc':'/language.lua','external':'SAVX5G/files/language.lua'}
    subprocess.run([sys.executable,'-B',str(BASE/'araclar/ui_uret.py'),'--source',str(args.ui_source)]+(['--overwrite'] if args.overwrite else []),check=True)
    print(f'{len(rows)} rows, {len(edits)} changed; SHA256 {hashlib.sha256(out).hexdigest()}')
if __name__=='__main__': main()
