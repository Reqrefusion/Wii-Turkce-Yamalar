"""Wii MotionPlus video player embedded English BMG and standalone BRFNT."""
from pathlib import Path
import struct, re, csv, hashlib
ROOT=Path(__file__).resolve().parents[1]
import json
BASE=json.loads((ROOT/'araclar/motionplus_baseline.json').read_text(encoding='utf-8'))
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SV4E8P/mpls-source/files/sys/mpls_movie'
DOL=TEMP/'player.dol'
FONTS=TEMP/'font'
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
    d=DOL.read_bytes();assert hashlib.sha256(d).hexdigest()==BASE['dol_sha'];pats=[m.start() for m in re.finditer(b'MESGbmg1',d)]
    assert pats==[0x1644c0,0x165d00,0x167460]
    out={}
    for lang,pos in zip(('FR','ES','EN'),pats):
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
def patch_font(lang,name,generated=False):
    import sys
    sys.path.insert(0,str(ROOT.parent/'araclar'))
    from brfnt_tr import font_isle,Font,glyph_planes,write_planes,_extend_cells,cmap_ekle
    from PIL import Image
    old=(FONTS/lang/name).read_bytes();assert hashlib.sha256(old).hexdigest()==BASE['sources'][f'font/{lang}/{name}']
    original=Font(old)
    f=Font(old)
    local=FONTS
    other=next(n for n in FONT_NAMES if n!=name)
    refs=[]
    for n in (name,other):
        for z in sorted(local.glob('*/'+n)):
            raw=z.read_bytes();assert hashlib.sha256(raw).hexdigest()==BASE['sources'][z.relative_to(TEMP).as_posix()]
            refs.append(Font(raw))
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
            donor=next((r for r in refs if ord(source) in r.cmap and (r.cw,r.ch,r.baseline)==(f.cw,f.ch,f.baseline)),None) or next((r for r in refs if ord(source) in r.cmap),None)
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
    if not generated:
        from font_varliklari import rfnt_apply
        return rfnt_apply(old,out,f"{lang}/{name}")
    return out

PATHS=('sys/mpls_movie/player.dol',)+tuple(f'sys/mpls_movie/font/{l}/{n}' for l in ('en','us') for n in FONT_NAMES)
def outputs():
    pos,new=patch_bmg()
    d=DOL.read_bytes()
    assert len(new)==5984
    result={PATHS[0]:d[:pos]+new+d[pos+len(new):]}
    for l in ('en','us'):
        for n in FONT_NAMES:result[f'sys/mpls_movie/font/{l}/{n}']=patch_font(l,n)
    return result
def atomic(path,data):
    import os,tempfile
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists() and path.read_bytes()==data:return
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='mpls-',suffix='.tmp',delete=False) as f:
        f.write(data);tmp=Path(f.name)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
def attach(out,root):
    import xml.etree.ElementTree as ET
    patch=root.find('patch');assert patch is not None
    existing={e.get('disc'):e for e in patch.findall('file')}
    for rel,payload in outputs().items():
        target=out/'riivolution'/'SV4E8P'/'files'/rel
        atomic(target,payload)
        attrib={'disc':'/'+rel,'external':'SV4E8P/files/'+rel}
        if '/'+rel in existing:assert existing['/'+rel].attrib==attrib
        else:ET.SubElement(patch,'file',attrib)
def run(out=ROOT/'yama'):
    import xml.etree.ElementTree as ET
    xml=out/'riivolution'/'SV4E8P.xml';root=ET.parse(xml).getroot()
    tail=out/'riivolution/SV4E8P/files/resource.bin.tail';mf=out/'manifest.json'
    before=(hashlib.sha256(tail.read_bytes()).hexdigest(),hashlib.sha256(mf.read_bytes()).hexdigest())
    current=json.loads(mf.read_text(encoding='utf8'));assert before[0]==current['tail_sha']
    if 'strap_csv_sha' not in current:assert before==(BASE['tail_sha'],BASE['manifest_sha'])
    else:assert current['strap_csv_sha']==hashlib.sha256((ROOT/'ceviri/strap.csv').read_bytes()).hexdigest()
    attach(out,root);ET.indent(root);atomic(xml,ET.tostring(root,encoding='utf-8',xml_declaration=True))
    assert before==(hashlib.sha256(tail.read_bytes()).hexdigest(),hashlib.sha256(mf.read_bytes()).hexdigest())
    from motionplus_dogrula import verify
    verify(out)
if __name__=='__main__':run()
