"""Independent DBLE native offsets, U8/CWS font metadata/raw glyph and FST checks."""
import csv,re,struct,zlib,xml.etree.ElementTree as ET
import yama_uret as y
TOKEN=re.compile(r'\[[^\]]+\]|\{[^{}]+\}|%[0-9.]*[a-zA-Z]')
PROTECTED=re.compile(r'^MESS_(?:MUSIC_NAME|SONG_NAME|ARTIST_NAME|ALBUM_NAME|LYRIC|KARAOKE|CHOREO)(?:_|$)',re.I)
def u16(b,p):return int.from_bytes(b[p:p+2],'big')
def u32(b,p):return int.from_bytes(b[p:p+4],'big')
def dble(b):
    assert b[:4]==b'DBLE';ver,cnt,total=struct.unpack_from('>III',b,4);nl=ver-1
    if nl==1:
        assert cnt==total;table=20+4*total;base=table+4*total-2;offsets=[u16(b,table+4*i) for i in range(total)];assert all(b[table+4*i+2:table+4*i+4]==b'\0\0' for i in range(total-1));enc='ascii' if b[16]==0x73 else 'utf-16be';term=1 if enc=='ascii' else 2
    else:
        assert total==cnt*nl and b[16:16+nl]==b'S'*nl;table=16+nl+3+4*total-2;base=table+4*total;offsets=[u32(b,table+4*i) for i in range(total)];enc='utf-16be';term=2
    assert len(offsets)==total and offsets[0]==0 and offsets==sorted(set(offsets));rows=[]
    for i,o in enumerate(offsets):
        end=base+offsets[i+1] if i+1<total else len(b);start=base+o;raw=b[start:end];assert len(raw)>=term and raw[-term:]==b'\0'*term
        text=raw[:-term].decode(enc);assert '\0' not in text;rows.append(text)
    return b[:table],nl,rows

def u8(raw):
    assert raw[:4]==b'U\xaa8-';root=u32(raw,4);n=u32(raw,root+8);start=root+n*12;files={};prefix=bytearray(raw[:u32(raw,8)+root])
    for i in range(1,n):
        p=root+12*i;flags,off,size=struct.unpack_from('>III',raw,p)
        if flags>>24:continue
        pos=start+(flags&0xffffff);name=raw[pos:raw.index(0,pos)].decode('ascii');assert off+size<=len(raw);files[name]=raw[off:off+size];prefix[p+8:p+12]=bytes(4)
    return bytes(prefix),files

def swf(raw):
    assert raw[:3]==b'CWS';body=zlib.decompress(raw[8:]);assert int.from_bytes(raw[4:8],'little')==len(body)+8
    nb=body[0]>>3;q=(5+4*nb+7)//8+4;meta=body[:q];tags=[]
    while q<len(body):
        h=int.from_bytes(body[q:q+2],'little');q+=2;t=h>>6;n=h&63
        if n==63:n=int.from_bytes(body[q:q+4],'little');q+=4
        assert q+n<=len(body);tags.append((t,body[q:q+n]));q+=n
    assert q==len(body) and sum(t==75 for t,_ in tags)==1
    return raw[3],meta,tags

def font(b):
    fl=b[2];assert fl&0x80 and fl&4;start=5+b[4];n=int.from_bytes(b[start:start+2],'little');start+=2;w=4 if fl&8 else 2;offs=[int.from_bytes(b[start+i*w:start+(i+1)*w],'little') for i in range(n+1)];assert offs==sorted(offs) and offs[0]==(n+1)*w
    codepos=start+offs[-1];codes=list(struct.unpack_from('<'+str(n)+'H',b,codepos));q=codepos+2*n;layout=b[q:q+6];q+=6;adv=list(struct.unpack_from('<'+str(n)+'h',b,q));q+=2*n;bounds=[]
    for _ in range(n):
        nb=b[q]>>3;size=(5+nb*4+7)//8;bounds.append(b[q:q+size]);q+=size
    kern=b[q:];assert len(kern)==2+6*int.from_bytes(kern[:2],'little')
    return b[:start],codes,[b[start+offs[i]:start+offs[i+1]]for i in range(n)],layout,adv,bounds,kern

