"""Independent native UTF-16BE offset/control, raw glyph and FST verifier."""
import csv,re,struct,xml.etree.ElementTree as ET
import yama_uret as y
OPS={0xD:2,0xC:2,4:2,0x11:3,6:3,7:3,9:3,0x1E:5}
TOKEN=re.compile(r'⟦([0-9A-F]+)⟧|\n')
MARK=re.compile(r'⟦FFFF[0-9A-F]+⟧|<[A-Z][A-Z0-9_]*>|%[a-zA-Z]')
def source_text(units):
    s=[];i=0
    while i<len(units):
        v=units[i]
        if v==0xFFFF:
            n=OPS[units[i+1]];raw=units[i:i+n];assert len(raw)==n
            s.append('\n' if raw[1]==13 else '⟦'+''.join(f'{u:04X}' for u in raw)+'⟧');i+=n
        elif 32<=v<127:s.append(chr(v));i+=1
        else:
            j=i+1
            while j<len(units) and not 32<=units[j]<127 and units[j]!=65535:j+=1
            s.append('⟦'+''.join(f'{u:04X}' for u in units[i:j])+'⟧');i=j
    return ''.join(s)
def encode(s):
    out=[];i=0
    for m in TOKEN.finditer(s):
        out.extend(ord(c) for c in s[i:m.start()]);h=m.group(1)
        if h is None:out.extend((65535,13))
        else:
            assert len(h)%4==0;out.extend(int(h[j:j+4],16) for j in range(0,len(h),4))
        i=m.end()
    out.extend(ord(c) for c in s[i:]);return tuple(out)
def native(raw):
    n=int.from_bytes(raw[:4],'big');base=4+4*n;assert base<=len(raw) and (len(raw)-base)%2==0
    offsets=struct.unpack_from('>'+str(n)+'I',raw,4);pool=struct.unpack_from('>'+str((len(raw)-base)//2)+'H',raw,base)
    assert list(offsets)==sorted(set(offsets)) and all(o<len(pool) for o in offsets)
    prefix=pool[:offsets[0]] if n else pool;rows=[]
    for i,o in enumerate(offsets):
        end=offsets[i+1] if i+1<n else len(pool);q=o;commands=[]
        while q<end and pool[q]:
            if pool[q]==65535:
                ln=OPS[pool[q+1]];assert q+ln<=end;commands.append(pool[q:q+ln]);q+=ln
            else:q+=1
        assert q<end and pool[q]==0
        rows.append((pool[o:q],pool[q:end],commands))
    return prefix,rows

def font(raw):
    n=int.from_bytes(raw[:2],'big');assert n==455
    codes=struct.unpack_from('>'+str(n)+'H',raw,64);assert len(set(codes))==n
    mstart=64+2*n;metrics=[raw[mstart+2*k:mstart+2*k+2] for k in range(n+1)];pos=0x760;glyphs={}
    for k,c in enumerate(codes):
        m=metrics[k+1];size=((m[1]+7)//8)*96;assert pos+size<=len(raw);glyphs[c]=(m,raw[pos:pos+size]);pos+=size
    assert pos==len(raw)
    return raw[:64],metrics[0],raw[mstart+2*(n+1):0x760],glyphs

def main():
    with y.CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    m={r['EN']:y.tr_temiz(r['TR']) for r in rows};assert len(m)==len(rows)
    keys=set();targetset=set();physical=translated=controls=0;debug=0;used=set()
    for f in sorted(y.KAYNAK.glob('*.bin')):
        rel='files/data/text/'+f.name;targetset.add(rel);old=f.read_bytes();new=(y.RI_KLASOR/rel).read_bytes();prefix,a=native(old);pref,b=native(new);assert prefix==pref and len(a)==len(b)
        for (orig,tail,cmd),(actual,newtail,newcmd) in zip(a,b):
            key=source_text(orig);keys.add(key);assert key in m
            if f.name in y.DEBUG_FILES:
                assert old==new;debug+=1;continue
            t=m[key];assert MARK.findall(key)==MARK.findall(t) and key.count('\n')==t.count('\n')
            assert encode(t)==actual and tail==newtail and [c for c in cmd if c[1]!=13]==[c for c in newcmd if c[1]!=13] and cmd.count((65535,13))==newcmd.count((65535,13)),(f,key)
            used.update(ord(c) for c in y.TOK.sub('',t));physical+=1;translated+=orig!=actual;controls+=len(cmd)
    assert keys==set(m) and physical==440 and debug==13
    rel='files/data/text/defaultfont.fnt';targetset.add(rel);oh,om,op,og=font((y.KAYNAK/'defaultfont.fnt').read_bytes());nh,nm,np,ng=font((y.RI_KLASOR/rel).read_bytes());assert (oh,om,op)==(nh,nm,np)
    from font_varliklari import verify as verify_assets
    assert verify_assets((y.KAYNAK/'defaultfont.fnt').read_bytes(),(y.RI_KLASOR/rel).read_bytes(),used)==6
    lost=set(og)-set(ng);added=set(ng)-set(og);assert len(lost)==6 and added==set(map(ord,'ğĞıİşŞ')) and not lost&used
    assert all(og[k]==ng[k] for k in og.keys()&ng.keys())
    for k,base in zip('ğĞıİşŞ','gGiIsS'):
        a,b=ng[ord(k)];c,d=og[ord(base)];assert b!=d and any(b)
    assert all(ord(k) in ng for k in 'çÇğĞıİöÖşŞüÜ')
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='RDKE';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    assert len(nodes)==len(targetset)==71 and {n.get('external') for n in nodes}=={y.ID6+'/'+r for r in targetset} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(y.RI_KLASOR).as_posix() for p in y.RI_KLASOR.rglob('*') if p.is_file()}==targetset
    size=sum((y.RI_KLASOR/r).stat().st_size for r in targetset)
    print(f'HATA 0: {len(keys)} unique source strings; {physical} game records ({translated} changed), {debug} exact debug records; {controls} exact controls, {len(og.keys()&ng.keys())} preserved glyphs + 6 Turkish; 71 FST targets, {size} bytes')
if __name__=='__main__':main()
