"""R8PP01 source message table, all 7 PAL-native message locales, never changes master/yama."""
import argparse,csv,io,collections,hashlib
from pathlib import Path
import yama_uret as y
OUT=y.OYUN/'ceviri/dil_karsilastirma.csv'
JP=y.BASE/'locale_source/DATA/files/msg/JP'
LOCALES={'US':'EN_US','UK':'EN_UK','FR':'FR','GE':'DE','IT':'IT','SP':'ES','JP':'JP'}
def parse(b,lang):
    assert b.endswith(b'\0')
    chunks=b.split(b'\0');assert chunks[-1]==b''
    if lang=='JP':
        assert chunks[-2]==b'';chunks=chunks[:-1]
    assert len(chunks)%2
    pairs=list(zip(chunks[::2][:-1],chunks[1::2]))
    assert all(k or (i==len(pairs)-1 and not v and lang!='JP') for i,(k,v) in enumerate(pairs))
    if lang!='JP':assert pairs[-1]==(b'',b'')
    assert pack(pairs,lang)==b
    return pairs
def pack(rows,lang):
    return b''.join(k+b'\0'+v+b'\0' for k,v in rows)+(b'\0' if lang=='JP' else b'')
def text(data,lang):
    codec='shift_jis' if lang=='JP' else 'latin1'
    t=data.decode(codec);assert t.encode(codec)==data;return t
def build(jp):
    roots={'US':y.K/'msg/US','UK':y.UK,'FR':y.UK.parent/'FR','GE':y.UK.parent/'GE','IT':y.UK.parent/'IT','SP':y.UK.parent/'SP','JP':jp}
    fst={v.strip().removeprefix('DATA/files/') for v in (y.REPO/'raporlar/dosya-listeleri/R8PP01.txt').read_text(encoding='utf-8-sig').splitlines() if v.strip().startswith('DATA/files/msg/') and v.strip().endswith('.txt')}
    files={f'msg/{lang}/{p.name}' for lang,root in roots.items() for p in root.glob('*.txt')}
    assert len(files)==70 and files==fst,(files-fst,fst-files)
    master=list(csv.DictReader(y.CSV.open(encoding='utf-8-sig',newline='')))
    assert len(master)==8538
    uk={int(r['index']):r for r in csv.DictReader(y.UK_CSV.open(encoding='utf-8-sig',newline=''))}
    result=[];counts=collections.Counter();used=set()
    for name in sorted(p.name for p in roots['US'].glob('*.txt')):
        raw={lang:(root/name).read_bytes() for lang,root in roots.items()}
        data={lang:parse(b,lang) for lang,b in raw.items()}
        us=data['US'];keys=[k for k,v in us]
        for lang,rs in data.items():
            assert [k for k,v in rs]==(keys[:-1] if lang=='JP' else keys)
            assert len(rs)==len(us)-(lang=='JP')
        actual={lang:[] for lang in LOCALES}
        for j,(key,val) in enumerate(us):
            i=len(result);m=master[i];key_text=text(key,'US');assert Path(name).stem+'|'+key_text==m['anahtar'] and text(val,'US')==m['EN']
            if i in uk:assert uk[i]['anahtar']==m['anahtar'] and uk[i]['EN_UK']==text(data['UK'][j][1],'UK');used.add(i)
            present=[lang for lang,rs in data.items() if j<len(rs)]
            row={'INDEX':i,'FILE':name,'RECORD_INDEX':j,'KEY':key_text,'PRESENT':'|'.join(LOCALES[l] for l in present)}
            for lang,col in LOCALES.items():
                if lang in present:
                    k,v=data[lang][j];row[col]=text(v,lang);counts[lang]+=1
                    enc='shift_jis' if lang=='JP' else 'latin1'
                    actual[lang].append((row['KEY'].encode(enc),row[col].encode(enc)))
                else:row[col]=''
            result.append(row)
        for lang,rs in actual.items():assert pack(rs,lang)==raw[lang]
    assert len(result)==8538 and used==set(uk)
    assert counts==collections.Counter({l:8528 if l=='JP' else 8538 for l in LOCALES})
    assert sum(r['PRESENT']=='EN_US|EN_UK|FR|DE|IT|ES' for r in result)==10
    assert result[929]['KEY']==result[930]['KEY']=='msg_window_item_cancel'
    q=io.StringIO(newline='');w=csv.DictWriter(q,fieldnames=list(result[0]),lineterminator='\r\n');w.writeheader();w.writerows(result)
    b=q.getvalue().encode('utf-8-sig')
    back=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))
    assert back==[{k:str(v) for k,v in r.items()} for r in result]
    print('HATA 0:',len(result),'rows',dict(counts),'all 70 source files exact; JP 10 missing empty sentinels; 108 UK overrides exact')
    return b
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--jp-source',type=Path,default=JP);ap.add_argument('--write',action='store_true');a=ap.parse_args()
    b=build(a.jp_source)
    if a.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
if __name__=='__main__':main()

