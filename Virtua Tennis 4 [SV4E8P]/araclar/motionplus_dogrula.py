"""Independent source and output checks for MotionPlus BMG and font-only expansion."""
import csv,re,hashlib,json,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'araclar/motionplus_baseline.json').read_text(encoding='utf-8'))
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SV4E8P/mpls-source/files/sys/mpls_movie'
NAMES=('wbf1_mp.brfnt','wbf2_mp.brfnt')
PATHS=('sys/mpls_movie/player.dol',)+tuple(f'sys/mpls_movie/font/{l}/{n}' for l in ('en','us') for n in NAMES)
TOK=re.compile(r'\[\[[0-9A-F]+\]\]|[\r\n\ue042]')
ALL_TR='\u00c7\u00e7\u011e\u011f\u0130\u0131\u00d6\u00f6\u015e\u015f\u00dc\u00fc'
def sha(b):return hashlib.sha256(b).hexdigest()
def decode_bmg(data):
    assert data[:8]==b'MESGbmg1' and struct.unpack_from('>I',data,8)[0]==len(data) and data[16]==2
    n=struct.unpack_from('>I',data,12)[0];p=32;sects={}
    for _ in range(n):
        tag,z=struct.unpack_from('>4sI',data,p);assert z>=8 and p+z<=len(data)
        sects[tag]=(p,p+z);p+=z
    assert p==len(data) and set(sects)=={b'INF1',b'DAT1',b'MID1'}
    a,z=sects[b'INF1'];d,e=sects[b'DAT1'];count,stride=struct.unpack_from('>HH',data,a+8)
    assert (count,stride)==(153,12)
    vals=[];infos=[];ranges=[]
    for i in range(count):
        q=a+16+i*stride;o=struct.unpack_from('>I',data,q)[0]
        infos.append(data[q+4:q+stride]);v=[];pos=d+8+o
        assert o%2==0 and pos+2<=e
        start=pos
        while True:
            assert pos+2<=e
            c=struct.unpack_from('>H',data,pos)[0]
            if c==0:pos+=2;break
            if c==0x1a:
                zc=data[pos+2];assert zc>=4 and zc%2==0 and pos+zc<=e
                v.append('[['+data[pos:pos+zc].hex().upper()+']]');pos+=zc
            else:v.append(chr(c));pos+=2
        ranges.append((start,pos));vals.append(''.join(v))
    unique=sorted(set(ranges));assert all(a[1]<=b[0] for a,b in zip(unique,unique[1:]))
    return vals,infos,sects
def verify(out=ROOT/'yama',guard_tail=True):
    out=Path(out);files=out/'riivolution/SV4E8P/files'
    root=ET.parse(out/'riivolution/SV4E8P.xml').getroot()
    mf=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
    if guard_tail:
        if 'strap_csv_sha' not in mf:
            assert sha((files/'resource.bin.tail').read_bytes())==BASE['tail_sha']
            assert sha((out/'manifest.json').read_bytes())==BASE['manifest_sha']
        else:assert mf['strap_csv_sha']==sha((ROOT/'ceviri/strap.csv').read_bytes())
    tail_node=[e.attrib for e in root.findall('./patch/file') if e.get('disc')=='/resource.bin']
    assert tail_node==[{'disc':'/resource.bin','external':'SV4E8P/files/resource.bin.tail','offset':hex(mf['tail_offset']),'length':hex(mf['tail_size']),'resize':'true'}]
    assert sha((files/'resource.bin.tail').read_bytes())==mf['tail_sha']
    assert len(root.findall('./patch/file'))==6
    expected={('/'+x,'SV4E8P/files/'+x) for x in PATHS}
    xmls={(e.get('disc'),e.get('external')) for e in root.findall('./patch/file') if e.get('disc')!='/resource.bin'}
    assert expected==xmls
    assert all(e.attrib=={'disc':e.get('disc'),'external':e.get('external')} for e in root.findall('./patch/file') if e.get('disc')!='/resource.bin')
    old=(TEMP/'player.dol').read_bytes();new=(files/PATHS[0]).read_bytes()
    assert sha(old)==BASE['dol_sha'] and len(new)==len(old)
    pos=0x167460;size=5984
    assert old[:pos]==new[:pos] and old[pos+size:]==new[pos+size:]
    aa=old[pos:pos+size];bb=new[pos:pos+size]
    src,info,secs=decode_bmg(aa);tr,info2,secs2=decode_bmg(bb)
    assert info==info2 and secs==secs2
    for tag,(p,q) in secs.items():
        if tag==b'MID1':assert aa[p:q]==bb[p:q]
        elif tag==b'DAT1':assert aa[p:p+8]==bb[p:p+8]
        else:assert aa[p:p+16]==bb[p:p+16] and aa[p+16+153*12:q]==bb[p+16+153*12:q]
    assert aa[:32]==bb[:32]
    with (ROOT/'ceviri/motionplus.csv').open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
    fr=decode_bmg(old[0x1644c0:0x1644c0+6208])[0];es=decode_bmg(old[0x165d00:0x165d00+5984])[0]
    assert len(rs)==153
    for i,r in enumerate(rs):
        assert r['key']==f'{i:03}' and r['EN']==src[i] and r['FR']==fr[i] and r['ES']==es[i] and r['TR']==tr[i]
        assert bool(src[i])==bool(tr[i]) and TOK.findall(src[i])==TOK.findall(tr[i])
    needed=set(re.sub(r'\[\[[0-9A-F]+\]\]','',''.join(tr)))-{'\n','\r'}
    sys.path.insert(0,str(ROOT.parent/'araclar'));from brfnt_tr import Font,glyph_planes
    num=0;preserved=0
    for rel in PATHS[1:]:
        oldp=TEMP/rel.removeprefix('sys/mpls_movie/');data=oldp.read_bytes()
        assert sha(data)==BASE['sources'][rel.removeprefix('sys/mpls_movie/')]
        a=Font(data);b=Font((files/rel).read_bytes())
        assert a.cw==b.cw and a.ch==b.ch and a.baseline==b.baseline
        assert set(map(ord,needed|set(ALL_TR)))<=set(b.cmap)
        for cp,g in a.cmap.items():
            assert cp in b.cmap and b.cmap[cp]==g
            h=b.cmap[cp]
            assert glyph_planes(a,g)==glyph_planes(b,h) and a.metrik(g)==b.metrik(h)
        extra=set(b.cmap)-set(a.cmap);preserved+=len(a.cmap);num+=len(extra)
        from font_varliklari import rfnt_verify
        assert rfnt_verify(data,(files/rel).read_bytes(),rel.removeprefix("sys/mpls_movie/font/"))==len(extra)
        for cp in extra:
            if cp!=32:assert any(v for plane in glyph_planes(b,b.cmap[cp]) for row in plane for v in row),(rel,cp)
        print('FONT',rel,len(a.cmap),'->',len(b.cmap),'new',len(extra),'HATA 0')
    print('MOTIONPLUS HATA 0:',len(rs),'physical BMG rows',sum(bool(t) for t in src),'nonempty',sum(a!=b for a,b in zip(src,tr)),'translated;',num,'new glyph maps',preserved,'original maps exact; source DOL outside EN BMG byte exact; FR/ES unchanged; previous resource tail unchanged')
    print('5 FST targets',sum((files/x).stat().st_size for x in PATHS),'bytes')
if __name__=='__main__':verify()
