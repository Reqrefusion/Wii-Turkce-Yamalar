"""RZJP69 source locale inventory from original GEOM archive slice (no media read)."""
import argparse,csv,io,json,struct,hashlib,collections,xml.etree.ElementTree as ET
from pathlib import Path
import yama_uret as y
import dogrula as v
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/RZJP69'
OUT=y.ROOT/'ceviri/dil_karsilastirma.csv'
LANGS={0x0801:'EN_0801',0x0803:'EN_0803',0x0805:'JP',0x080d:'FR',0x080f:'DE',0x0811:'IT'}
def sha(b):return hashlib.sha256(b).hexdigest()
def fst(p):
    b=p.read_bytes();n=y.u32(b,8);names=b[n*12:];stack=[];rows={}
    for i in range(1,n):
        while stack and i>=stack[-1][0]:stack.pop()
        op,o,z=struct.unpack_from('>3I',b,12*i);name=names[op&0xffffff:].split(b'\0',1)[0].decode('ascii')
        path='/'.join([v[1] for v in stack]+[name])
        if op>>24:stack.append((z,name))
        else:rows[path]=z
    return rows
def metadata(raw,lo,hi):
    n=y.u32(raw,lo+20);res=[]
    for i in range(n):
        p=lo+24+16*i;key,a,b,tag=struct.unpack_from('>IiiI',raw,p)
        begin=p+4+a;end=p+8+b
        assert begin<end<=hi and begin%4==end%4==0
        q=begin
        while raw[q:q+2]!=b'\0\0':q+=2
        assert q+2<=end and not any(raw[q:end])
        value=raw[begin:q].decode('utf-16-be')
        assert value.encode('utf-16-be')+bytes(end-q)==raw[begin:end]
        res.append((key,value,tag,begin,end))
    return res
