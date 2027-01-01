"""Independent NLOC hash-key/UTF16 and RES descriptor / native pixel regression."""
import csv,re,struct,xml.etree.ElementTree as ET
import yama_uret as y
MARK=re.compile(r'\{[^{}]+\}')

def native_nloc(data):
    assert data[:4]==b'NLOC' and struct.unpack_from('>I',data,4)[0]==1
    n=struct.unpack_from('>I',data,12)[0];base=20+8*n;assert n==899 and struct.unpack_from('>I',data,16)[0]==1
    keys=[];offsets=[];texts=[];ends=[]
    for i in range(n):
        key,off=struct.unpack_from('>II',data,20+8*i);keys.append(key);pos=base+off*2;offsets.append(pos);end=pos
        assert base<=pos<len(data) and pos%2==0
        while end+2<=len(data) and data[end:end+2]!=b'\0\0':end+=2
        assert end+2<=len(data);texts.append(data[pos:end].decode('utf-16-be'));ends.append(end+2)
    assert len(set(keys))==len(keys)==len(set(offsets));ranges=sorted(zip(offsets,ends));assert ranges[0][0]==base and ranges[-1][1]==len(data) and all(a[1]==b[0] for a,b in zip(ranges,ranges[1:]))
    return data[:20],keys,texts

def native_font(data):
    assert len(data)%32==0
    entries=[struct.unpack_from('>III',data,0x20+12*i) for i in range(3)]
    assert [(o*32,n) for _,o,n in entries[:2]]==[(0x60,0xaab00),(0xaab60,0xaab00)]
    _,off,n=entries[2];foot=off*32;assert foot==0x155660 and data[foot+n-3:foot+n]==b'END' and not any(data[foot+n:]) and len(data)-foot-n<32
    text=data[foot:foot+n-3].decode('latin1');records=re.findall(r'Glyph (\S+) Width (\d+) (\d+) (-?\d+)',text,re.I);assert len(records)==len({r[0] for r in records})
    cells={};page=row=x=0
    for c,a,w,b in records:
        w=int(w)
        if x+w>512 and x>0:x=0;row+=1
        if row>=7:row=0;page+=1;x=0
        assert page<2 and x+w<=512
        cells[c]=(page,x,row*72,w,(int(a),w,int(b)));x+=w
    return entries,text,cells

def pixels(data,cell):
    page,x,y,w,_=cell;base=0x60+page*0xaab00+0x60;indices=[]
    for yy in range(y,y+72):
        for xx in range(x,x+w):
            off=base+((yy//4)*128+xx//4)*32+(yy%4)*8+(xx%4)*2;indices.extend((off,off+1))
    return bytes(data[i] for i in indices),indices

def verify_font(a,b):
    ae,at,ac=native_font(a);be,bt,bc=native_font(b)
    assert len(ac)==194 and len(bc)==200 and ae[:2]==be[:2] and ae[2][:2]==be[2][:2]
    yeni=('287','286','305','304','351','350')
    assert set(bc)-set(ac)==set(yeni)
    assert [s for s in bt.split('\r\n') if s.split()[1:2][:1] not in [[k] for k in yeni]]==at.split('\r\n')
    sayilar=[int(k) for k in bc if len(k)>2]
    assert sayilar==sorted(sayilar),'glif listesi kod sırasında değil'
    assert all(ac[k][3:]==bc[k][3:] and pixels(a,ac[k])[0]==pixels(b,bc[k])[0] for k in ac)
    for k,base in zip(yeni,'gGiIsS'):
        pix=pixels(b,bc[k])[0];assert bc[k][4]==ac[base][4] and any(pix) and pix!=pixels(a,ac[base])[0]
    boy=sum(s*s*2 for s in y.MIP_BOYLARI)
    sayfalar=[(0x60+p*0xaab00+0x60,0x60+p*0xaab00+0x60+boy) for p in (0,1)]
    for x,_ in sayfalar:  # küçültülmüş kopyalar taban atlasla uyumlu olmalı
        beklenen=bytearray(b[:0x155660]);y.mip_yaz(beklenen,x,y.deswizzle(b[x:x+524288]));assert bytes(beklenen)==b[:0x155660],'mipmap güncel değil'
    degisen=bytearray(a[:0x155660])
    for x,y_ in sayfalar:degisen[x:y_]=b[x:y_]
    degisen[0x40:0x44]=b[0x40:0x44]
    assert bytes(degisen)==b[:0x155660]
    print(f'{len(ac)} original glyphs exact, 6 generated glyphs distinct, RES length/alignment OK')

def main():
    out=y.YAMA/'riivolution'/y.ID6;rel='files/art/fe/english.loc';source=y.NLOC.read_bytes();header,keys,strings=native_nloc(source);ph,pk,tr=native_nloc((out/rel).read_bytes());assert header==ph and keys==pk
    with y.CSV.open(encoding='utf-8-sig',newline='') as f:spec=list(csv.DictReader(f))
    assert len(spec)==899
    controls=0
    for i,(r,en,t) in enumerate(zip(spec,strings,tr)):
        assert r['anahtar']==f'msg_{i}' and r['EN']==en and t==(r['TR'] if r['TR'].strip() else en) and MARK.findall(en)==MARK.findall(t);controls+=len(MARK.findall(en))
    # Same source hash keys across the other native language tables, though localized order may vary.
    for f in y.K.glob('*.loc'):
        _,other,_=native_nloc(f.read_bytes());assert set(other)==set(keys)
    uk='files/art/fe/ukenglish.loc'
    uh,ukeys,ut=native_nloc((out/uk).read_bytes())
    assert (uh,ukeys)==native_nloc((y.K/'ukenglish.loc').read_bytes())[:2] and ut==tr
    expected={rel,uk}
    for name in ('northamerican_genevacndn36.res','northamerican_geo36.res'):
        rel='files/art/fe/fonts/'+name;expected.add(rel);verify_font((y.K/'fonts'/name).read_bytes(),(out/rel).read_bytes())
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='R7PP';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    assert len(nodes)==len(expected)==4 and {n.get('external') for n in nodes}=={y.ID6+'/'+r for r in expected} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==expected
    print(f'HATA 0: 899 native source records, {sum(a!=b for a,b in zip(strings,tr))} translated, {controls} exact controls, 2 fonts, 4 FST targets, {sum((out/r).stat().st_size for r in expected)} bytes')
if __name__=='__main__':main()
