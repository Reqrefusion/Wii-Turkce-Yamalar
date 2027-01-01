"""Read-only audit of actual FNC atlas geometry including ModelView. Not a font patch."""
import csv, re, struct, collections
from pathlib import Path
from dogrula import SRC,ROOT,FST_SHA,sha,paths,read_str
BASE=SRC/'files/Data/font'
DONORS='\u00d0\u00f0\u00de\u00fe\u00d8\u00f8'

def pages(p):
    b=p.read_bytes();assert b[:4] in (b'FTBX',b'FTBG')
    size,n=struct.unpack_from('<II',b,4);assert size+8==len(b)
    i=12;out={}
    for _ in range(n):
        tag=b[i:i+4];l=struct.unpack_from('<I',b,i+4)[0];wide=tag==b'DXTG';ns=32 if wide else 16
        assert tag in (b'DXTG',b'TXET') and i+l+8<=len(b)
        name=b[i+8:i+8+ns].split(b'\0')[0].decode('ascii').lower()
        assert name.startswith(p.stem.lower())
        suffix=name[len(p.stem):];m=re.fullmatch(r'(\d+)(_alpha)?',suffix);assert m
        key=int(m[1]),bool(m[2]);assert key not in out
        w,h,mips=struct.unpack_from(('>' if wide else '<')+'III',b,i+8+ns);assert 0<w<=256 and 0<h<=256 and mips==1
        # The full format tags appear in source in the native chunk header.
        fmt=b[i+8+ns+(20 if wide else 16):i+8+ns+(24 if wide else 20)]
        out[key]=(w,h,fmt,sha(b[i:i+l+8]));i+=l+8
    assert i==len(b) and len(out)==n
    return out

def metrics(b):
    assert b[:4]==b'fnc0';v,n=struct.unpack_from('<HH',b,4);lo,hi=struct.unpack_from('<II',b,8)
    assert (v,lo,hi)==(1,32,246)
    m=struct.unpack('<256H',b[-512:]);assert all(m[c]==c for c in range(32,127)) and max(m)==hi
    rec={}
    for gid in range(lo,hi+1):
        adv,lay,kern,off=struct.unpack_from('<IBBH',b,16+8*(gid-lo));o=24+8*off
        assert o>=16+8*(hi-lo+1) and o+8*lay+4*kern<=len(b)-512
        rec[gid]=(adv,lay,kern,off,[struct.unpack_from('<H6B',b,o+8*j) for j in range(lay)])
    return n,m,rec

def blocks(r,k):
    p,x,y,bx,by,w,h=r
    return {(p,X,Y) for X in range(x//k,(x+w-1)//k+1) for Y in range(y//k,(y+h-1)//k+1)} if w*h else set()

def main():
    fst=(SRC/'sys/fst.bin').read_bytes();assert sha(fst)==FST_SHA
    fpaths={k:v for k,v in paths(fst).items() if k.startswith('/Data/font/') and k.lower().endswith(('.fnc','.btf'))}
    native={('/Data/font/'+p.relative_to(BASE).as_posix()):p for p in BASE.rglob('*') if p.suffix.lower() in ('.fnc','.btf')}
    assert native.keys()==fpaths.keys() and all(p.stat().st_size==fpaths[k] for k,p in native.items())
    fonts=sorted(BASE.rglob('*.fnc'));atlases=sorted(BASE.rglob('*.btf')); assert len(fonts)==27 and len(atlases)==26
    stats=collections.Counter();common=None
    for p in fonts:
        b=p.read_bytes();assert b[:4]==b'fnc0'
        if struct.unpack_from('<H',b,4)[0]!=1:
            assert p.name=='awhud0.fnc';stats['hud']+=1;continue
        stats['text']+=1;n,m,rec=metrics(b)
        if common is None:common=m
        assert m==common
        donors=[m[ord(x)] for x in DONORS];assert len(set(donors))==6
        assert all(rec[g][1:3]==(1,0) for g in donors)
        # Distinct donor slots do not overlap others at pixel precision.
        protected=[r for g,rr in rec.items() if g not in donors for r in rr[4]]
        pd=set().union(*(blocks(r,1) for r in protected))
        selected=set()
        for g in donors:
            px=blocks(rec[g][4][0],1);assert not px&pd and not px&selected;selected.update(px)
        matches=[a for a in atlases if a.parent==p.parent and a.stem.lower()==p.stem[:-1].lower()]
        if not matches:
            assert p.name=='legal0.fnc';stats['missing_atlas']+=1;continue
        assert len(matches)==1
        atlas=pages(matches[0]);stats['paired']+=1
        main={k[0]:v for k,v in atlas.items() if not k[1]};alpha={k[0]:v for k,v in atlas.items() if k[1]}
        assert not alpha or alpha.keys()==main.keys()
        assert all(alpha[k][:2]==main[k][:2] for k in alpha)
        stats['main_pages']+=len(main);stats['alpha_pages']+=len(alpha)
        assert n==len(main) or (p.name=='Debugging0.fnc' and n==7 and len(main)==6)
        for g,rr in rec.items():
            for r in rr[4]:
                k,x,y,bx,by,w,h=r;assert k in main and x+w<=main[k][0] and y+h<=main[k][1]
                stats['in_bounds']+=1
        # A separate compressed-page alias would have to preserve neighbours
        # even inside the same 4x4 encoded color-endpoint block.
        pblocks=set().union(*(blocks(r,4) for r in protected))
        shared=[g for g in donors if blocks(rec[g][4][0],4)&pblocks]
        compressed=[g for g in donors if main[rec[g][4][0][0]][2] in (b'1TXD',b'DXT1')]
        cshared=set(compressed)&set(shared);stats['compressed_donors']+=len(compressed);stats['compressed_shared']+=len(cshared)
        stats['disjoint_donors']+=6
        print(p.relative_to(BASE),'BTF',len(main),'base',len(alpha),'alpha','mapped layers',sum(len(rr[4]) for rr in rec.values()),'compressed donor conflicts',len(cshared))
    # Prove the two ModelView copies are actual source copies, not new formats.
    for basename in ('fonta.btf','fonta0.fnc','tcktape.btf','tcktape0.fnc'):
        assert (BASE/basename).read_bytes()==(BASE/'ModelView'/basename).read_bytes()
    banks=list((SRC/'files/Data/StringsNTSC').glob('*.str'));assert len(banks)==128
    for bank in banks:
        rec,text,_=read_str(bank.read_bytes());assert all(not set(DONORS)&set(s) for s in text.values())
    with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:
        rr=list(csv.DictReader(f));assert len(rr)==5153 and all(not set(DONORS)&set(r['TR']) for r in rr)
    assert stats['text']==26 and stats['paired']==25 and stats['hud']==1 and stats['missing_atlas']==1
    assert stats['compressed_shared']>0
    print('SOURCE GEOMETRY HATA 0',dict(stats),'native source banks',len(banks),'TR keys',len(rr))
    print('FONT BLOCKER: six Turkish chars absent in proven lookup; legal atlas missing, compressed donor rectangles sharing endpoint blocks, runtime alias unresolved. No font/text/DOL patch applied.')
if __name__=='__main__':main()
