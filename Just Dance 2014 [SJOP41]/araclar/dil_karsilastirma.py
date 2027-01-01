#!/usr/bin/env python3
"""Original multilanguage LOC8 native IDs; no playback, no modification."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SJOP41/kaynak/DATA/files/BundleLogic_WII.ipk'
TOK=re.compile(r"\[[^\]]*\]|\{[^}]*\}|%[-+0-9.#]*[A-Za-z%]|#(?:NOA|NED)#|\r\n|[\r\n\t]")
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(header,rows):
    b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(header);w.writerows(rows);return b.getvalue().encode('utf-8')
def extract():
    # independently parse IPK index and read just the actual LOC8 entry
    with SOURCE.open('rb') as f:
        header=f.read(48);magic,ver,plat,base,count=struct.unpack_from('>5I',header)
        assert magic==0x50EC12BA and base>=48
        b=header+f.read(base-48);i=48;hit=[]
        for _ in range(count):
            flag,sz,zs,ts,off=struct.unpack_from('>IIIQQ',b,i);i+=28
            if flag==2:i+=8
            ln=struct.unpack_from('>I',b,i)[0];i+=4;name=b[i:i+ln];i+=ln
            ln=struct.unpack_from('>I',b,i)[0];i+=4;folder=b[i:i+ln];i+=ln+8
            parts=[name.decode('utf8'),folder.decode('utf8')]
            path='/'.join(x.strip('/') for x in parts)
            if 'localisation.loc8' in parts:
                assert path=='enginedata/localisation/localisation.loc8' and zs==0
                hit.append((path,off,sz))
        assert i==base and len(hit)==1
        path,off,sz=hit[0];f.seek(base+off);raw=f.read(sz);assert len(raw)==sz
    return path,raw,base+off
def export():
    path,b,base=extract()
    nlang,unk,n0=struct.unpack_from('>III',b);p=12;by={};phys=[];sections=[];rebuilt=bytearray(b[:12])
    assert nlang==11
    for li in range(nlang):
        start=p
        if li:
            lid,n=struct.unpack_from('>II',b,p);p+=8;rebuilt+=struct.pack('>II',lid,n)
        else:lid,n=0,n0
        assert lid not in by
        rows={}
        for idx in range(n):
            rec=p;key,size=struct.unpack_from('>II',b,p);p+=8
            assert p+size<=len(b) and key not in rows
            raw=b[p:p+size];value=raw.decode('utf-8');assert value.encode('utf-8')==raw
            state='EMPTY' if not raw else 'TEXT'
            rows[key]=value,state,str(idx)
            phys.append((lid,idx,key,rec,p,size,state,value,json.dumps([[len(value[:m.start()].encode('utf8')),m.group()] for m in TOK.finditer(value)],ensure_ascii=False),raw.hex(),sha(raw)))
            rebuilt+=struct.pack('>II',key,size)+raw;p+=size
        by[lid]=rows
        sections.append(dict(native_locale_id=lid,source_name='English' if lid==0 else None,record_count=n,section_offset=start,section_end=p,sha256=sha(b[start:p])))
    tail=b[p:];rebuilt+=tail;assert rebuilt==b
    ids=list(by[0]);assert len(ids)==3795
    canonical={int(r['ID'],0):r for r in csv.DictReader((ROOT/'ceviri/localisation.csv').open(encoding='utf-8-sig',newline=''))}
    assert set(canonical)==set(ids)
    keys=sorted(set().union(*(set(r) for r in by.values())))
    header=['ID','TR','TR_STATE']
    for lid in by:
        name='EN' if lid==0 else f'LID_{lid:02d}'
        header.extend((name,name+'_STATE',name+'_ORDINAL'))
    aligned=[]
    for key in keys:
        tr=canonical.get(key)
        if tr:assert tr['EN']==by[0][key][0]
        row=[key,tr['TR'] if tr else '','CANONICAL' if tr else 'NO_CANONICAL']
        for lid in by:row.extend(by[lid].get(key,('','MISSING','')))
        aligned.append(row)
    print('DIL HATA 0',len(keys),'native keys',len(phys),'physical records',len(sections),'native locale IDs; LOC8 exact')
    manifest=dict(game='SJOP41',source_disc='/files/BundleLogic_WII.ipk',member=path,member_absolute_offset=base,member_sha256=sha(b),header_hex=b[:12].hex(),tail_offset=p,tail_hex=tail.hex(),sections=sections,note='Only EN is explicitly named by canonical source. Other numeric native language identities are preserved without guessing the enum.')
    return {'dil_karsilastirma.csv':csvbytes(header,aligned),'dil_karsilastirma_fiziksel.csv':csvbytes(['NATIVE_LOCALE_ID','ROW','ID','RECORD_OFFSET','TEXT_OFFSET','BYTE_LENGTH','STATE','TEXT','CONTROLS_UTF8','RAW_HEX','SHA256'],phys),'dil_kaynaklari.json':(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    for name,data in export().items():
        p=ROOT/'ceviri'/name
        if a.check:
            if p.suffix=='.csv':assert list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))==list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline=''))),name
            else:assert json.loads(data)==json.loads(p.read_bytes())
        else:p.write_bytes(data)
if __name__=='__main__':main()
