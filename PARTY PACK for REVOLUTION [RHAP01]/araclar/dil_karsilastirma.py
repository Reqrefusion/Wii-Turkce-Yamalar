#!/usr/bin/env python3
"""Native MID1 identity/UTF16BE locale comparison for Wii Play."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
import dogrula as native
ROOT=Path(__file__).resolve().parents[1]
MAP={'EN':'EN','FR':'FR','DE':'GE','IT':'IT','ES':'SP'}
def sha(b):return hashlib.sha256(b).hexdigest()
def records(raw):
    tx,esc,attrs,absent,mid=native.bmg(raw)
    ids=struct.unpack_from('>'+str(len(tx))+'I',mid,16)
    assert len(set(ids))==len(ids)
    dat=32+native.u32(raw,36);out={}
    for i,k in enumerate(ids):
        start=native.u32(raw,48+12*i)
        assert absent[i]==(start==0)
        if not start:
            assert tx[i]=='' and not esc[i]
            state='INACTIVE';field=b''
        else:
            state='TEXT' if tx[i] else 'EMPTY'
            field=bytearray();cursor=0;seen=[]
            for m in re.finditer(r'\[\[(\d+)\]\]',tx[i]):
                j=int(m[1]);seen.append(j);field+=tx[i][cursor:m.start()].encode('utf-16be')+esc[i][j];cursor=m.end()
            field+=tx[i][cursor:].encode('utf-16be')+b'\0\0'
            assert seen==list(range(len(esc[i]))) and field==raw[dat+8+start:dat+8+start+len(field)]
        out[k]=(tx[i],state,str(i),f'0x{start:08x}',attrs[i].hex(),json.dumps([b.hex() for b in esc[i]],separators=(',',':')),bytes(field).hex())
    return ids,out
def export():
    wbfs=next(Path('E:/wbfs').glob('*[[]RHAP01[]]/*.wbfs'))
    wit=ROOT.parent/'araclar/wit/wit.exe'
    fst=subprocess.check_output([str(wit),'FILES',str(wbfs),'--psel','DATA']).decode('utf8','replace').splitlines()
    expected={f'./files/{v}/Message/message.carc' for v in MAP.values()}
    actual={x for x in fst if x.startswith('./files/') and x.endswith('/Message/message.carc')}
    assert actual==expected,(actual,expected)
    banks={};manifest=[]
    for lang,folder in MAP.items():
        path=native.K/folder/'Message/message.carc';data=path.read_bytes()
        a,*_=native.u8(native.yaz0(data));assert set(a)=={'/common_message.bmg','/party_message.bmg'}
        for member,raw in a.items():
            ids,v=records(raw)
            banks[lang,member]=(ids,v)
            manifest.append(dict(locale=lang,disc=f'/files/{folder}/Message/message.carc',archive_sha256=sha(data),member=member,member_sha256=sha(raw),records=len(ids)))
    canonical={r['anahtar']:r for r in csv.DictReader((ROOT/'ceviri/msbt/RHAP01.csv').open(encoding='utf-8-sig',newline=''))}
    header=['dosya','anahtar','MID1_ID','TR']
    for lang in MAP:header.extend((lang,lang+'_state',lang+'_native_index',lang+'_offset',lang+'_INF1',lang+'_controls',lang+'_raw_utf16be'))
    header+=['NL_state'];rows=[]
    for member in sorted(a):
        ids,en=banks['EN',member];prefix=member.lstrip('/').split('_')[0]
        for lang in MAP:assert banks[lang,member][0]==ids
        for i,k in enumerate(ids):
            key=f'{prefix}_{i}';r=canonical[key];assert r['EN']==en[k][0]
            row=[prefix,key,f'0x{k:08x}',r['TR']]
            for lang in MAP:row.extend(banks[lang,member][1][k])
            rows.append(row+['MISSING_LOCALE'])
    assert len(rows)==len(canonical)==714
    b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(header);w.writerows(rows)
    print('DIL HATA 0',len(rows),'native MID1 identities',len(rows)*len(MAP),'physical source rows; exact UTF16BE control/record bytes')
    return {'dil_karsilastirma.csv':b.getvalue().encode('utf8'),'dil_kaynaklari.json':(json.dumps(dict(game='RHAP01',missing_locales=['NL'],sources=manifest),indent=2)+'\n').encode('utf8')}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    for name,data in export().items():
        p=ROOT/'ceviri'/name
        if a.check:
            if p.suffix=='.csv':assert list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf-8'),newline='')))
            else:assert json.loads(p.read_bytes())==json.loads(data)
        else:p.write_bytes(data)
if __name__=='__main__':main()
