#!/usr/bin/env python3
"""Source-proven Pikmin 1 old J2D BLO text inventory, no patch production."""
import csv,re,struct,hashlib
from pathlib import Path
G=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/R9IP01/kaynak/DATA/files/pikmin1/EU/dataDir'
LANG=('eng','fre','ger','ita','spa')
FONT=re.compile(rb'[A-Za-z0-9_.-]+\.bfn')
# Full ESC command sequences, not just the first two bytes.
ESC=re.compile(r'\x1b(?:[A-Z][A-Z]\[[^\]]+\]|[A-Z][0-9]+|[a-z][0-9]+|[A-Z][A-Z]|[a-z+])')
def archive(lang):
    a=(S/f'archives/blo__{lang}.arc').read_bytes()
    d=(S/f'archives/blo__{lang}.dir').read_bytes()
    size,n=struct.unpack_from('>II',d,0);assert size==len(d)
    p=8;end=0;out={}
    for _ in range(n):
        off,nbytes,nname=struct.unpack_from('>III',d,p)
        raw=d[p+12:p+12+nname];name=raw.rstrip(b'\0').decode('latin1')
        assert off==end and nbytes>0 and off+nbytes<=len(a) and nname%4==0 and name not in out
        out[name]=(off,a[off:off+nbytes]);end=off+nbytes;p+=12+nname
    assert p==len(d) and end==len(a)
    return out
def records(b):
    for m in FONT.finditer(b):
        q=m.start()-18;assert b[q:q+2]==b"\x00\x13" and b[m.start()-2:m.start()]==bytes((2,len(m.group())))
        p=m.end()+18;n=struct.unpack_from('>H',b,p)[0]
        raw=b[p+2:p+2+n]
        assert len(raw)==n and p+2+n<len(b) and b[p+2+n]==0
        yield p,m.group().decode('ascii'),raw
def candidates():
    arc=archive('eng');found={}
    for f in sorted((S/'screen/eng_blo').glob('*.blo')):
        b=f.read_bytes();name='eng_blo/'+f.name
        if name in arc:assert b==arc[name][1]
        for p,font,v in records(b):
            if v.strip() and not any(0x81<=c<=0x9f for c in v) and re.search(rb'[A-Za-z]{2}',v) and not re.fullmatch(rb'[0-9 ,.+\-\nTt]+',v):
                found.setdefault(v,[]).append(f'{name}:{p:x}:{font}'+(f':arc@{arc[name][0]+p:x}' if name in arc else ':loose-only'))
    return found
def metadata(refs):
    values=[]
    for ref in refs:
        path,pos,font,*_=ref.split(':')
        b=(S/'screen'/path).read_bytes();p=int(pos,16)
        name=font.encode('ascii');m=p-18-len(name);q=m-18
        assert b[q:q+2]==b'\x00\x13' and b[m:m+len(name)]==name
        x,y,w,h=struct.unpack_from('>hhHH',b,q+8)
        n=struct.unpack_from('>H',b,p)[0]
        values.append(f'{path}:{q:x}:{b[q+4:q+8].hex()}:{x},{y},{w},{h}:{n}')
    return '|'.join(values)
def main():
    rows=list(csv.DictReader((G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='')))
    found=candidates()
    assert len(rows)==len(found)
    for i,(r,(v,refs)) in enumerate(zip(rows,found.items())):
        assert r['id']==f'{i:04d}' and r['source_hex']==v.hex() and r['EN']==v.decode('latin1')
        assert r['refs']=='|'.join(refs) and r['pane_geometry']==metadata(refs)
        if r['status']=='verified_blo_tr':
            from gameplay_text import validate
            validate(r)
        elif r['TR']:
            assert ESC.findall(r['EN'])==ESC.findall(r['TR'])
            assert r['EN'].count('\n')==r['TR'].count('\n')
    print('Inventory HATA 0 |',len(rows),'source candidates/',sum(len(x) for x in found.values()),'English physical references')
    print('Translated candidate rows:',sum(bool(r['TR']) for r in rows))
    source_text=[]
    for lang in LANG:
        a=archive(lang)
        loose={f'{lang}_blo/{p.name}':p.read_bytes() for p in (S/'screen'/f'{lang}_blo').iterdir() if p.is_file()}
        assert all(loose[name]==b for name,(_,b) in a.items())
        ar=[v for _,b in a.values() for _,_,v in records(b)]
        lr=[v for b in loose.values() for _,_,v in records(b)]
        source_text+=ar+lr
        print(lang,len(a),'archive members;',len(loose),'loose (including legacy file suffixes);',len(ar),'archived and',len(lr),'loose records')
    dol=(S.parents[3]/'sys/main.dol').read_bytes()
    table=struct.unpack_from('>599H',dol,0x3306e0)
    reserved=tuple(range(0x81ad,0x81b3))
    assert all(table[c-0x8140]==0 and all(c.to_bytes(2,'big') not in v for v in source_text) for c in reserved)
    print('Reserved candidate codes unused in',len(source_text),'physical source texts; no font or DOL patch emitted')
if __name__=='__main__':main()
