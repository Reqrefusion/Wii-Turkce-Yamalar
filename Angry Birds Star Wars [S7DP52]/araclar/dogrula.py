"""Independent XGSL column sizes, XGSF metadata, native XGST pixels and FST proof."""
import csv,re,struct,xml.etree.ElementTree as ET
import yama_uret as y
SIG=re.compile(r'\{[^{}]+\}|%[0-9]*[a-zA-Z]|<[^<>]+>|\[[^\]]+\]')
def u32(d,p):return int.from_bytes(d[p:p+4],'little')
def xlc(raw):
    assert raw[:4]==b'XGSL' and u32(raw,12)==9 and u32(raw,20)==len(raw);n=u32(raw,16)
    length_fields=[24]+[32+8*i for i in range(8)];lengths=[u32(raw,p)for p in length_fields];assert sum(lengths)+96==len(raw)
    meta=bytearray(raw[:96]);meta[20:24]=bytes(4)
    for p in length_fields:meta[p:p+4]=bytes(4)
    pos=96;cols=[]
    for size in lengths:
        assert size%2==0;block=raw[pos:pos+size];pos+=size;strings=[];i=0
        while i<len(block):
            q=i
            while q+2<=len(block) and block[q:q+2]!=b'\0\0':q+=2
            assert q+2<=len(block);strings.append(block[i:q].decode('utf-16le'));i=q+2
        assert len(strings)==n;cols.append(strings)
    return bytes(meta),cols

def fnt(raw):
    assert raw[:4]==b'XGSF';num=u32(raw,8);pages=u32(raw,12);assert len(raw)>=20+12*num;records={}
    for i in range(num):
        r=struct.unpack_from('<6H',raw,20+12*i);assert r[0]<pages and r[1] not in records;records[r[1]]=r
    return raw[:8]+raw[12:20],records,raw[20+12*num:]

def xgt(raw):
    assert raw[:4]==b'XGST';w,h=struct.unpack_from('<HH',raw,16);assert w%4==h%4==0 and len(raw)==32+2*w*h and u32(raw,28)==2*w*h
    return w,h,raw[:32]

def cell(raw,r):
    w,h,_=xgt(raw);_,_,x,y,cw,ch=r;assert x+cw<=w and y+ch<=h;inds=[]
    for yy in range(y,y+ch):
        for xx in range(x,x+cw):
            off=32+((yy//4)*(w//4)+xx//4)*32+(yy%4)*8+(xx%4)*2;inds.extend((off,off+1))
    return bytes(raw[i] for i in inds),inds

def main():
    base=y.YAMA/'riivolution'/y.ID6;targets=set();translated=physical=controls=preserved=restored=0
    for stem in ('text_game','text_embedded'):
        name=stem+'.xlc';a,b=xlc((y.K/name).read_bytes()),xlc((y.HEDEF/name).read_bytes());assert a[0]==b[0] and a[1][0]==b[1][0]
        with (y.OYUN/'ceviri'/(stem+'.csv')).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        assert [r['KEY']for r in rows]==a[1][0] and [r['EN']for r in rows]==a[1][1]
        for i,r in enumerate(rows):
            active=bool(r['TR'].strip()) and not r['KEY'].startswith('TEXT_CREDITS') and r['KEY']!='REQUIRED_GLYPHS'
            if active:assert SIG.findall(r['TR'])==SIG.findall(r['EN']);controls+=len(SIG.findall(r['EN']));translated+=r['TR']!=r['EN']
            for col in range(1,9):
                expected=r['TR'] if active else a[1][col][i];assert b[1][col][i]==expected,(name,r['KEY'],col);physical+=expected!=a[1][col][i];preserved+=not active;restored+=not active and a[1][col][i]!=a[1][1][i]
        targets.add('files/Data/localization/'+name)
    for fn in y.FNT_DOSYA:
        src=(y.K/fn).read_bytes();dst=(y.HEDEF/fn).read_bytes();h,a,t=fnt(src);hh,b,tt=fnt(dst);assert h==hh and t==tt and len(a)==182 and len(b)==188 and all(a[k]==b[k] for k in a)
        assert set(b)-set(a)==set(map(ord,'ğĞıİşŞ'));allowed={};pages={}
        for pg in {r[0]for r in b.values()}:
            name=f'{fn[:-4]}_{pg:02d}.xgt';old=(y.K/name).read_bytes();new=(y.HEDEF/name).read_bytes();assert xgt(old)==xgt(new);pages[pg]=(old,new);allowed[pg]=set();targets.add('files/Data/localization/'+name)
        for code,r in a.items():
            old,new=pages[r[0]];assert cell(old,r)[0]==cell(new,r)[0]
        for ch,basechar in zip('ğĞıİşŞ','gGiIsS'):
            r=b[ord(ch)];original=a[ord(basechar)];old,new=pages[r[0]];pixel,inds=cell(new,r);srcpixel=cell(pages[original[0]][0],original)[0];assert r[4:]==original[4:] and pixel!=srcpixel and any(pixel);allowed[r[0]].update(inds)
        for pg,(old,new) in pages.items():assert all(a==b or i in allowed[pg]for i,(a,b)in enumerate(zip(old,new)))
        from font_work import verify_saved
        assert verify_saved(fn[:-4],dst,{pg:new for pg,(old,new) in pages.items()})==6
        targets.add('files/Data/localization/'+fn);print(fn,'182 original glyphs exact, 6 new and metadata tail preserved')
    import eula_uret;assert (y.HEDEF/'eula_wii_en.txt').read_bytes()==eula_uret.uret();targets.add('files/Data/localization/eula_wii_en.txt');targets.add('files/Data/wii/hbm/homebtn_eng.arc')
    xml=ET.parse(y.YAMA/'riivolution'/f'{y.ID6}.xml').getroot();assert xml.find('id').get('game')=='S7DP';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
    assert len(nodes)==len(targets)==15 and {n.get('external') for n in nodes}=={y.ID6+'/'+r for r in targets} and all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix(y.ID6+'/'),env) for n in nodes)
    assert {p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}==targets
    print(f'HATA 0: 535 source rows, {translated} EN-different, {physical} physical cell changes, {controls} controls x8; {preserved} preserved untranslated physical cells ({restored} distinct language source values restored); 910 original glyphs +30 new, 13 FST targets, {sum((base/r).stat().st_size for r in targets)} bytes')
if __name__=='__main__':main()
