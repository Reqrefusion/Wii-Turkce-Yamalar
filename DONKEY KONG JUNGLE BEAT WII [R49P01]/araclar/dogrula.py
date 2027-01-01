"""Independent native BMG/RARC structure, messages, escapes, fonts and FST."""
import csv,re,struct,xml.etree.ElementTree as ET
import yama_uret as y
from font_dogrula import verify as verify_font
TOKEN=re.compile(r'\[\[(\d+)\]\]')
def u16(b,o):return int.from_bytes(b[o:o+2],'big')
def u32(b,o):return int.from_bytes(b[o:o+4],'big')
def rarc(raw):
    assert raw[:4]==b'Yaz0';d=y.yaz0_ac(raw);assert d[:4]==b'RARC' and u32(d,4)==len(d)
    base=32+u32(d,12);entry=32+u32(d,44);strbase=32+u32(d,52);n=u32(d,40);meta=bytearray(d[:base]);files={};ranges=[]
    for i in range(n):
        q=entry+20*i;namepos=strbase+u16(d,q+6);name=d[namepos:d.index(0,namepos)].decode('ascii');idx=u16(d,q)
        if idx==65535:continue
        off,size=u32(d,q+8),u32(d,q+12);assert off%32==0 and base+off+size<=len(d) and name not in files
        ranges.append((off,off+size));files[name]=d[base+off:base+off+size];meta[q+8:q+16]=bytes(8)
    assert all(a[1]<=b[0] for a,b in zip(sorted(ranges),sorted(ranges)[1:]));meta[4:8]=bytes(4);meta[16:24]=bytes(8)
    return bytes(meta),files

def bmg(b):
    assert b[:8]==b'MESGbmg1' and len(b)==u32(b,8) and u32(b,12)==2 and b[16]==2 and len(b)%32==0
    assert b[32:36]==b'INF1';isz=u32(b,36);n=u16(b,40);assert n==269 and u16(b,42)==4 and isz%32==0
    dat=32+isz;assert b[dat:dat+4]==b'DAT1' and dat+u32(b,dat+4)==len(b) and u32(b,dat+4)%32==0
    offsets=struct.unpack_from('>'+str(n)+'I',b,48);start=dat+8;assert list(offsets)==sorted(set(offsets)) and offsets[0]==2 and b[start:start+2]==b'\x00\x00'
    meta=bytearray(b[:dat]);meta[8:12]=bytes(4);meta[48:48+4*n]=bytes(4*n);rows=[]
    for i,ofs in enumerate(offsets):
        q=start+ofs;limit=start+offsets[i+1] if i+1<n else len(b);text=[];esc=[]
        while q+2<=limit:
            c=u16(b,q)
            if c==0:break
            if c==0x1a:
                size=b[q+2];assert size>=4 and q+size<=limit;esc.append(b[q:q+size]);text.append(f'[[{len(esc)-1}]]');q+=size
            else:text.append(chr(c));q+=2
        assert q+2<=limit and b[q:q+2]==b'\x00\x00'
        assert (q+2==limit if i+1<n else limit-q-2<32 and not any(b[q+2:limit]))
        rows.append((''.join(text),esc))
    return bytes(meta),rows

def main():
    with y.CSV.open(encoding='utf-8-sig',newline='') as f:rows=sorted(csv.DictReader(f),key=lambda r:int(r['ID']))
    assert [int(r['ID']) for r in rows]==list(range(269));engmeta,eng=bmg(rarc((y.KAYNAK/'EuEnglish/MessageData/Message.arc').read_bytes())[1]['message.bmg']);controls=0
    for i,r in enumerate(rows):
        assert r['EN']==eng[i][0] and r['ESCS']==';'.join(e.hex() for e in eng[i][1]);assert TOKEN.findall(r['EN'])==TOKEN.findall(r['TR']);controls+=len(eng[i][1])
    used={c for r in rows for c in TOKEN.sub('',r['TR']) if c not in '\r\n'};expected=set()
    for lang in y.DILLER:
        rel=f'{lang}/MessageData/Message.arc';expected.add('files/'+rel);oldmeta,old=rarc((y.KAYNAK/rel).read_bytes());newmeta,new=rarc((y.FILES/rel).read_bytes());assert oldmeta==newmeta and old.keys()==new.keys();assert all(old[k]==new[k] for k in old if k!='message.bmg')
        bmg(old['message.bmg']);meta,actual=bmg(new['message.bmg']);assert meta==engmeta
        assert all(text==r['TR'] and esc==eng[i][1] for i,(r,(text,esc)) in enumerate(zip(rows,actual)))
        rel=f'{lang}/LayoutData/Font.arc';expected.add('files/'+rel);verify_font((y.KAYNAK/rel).read_bytes(),(y.FILES/rel).read_bytes(),used)
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='R49P';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    assert len(nodes)==len(expected)==12 and {n.get('external') for n in nodes}=={y.ID6+'/'+r for r in expected} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(y.RI_KLASOR).as_posix() for p in y.RI_KLASOR.rglob('*') if p.is_file()}==expected
    print(f'HATA 0: 269 source records, {sum(r["EN"]!=r["TR"] for r in rows)} source-different; {controls} exact escapes x6, 6 native BMG/RARC, 18 fonts, 12 FST targets, {sum((y.RI_KLASOR/r).stat().st_size for r in expected)} bytes')
if __name__=='__main__':main()
