#!/usr/bin/env python3
'''RARC/Yaz0/BMG bağımsız doğrulama; üretici kodu kullanılmaz.'''
import csv,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
from font_dogrula import RawFont
G=Path(__file__).resolve().parent.parent
K=Path.home()/'AppData/Local/Temp/opencode/wii/R92P01/kaynak/DATA/files'
Y=G/'yama/riivolution'
P=Y/'R92P01/files'
LANGS=('engEU','fraEU','gerEU','itaEU','spaEU')
LANGDIRS=('EngEU','FreEU','GerEU','ItaEU','SpaEU')
ALIAS=dict(zip('ğĞıİşŞ','¦¨¡¢£¥'))
FOLD=str.maketrans(ALIAS)
def u32(b,i):return struct.unpack_from('>I',b,i)[0]
def yaz0(raw):
    assert raw[:4]==b'Yaz0'
    n=u32(raw,4); i=16;out=bytearray()
    while len(out)<n:
        flag=raw[i];i+=1
        for mask in (128,64,32,16,8,4,2,1):
            if len(out)==n:break
            if flag&mask:out.append(raw[i]);i+=1
            else:
                token=struct.unpack_from('>H',raw,i)[0];i+=2
                dist=(token&4095)+1;count=token>>12
                if count:count+=2
                else:count=raw[i]+18;i+=1
                assert dist<=len(out) and len(out)+count<=n
                for _ in range(count):out.append(out[-dist])
    assert not any(raw[i:])
    return bytes(out)
def rarc(raw):
    b=yaz0(raw);assert b[:4]==b'RARC' and u32(b,4)==len(b)
    head=u32(b,8);base=head+u32(b,12)
    ds,ms,ars,vs=struct.unpack_from('>4I',b,16)
    assert ds==ms+ars+vs==len(b)-base and ds%32==0
    count=u32(b,head+8);entries=head+u32(b,head+12);strings=head+u32(b,head+20)
    assert entries+count*20<=strings<base
    items={};metadata={}
    for i in range(count):
        j=entries+i*20;ident,h,flags,nameoff,off,size,zero=struct.unpack_from('>4H3I',b,j)
        name=b[strings+nameoff:b.index(0,strings+nameoff)].decode('ascii')
        if flags&0x0200:continue
        assert name not in items and flags==0x1100 and off%32==0 and off+size<=ms
        items[name]=b[base+off:base+off+size]
        metadata[name]=(ident,h,flags,nameoff,off,zero)
    return items,metadata
def sections(b):
    assert b[:8]==b'MESGbmg1' and u32(b,8)==len(b)
    count=u32(b,12);p=32;sec={}
    for _ in range(count):
        name=b[p:p+4];size=u32(b,p+4)
        assert name not in sec and size>=8 and p+size<=len(b)
        sec[name]=b[p:p+size];p+=size
    assert p==len(b)
    return sec
def story(b):
    sec=sections(b); assert b[16]==3 and list(sec)==[b'INF1',b'DAT1',b'MID1']
    inf,dat,mid=[sec[x] for x in sec]
    assert len(inf)%32==len(dat)%32==len(mid)%32==0
    n,es=struct.unpack_from('>HH',inf,8);attrs=[];messages=[];tokens=[]
    for i in range(n):
        pos=16+i*es;off=u32(inf,pos)+8;attrs.append(inf[pos+4:pos+es])
        assert 8<=off<len(dat)
        text=[];esc=[]
        while dat[off]:
            if dat[off]==0x1a:
                size=dat[off+1];assert size>=2 and off+size<=len(dat)
                esc.append(dat[off:off+size]);text.append(f'[[{len(esc)-1}]]');off+=size
            else:text.append(bytes([dat[off]]).decode('cp1252'));off+=1
        messages.append(''.join(text));tokens.append(esc)
    return messages,tokens,attrs,mid
def common(b):
    sec=sections(b)
    assert b[16]==2 and list(sec)==[b"INF1",b"DAT1",b"MID1"]
    inf,dat,mid=[sec[x] for x in sec]
    assert all(len(x)%32==0 for x in sec.values())
    n,es=struct.unpack_from(">HH",inf,8);messages=[];tokens=[];attrs=[]
    assert struct.unpack_from(">H",mid,8)[0]==n
    for i in range(n):
        p=16+i*es;attrs.append(inf[p+4:p+es]);off=8+u32(inf,p)
        assert 8<=off<len(dat) and off%2==0
        text=[];raw=[];esc=[]
        while dat[off:off+2]!=bytes(2):
            assert off+2<=len(dat)
            if dat[off:off+2]==bytes((0,26)):
                size=dat[off+2];assert size>=4 and off+size<=len(dat)
                if raw:text.append(b"".join(raw).decode("utf-16-be"));raw=[]
                esc.append(dat[off:off+size]);text.append(f"[[{len(esc)-1}]]");off+=size
            else:raw.append(dat[off:off+2]);off+=2
        if raw:text.append(b"".join(raw).decode("utf-16-be"))
        messages.append("".join(text));tokens.append(esc)
    return messages,tokens,attrs,mid

