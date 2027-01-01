"""Wii MotionPlus video player embedded English BMG and standalone BRFNT."""
from pathlib import Path
import struct, re, csv, hashlib
ROOT=Path(__file__).resolve().parents[1]
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/RD2X41'
DOL=TEMP/'motionplus_ui/DATA/files/sys/mpls_movie/player.dol'
FONTS=TEMP/'motionplus/DATA/files/sys/mpls_movie/font/en'
DISC_DOL='/sys/mpls_movie/player.dol'
DISC_FONT='/sys/mpls_movie/font/en/'
FONT_NAMES=('wbf1_mp.brfnt','wbf2_mp.brfnt')
TARGETS='çÇğĞıİöÖşŞüÜ'
TOK=re.compile(r'\[\[[0-9A-F]+\]\]|[\r\n\ue042]')
def sections(b):
    assert b[:8]==b'MESGbmg1'
    size,n=struct.unpack_from('>II',b,8);assert size==len(b) and b[16]==2
    q=32;out={}
    for _ in range(n):
        tag,sz=struct.unpack_from('>4sI',b,q);assert sz>=8 and q+sz<=len(b)
        out[tag]=(q+8,q+sz);q+=sz
    assert q==len(b) and set(out)=={b'INF1',b'DAT1',b'MID1'}
    return out
def messages(b):
    s=sections(b);inf=b[s[b'INF1'][0]:s[b'INF1'][1]];dat=b[s[b'DAT1'][0]:s[b'DAT1'][1]]
    count,step=struct.unpack_from('>HH',inf);assert count==153 and step==12
    out=[]
    for i in range(count):
        off=struct.unpack_from('>I',inf,8+i*step)[0];assert off<len(dat) and not off%2
        if off==0:out.append(None);continue
        v=[];p=off
        while p+2<=len(dat):
            code=struct.unpack_from('>H',dat,p)[0]
            if code==0:break
            if code==0x1a:
                n=dat[p+2];assert n>=4 and not n%2 and p+n<=len(dat)
                v.append('[['+dat[p:p+n].hex().upper()+']]');p+=n
            else:v.append(chr(code));p+=2
        else:raise ValueError('unterminated BMG')
        out.append(''.join(v))
    return out
def bmg_sources():
    d=DOL.read_bytes();pats=[m.start() for m in re.finditer(b'MESGbmg1',d)]
    assert len(pats)==6
    out={}
    for lang,pos in zip(('EN','FR','DE','IT','NL','ES'),pats):
        size=struct.unpack_from('>I',d,pos+8)[0]
        out[lang]=(pos,d[pos:pos+size])
    return out
def csv_source():
    src=bmg_sources();m={k:messages(v[1]) for k,v in src.items()}
    return [dict(key=f'{i:03d}',**{k:(v[i] or '') for k,v in m.items()}) for i in range(153)]
def encode_text(t):
    a=bytearray()
    for v in re.split(r'(\[\[[0-9A-F]+\]\])',t):
        if v.startswith('[[') and v.endswith(']]'):
            x=bytes.fromhex(v[2:-2]);assert x[:2]==b'\0\x1a' and x[2]==len(x)
            a+=x
        else:a+=v.encode('utf-16be')
    return bytes(a)+b'\0\0'
def patch_bmg():
    src=bmg_sources();offset,old=src['EN'];s=sections(old)
    rs=list(csv.DictReader((ROOT/'ceviri/motionplus.csv').open(encoding='utf-8-sig',newline='')))
    orig=csv_source();assert len(rs)==len(orig)==153
    out=bytearray(old);p_inf=s[b'INF1'][0];p_dat,end=s[b'DAT1']
    pool=bytearray(b'\0\0')
    for i,(row,o) in enumerate(zip(rs,orig)):
        assert all(row[k]==v for k,v in o.items())
        assert bool(row['TR'])==bool(row['EN']) and TOK.findall(row['EN'])==TOK.findall(row['TR'])
        po=struct.unpack_from('>I',old,p_inf+8+i*12)[0]
        if po:
            struct.pack_into('>I',out,p_inf+8+i*12,len(pool))
            pool+=encode_text(row['TR'])
    assert len(pool)<=end-p_dat,(len(pool),end-p_dat)
    out[p_dat:end]=pool+b'\0'*(end-p_dat-len(pool))
    assert len(out)==len(old) and messages(out)==[r['TR'] if v is not None else None for r,v in zip(rs,messages(old))]
    return offset,bytes(out)
def patch_font(name):
    from sdk_assets import motionplus
    return motionplus(name)

def patch_font_procedural(name):
    import sys
    sys.path.insert(0,str(ROOT.parent/'araclar'))
    from brfnt_tr import font_isle,Font,glyph_planes,write_planes,_extend_cells,cmap_ekle
    from PIL import Image
    old=(FONTS/name).read_bytes()
    original=Font(old)
    f=Font(old)
    local=TEMP/'kaynak/DATA/files/sys/mpls_movie/font'
    other=next(n for n in FONT_NAMES if n!=name)
    refs=[Font(z.read_bytes()) for n in (name,other) for z in sorted(local.glob('*/'+n))]
    rs=list(csv.DictReader((ROOT/'ceviri/motionplus.csv').open(encoding='utf-8-sig',newline='')))
    needed=set(re.sub(r'\[\[[0-9A-F]+\]\]','',''.join(r['TR'] for r in rs)))-{'\n','\r'}
    base=set('CcGgIiOoSsUu') | (needed-set(TARGETS))
    missing=sorted(ch for ch in base if ord(ch) not in f.cmap)
    if missing:
        f,start=_extend_cells(f,len(missing));pairs={}
        for j,ch in enumerate(missing):
            # UI fonts are per-language glyph subsets; source matching glyphs from other
            # native language editions or adjacent native UI font, not external fonts.
            source=chr(39) if ch=='’' else ch
            donor=next((r for r in refs if ord(source) in r.cmap),None)
            assert donor is not None,(name,ch)
            dg=donor.cmap[ord(source)];gid=start+j
            if (donor.cw,donor.ch,donor.baseline)==(f.cw,f.ch,f.baseline):
                planes=glyph_planes(donor,dg);metric=donor.metrik(dg)
            else:
                mat=glyph_planes(donor,dg)[0]
                img=Image.new('L',(donor.cw,donor.ch));img.putdata([p*17 for row in mat for p in row])
                img=img.resize((f.cw,f.ch),Image.Resampling.LANCZOS)
                pix=list(img.getdata());planes=[[[round(pix[y*f.cw+x]/17) for x in range(f.cw)] for y in range(f.ch)]]
                metric=tuple(round(x*f.cw/donor.cw) for x in donor.metrik(dg))
            write_planes(f,gid,planes);f.metrik_yaz(gid,metric);pairs[ord(ch)]=gid
        cmap_ekle(f,pairs,{chr(cp) for cp in original.cmap})
        f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
        f=Font(bytes(f.f))
    out,report=font_isle(bytes(f.f),{chr(cp) for cp in f.cmap})
    g=Font(out)
    assert all(ord(x) in g.cmap for x in TARGETS) and all(ord(ch) in g.cmap for ch in needed)
    for cp,gid in original.cmap.items():
        new=g.cmap[cp]
        assert original.metrik(gid)==g.metrik(new) and glyph_planes(original,gid)==glyph_planes(g,new)
    return out