def build(source,indexroot):
    raw=(source/'i_text.edb').read_bytes();font=(source/'i_fonts.edb').read_bytes()
    assert len(raw)==3621952 and sha(raw)=='956087d10b1af84f6dd9f8b871f4509965fbf6410ac613c5c8e75e2694fefb2d'
    fs=fst(indexroot/'sys/fst.bin');lst=(indexroot/'files/Filelist.bin').read_bytes()
    assert len(lst)==fs['Filelist.bin']==36192 and fs['Filelist.000']==913350656
    tab=y.entries(lst);fo,fr=tab['i_fonts.edb'];to,tr=tab['i_text.edb']
    assert (fr[5],tr[5])==(262144,31447040) and tr[5]+len(raw)<fs['Filelist.000']
    src=v.parse(raw);lang_ids=collections.Counter(k>>16 for k in src)
    assert lang_ids==collections.Counter(dict.fromkeys(LANGS,22))
    # Source UI anchors identify native locale family, no guessed name mapping.
    samples={0x0801:('Yes','No'),0x0803:('Yes','No'),0x0805:('はい','いいえ'),0x080d:('Oui','Non'),0x080f:('Ja','Nein'),0x0811:('Sì','No')}
    for l,expect in samples.items():
        rr=src[(l<<16)|1][2];assert tuple(r[1] for r in rr[:2])==expect and rr[0][0]==0x2800003d
    master=list(csv.DictReader(y.CSV.open(encoding='utf-8-sig',newline='')))
    assert len(master)==7196
    rows=[];counts=collections.Counter();dups=0
    patchroot=y.OUT/'RZJP69/files'
    patchlist=(patchroot/'Filelist.bin').read_bytes()
    patchfont=(patchroot/'Filelist.000.font').read_bytes()
    patchtext=(patchroot/'Filelist.000.text').read_bytes()
    newraw=v.native(patchtext[2048:]);new=v.parse(newraw);assert src.keys()==new.keys()
    assert y.u32(raw,24)==y.u32(newraw,24)
    refs=v.two(raw,72);p=76+v.four(raw,76);assert (refs,p)==(v.two(newraw,72),76+v.four(newraw,76))
    for j in range(refs):
        q=p+16*j;assert raw[q:q+8]==newraw[q:q+8] and raw[q+12:q+16]==newraw[q+12:q+16]
    for section in sorted(k&65535 for k in src if k>>16==0x0801):
        data={}
        for l,label in LANGS.items():
            hid=l<<16|section;lo,hi,rr=src[hid]
            d=metadata(raw,lo,hi);assert [r[:3] for r in d]==rr
            data[label]=d
            if l not in (0x0801,0x0803):
                nl,nh,nr=new[hid];assert raw[lo+4:hi]==newraw[nl+4:nh] and rr==nr
        en=data['EN_0801'];assert [r[:3] for r in en]==[r[:3] for r in data['EN_0803']]
        dups+=len(en)-len({r[0] for r in en})
        for j,(key,en_text,tag,begin,end) in enumerate(en):
            idx=len(rows);m=master[idx];assert (m['BOLUM'],m['SIRA'],m['HASH'],m['EN'])==(f'{section:04x}',str(j),f'{key:08x}',en_text)
            row={'BOLUM':f'{section:04x}','SIRA':j,'HASH':f'{key:08x}','TAG':f'{tag:08x}','CANONICAL_INDEX':idx}
            for l,label in LANGS.items():
                k,text,t,a,b=data[label][j];assert (k,t)==(key,tag)
                row[label]=text;row[label+'_BEGIN']=a;row[label+'_END']=b
                row[label+'_CONTROL']=json.dumps(v.TOKENS.findall(text),ensure_ascii=True,separators=(',',':'))
                counts[label]+=1
                if l in (0x0801,0x0803):
                    assert new[l<<16|section][2][j]==(key,m['TR'],tag) and v.TOKENS.findall(text)==v.TOKENS.findall(m['TR'])
            rows.append(row)
    assert len(rows)==7196 and dups==13 and counts==collections.Counter(dict.fromkeys(LANGS.values(),7196))
    # Current source slices permit the native GEOM, font, index and XML checks,
    # not the omitted original 913 MB archive tail/font sector padding reads.
    assert len(patchlist)==len(lst)
    allowed=set(range(fo,fo+4))|set(range(to+20,to+24))
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(patchlist,lst)))
    assert y.u32(patchlist,fo)==len(v.native(patchfont))
    assert y.u32(patchlist,to+20)==fs['Filelist.000']
    assert len(patchfont)==364544 and len(patchtext)%2048==0 and not any(patchtext[2048+len(newraw):])
    chars=v.fonts(font,v.native(patchfont));assert not {c for m in master for c in m['TR'] if ord(c)>=32 and c not in chars}
    xml=ET.parse(y.OUT/'RZJP69.xml').getroot();files=xml.findall('./patch/file');assert len(files)==3
    assert files[0].attrib=={'disc':'/Filelist.bin','external':'RZJP69/files/Filelist.bin'}
    assert files[1].attrib=={'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.font','offset':hex(fr[5]),'length':hex(len(patchfont)),'resize':'false'}
    assert files[2].attrib=={'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.text','offset':hex(fs['Filelist.000']-2048),'length':hex(len(patchtext)),'resize':'true'}
    q=io.StringIO(newline='');w=csv.DictWriter(q,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows);b=q.getvalue().encode('utf-8-sig')
    assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(val) for k,val in r.items()} for r in rows]
    print('SOURCE HATA 0: 7196 record identities, 43176 native locale values, 28784 foreign source values, two identical English tables; raw UTF16/control/tag/index exact. Native patch slice/font/index/XML checks HATA 0; original Filelist.000 tail/sector padding not re-read.')
    return b
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=BASE/'edb_full');ap.add_argument('--index-root',type=Path,default=BASE/'locale_source/DATA');ap.add_argument('--write',action='store_true');a=ap.parse_args()
    b=build(a.source,a.index_root)
    if a.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
if __name__=='__main__':main()