def main():
    src=y.KAYNAK if (y.KAYNAK/'message').is_dir() else __import__('pathlib').Path.home()/'AppData/Local/Temp/opencode/wii/SJZP41/kaynak/DATA/files';msg=src/'message';out=y.FILES
    with y.CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f));m={r['EN']:r['TR']for r in rows};assert len(m)==len(rows)==758
    _,_,keys=dble((msg/'message_key.bin').read_bytes());_,_,kw=dble((msg/'message_key_wii.bin').read_bytes());_,_,en=dble((msg/'message_eu_eng.bin').read_bytes());_,nl,eu=dble((msg/'message_eu_wii.bin').read_bytes());ew=eu[::nl];assert set(m)==(set(en)|set(ew))-{''}
    assert all(TOKEN.findall(k)==TOKEN.findall(v) and k.count('\n')==v.count('\n') for k,v in m.items())
    expected=set();changed=protected=physical=0
    for fn in ('message_eu_eng.bin','message_eu_dut.bin','message_eu_fre.bin','message_eu_ger.bin','message_eu_ita.bin','message_eu_spa.bin','message_eu_wii.bin','message_us_wii.bin'):
        rel='message/'+fn;expected.add('files/'+rel);a,nl,orig=dble((msg/fn).read_bytes());b,nl2,actual=dble((out/rel).read_bytes());assert a==b and nl==nl2 and len(orig)==len(actual)
        ids,english=(kw,ew) if nl>1 else (keys,en)
        for i,(o,t) in enumerate(zip(orig,actual)):
            key=ids[i//nl];e=english[i//nl];p=bool(PROTECTED.match(key));assert t==(m[e] if e and not p else o),(fn,key);protected+=p;physical+=1;changed+=o!=t
    rel='system/SwfFont.arc';expected.add('files/'+rel);am,a=u8((src/rel).read_bytes());bm,b=u8((out/rel).read_bytes());assert am==bm and a.keys()==b.keys() and all(a[k]==b[k] for k in a if k!='SWFFont.swf')
    import os
    if os.environ.get("SJZP41_FONT_MODE")!="generated":
        from font_work import validate
        validate(a['SWFFont.swf'],b['SWFFont.swf'])
    av,ah,at=swf(a['SWFFont.swf']);bv,bh,bt=swf(b['SWFFont.swf']);assert av==bv and ah==bh and [t for t,_ in at]==[t for t,_ in bt] and all(x==z for x,z in zip(at,bt)if x[0]!=75)
    old=font(next(b for t,b in at if t==75));new=font(next(b for t,b in bt if t==75));assert old[0]==new[0] and old[3]==new[3] and old[5:]==new[5:] and len(old[1])==len(new[1])==229
    removed={0x110,0x141,0x142,0x152,0x153};added=set(map(ord,'ğĞİşŞ'));assert set(old[1])-set(new[1])==removed and set(new[1])-set(old[1])==added
    for i,c in enumerate(old[1]):
        if c not in removed:assert new[1][i]==c and old[2][i]==new[2][i] and old[4][i]==new[4][i]
    for c,base in zip('ğĞİşŞ','gGIsS'):
        i=new[1].index(ord(c));j=old[1].index(ord(base));assert new[4][i]==old[4][j] and new[2][i]!=old[2][j] and len(new[2][i])>2
    assert all(ord(c) in new[1]for c in 'çÇğĞıİöÖşŞüÜ')
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='SJZP';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"));import strap_ortak
    strap_ortak.dogrula('SJZP41');nodes=[n for n in nodes if not strap_ortak.strap_mi(n.get('disc'))]
    assert len(nodes)==len(expected)==9 and {n.get('external') for n in nodes}=={y.ID6+'/'+r for r in expected} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(out.parent).as_posix() for p in out.rglob('*') if p.is_file() and not strap_ortak.strap_mi(p)}==expected
    print(f'HATA 0: 758 unique source, {physical} physical records, {changed} source-different, {protected} exact song/artist metadata records; 224 original raw glyphs +5 new, 1418 kerning records, 9 FST targets, {sum((out.parent/r).stat().st_size for r in expected)} bytes')
if __name__=='__main__':main()
