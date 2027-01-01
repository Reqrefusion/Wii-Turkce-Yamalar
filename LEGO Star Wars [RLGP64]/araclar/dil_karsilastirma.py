#!/usr/bin/env python3
"""Lossless numeric-key source-language archive; no changes to the Turkish patch."""
from pathlib import Path
import argparse,csv,hashlib,io,json,collections,sys
import dogrula as native
ROOT=Path(__file__).resolve().parents[1]
LANGS=dict(zip(native.LOCALES,('EN','FR','DE','IT','ES','DA','JP','PL','RU')))
def sha(b):return hashlib.sha256(b).hexdigest()
def csv_bytes(header,rows):
    b=io.StringIO(newline='')
    w=csv.writer(b,lineterminator='\n')
    w.writerow(header);w.writerows(rows)
    return b.getvalue().encode('utf-8')
def export():
    by={};phys=[];gaps=[];manifest=[]
    tr={r['KEY']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/metin_tr.csv').open(encoding='utf-8-sig',newline=''))}
    for name,lang in LANGS.items():
        source=native.SRC/(name+'.txt')
        data=source.read_bytes()
        records=collections.defaultdict(list);index=0;cursor=0
        pieces=[]
        for a,z,pre,key,text,suffix,end in native.spans(data):
            assert cursor<=a<z<=len(data)
            if cursor<a:
                raw=data[cursor:a];gaps.append((lang,cursor,a,raw.hex()))
                pieces.append(raw)
            raw=data[a:z];pieces.append(raw);cursor=z
            index+=1
            val='' if text is None else text.decode('utf-8')
            state='NO_VALUE' if text is None else ('EMPTY' if val=='' else 'TEXT')
            records[key].append((index,state,val))
            phys.append((lang,index,key,len(records[key]),a,z,state,val,
                         json.dumps(native.token(val),ensure_ascii=False),raw.hex(),sha(raw)))
        if cursor<len(data):
            raw=data[cursor:];gaps.append((lang,cursor,len(data),raw.hex()));pieces.append(raw)
        assert b''.join(pieces)==data
        by[lang]=records
        manifest.append(dict(locale=lang,source_path='files/Stuff/Text/'+name+'.txt',size=len(data),sha256=sha(data),records=index,keys=len(records),duplicate_keys=sum(len(v)>1 for v in records.values())))
    keys=sorted(set().union(*(set(v) for v in by.values())),key=lambda k:(int(k),k))
    header=['KEY','TR','TR_STATE']
    for lang in LANGS.values():header.extend((lang,lang+'_STATE',lang+'_PHYSICAL_ROWS'))
    aligned=[]
    for key in keys:
        row=[key,tr.get(key,''),'CANONICAL' if key in tr else 'NO_CANONICAL']
        for lang in LANGS.values():
            rr=by[lang].get(key,[])
            if len(rr)==1:
                i,st,v=rr[0];row.extend((v,st,str(i)))
            elif not rr:row.extend(('','MISSING',''))
            else:row.extend(('','DUPLICATE_UNALIGNED',json.dumps([r[0] for r in rr])))
        aligned.append(row)
    print('DIL HATA 0',len(keys),'native keys',len(phys),'physical rows',len(gaps),'gaps; 9 source files exact')
    return {'dil_karsilastirma.csv':csv_bytes(header,aligned),
            'dil_karsilastirma_fiziksel.csv':csv_bytes(['LOCALE','ROW','KEY','OCCURRENCE','START','END','STATE','TEXT','CONTROLS_JSON','RAW_HEX','SHA256'],phys),
            'dil_kaynak_bosluklar.csv':csv_bytes(['LOCALE','START','END','RAW_HEX'],gaps),
            'dil_kaynaklari.json':(json.dumps(dict(format='native numeric key, duplicate occurrences kept physical, source gaps exact',files=manifest),ensure_ascii=False,indent=2)+'\n').encode('utf-8')}
def main():
    args=argparse.ArgumentParser()
    args.add_argument('--check',action='store_true');a=args.parse_args()
    out=ROOT/'ceviri'
    for name,data in export().items():
        p=out/name
        if a.check:
            if p.suffix=='.csv':
                assert list(csv.reader(io.StringIO(data.decode('utf-8'),newline='')))==list(csv.reader(io.StringIO(p.read_bytes().decode('utf-8-sig'),newline=''))),name
            else:assert json.loads(p.read_bytes())==json.loads(data),name
        else:p.write_bytes(data)
if __name__=='__main__':main()