def check_common():
    rows=list(csv.DictReader((G/"ceviri/msbt/R92P01_ortak.csv").open(encoding="utf-8-sig",newline="")))
    en,et,ea,em=common((K/"pikmin12/EngEU/message/pik12message.bmg").read_bytes())
    assert len(rows)==len(en)==139
    expect=[]
    for i,(r,source) in enumerate(zip(rows,en)):
        assert (r["anahtar"],r["EN"])==(f"pik12message_{i}",source)
        t=r["TR"];assert re.findall(r"\[\[\d+\]\]",source)==re.findall(r"\[\[\d+\]\]",t)
        expect.append(t)
    for lang in LANGDIRS:
        rel=f"pikmin12/{lang}/message/pik12message.bmg"
        src,tokens,attrs,mid=common((K/rel).read_bytes())
        assert len(src)==139 and tokens==et and mid==em
        out,ot,oa,om=common((P/rel).read_bytes())
        assert (out,ot,oa,om)==(expect,tokens,attrs,mid)
    print(f"139 özgün ortak kayıt / {139*5} fiziksel; 5 kaynak MID1 ve kontrol baytları birebir")

def check_font():
    old=RawFont((K/'pikmin12/EngEU/font/pikmin12.brfnt').read_bytes())
    outputs=[(P/f'pikmin12/{lang}/font/pikmin12.brfnt').read_bytes() for lang in LANGDIRS]
    assert len(set(outputs))==1
    f=RawFont(outputs[0])
    from font_varliklari import verify as verify_assets
    verify_assets((K/'pikmin12/EngEU/font/pikmin12.brfnt').read_bytes(),outputs[0])
    assert set(f.cmap)-set(old.cmap)=={ord(c) for c in ALIAS}
    for cp,gid in old.cmap.items():
        assert f.cmap[cp]==gid
        if cp not in map(ord,ALIAS.values()):
            assert f.pixels(gid)==old.pixels(gid) and f.metric(gid)==old.metric(gid)
    for tr,alias in ALIAS.items():
        a,c=f.cmap[ord(alias)],f.cmap[ord(tr)]
        assert a!=c and f.pixels(a)==f.pixels(c) and f.metric(a)==f.metric(c)
        assert any(f.pixels(a))
    assert all(ord(c) in f.cmap for c in 'çÇğĞıİöÖşŞüÜ')
    print('5 font, 12/12 Türkçe glif, 6 CP1252 aliası, 569 özgün glif piksel/metrik eşit')
def main():
    rows=list(csv.DictReader((G/'ceviri/msbt/R92P01.csv').open(encoding='utf-8-sig',newline='')))
    orig,_=rarc((K/'pikmin2/message/mesRes_engEU.szs').read_bytes())
    en,esc,attrs,mid=story(orig['pikmin2.bmg']);assert len(rows)==len(en)==2047
    expect=[];n=0
    for i,(r,s) in enumerate(zip(rows,en)):
        assert (r['anahtar'],r['EN'])==(f'pikmin2_{i}',s)
        t=r['TR'] if r['TR'].strip() else s
        assert re.findall(r'\[\[\d+\]\]',t)==re.findall(r'\[\[\d+\]\]',s)
        assert not any(c in t for c in ALIAS.values())
        expect.append(t.translate(FOLD));n+=bool(r['TR'].strip())
    for lang in LANGS:
        rel=f'pikmin2/message/mesRes_{lang}.szs'
        a,am=rarc((K/rel).read_bytes());b,bm=rarc((P/rel).read_bytes())
        assert set(a)==set(b)=={'pikmin2.bmc','pikmin2.bmg'} and am==bm
        assert a['pikmin2.bmc']==b['pikmin2.bmc']
        t,te,ta,tm=story(b['pikmin2.bmg'])
        assert (t,te,ta,tm)==(expect,esc,attrs,mid)
    print(f'{len(rows)} kaynak / {n} çevrilmiş, {len(rows)*len(LANGS)} fiziksel BMG mesaj; 5 RARC yerinde, MRAM/DAT/MID hizalı, BMC byte-exact')
    check_common()
    check_font()
    files={p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}
    r=ET.parse(Y/'R92P01.xml').getroot();assert r.find('id').get('game')=='R92P'
    entries=r.findall('.//file')
    assert len(entries)==len(files)==15
    assert {e.get('disc').lstrip('/') for e in entries}==files
    assert all(e.get('external')=='R92P01/files/'+e.get('disc').lstrip('/') for e in entries)
    print(f'15 hedef; {sum((P/p).stat().st_size for p in files)} B; hikâye/ortak BMG/font/XML HATA 0')
if __name__=='__main__':main()
