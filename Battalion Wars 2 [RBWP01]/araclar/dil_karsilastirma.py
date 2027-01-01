"""RBWP01 source-only PAL STR comparisons. No translations, game files or existing CSVs changed."""
import argparse,csv,io,json,collections,struct,hashlib
from pathlib import Path
from font_additive_dogrula import fst
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01/font-audit-alltext/DATA/files/Data/Strings'
OUT=ROOT/'ceviri'
SUFFIX={'EN':'English','UK':'UK','FR':'French','DE':'German','IT':'Italian','ES':'Spanish','JP':'Japanese'}
GLOBAL={'EN':'eng','UK':'uk','FR':'fre','DE':'ger','IT':'ita','ES':'spa','JP':'jap'}
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(b):
    magic,n,size,z=struct.unpack_from('<4I',b);assert magic==0x5a177 and size==len(b)
    pool=16+56*n;assert pool<=len(b);rows=[]
    for i in range(n):
        v=list(struct.unpack_from('<14I',b,16+i*56));offset=v[7]
        for k in (1,2,3,7):
            o=v[k]
            if not o:v[k]=None;continue
            assert o>=pool and o%2==0 and o<len(b)
            end=b.find(b'\0\0',o)
            while end>=0 and end%2:end=b.find(b'\0\0',end+1)
            assert end>=o and end%2==0
            raw=b[o:end];v[k]=raw.decode('utf-16-le');assert v[k].encode('utf-16-le')==raw
        rows.append((v,offset))
    return n,z,rows
def meta(v):return json.dumps(v[:7]+v[8:],ensure_ascii=True,separators=(',',':'))
def state(v):return 'NULL_PTR' if v is None else 'EMPTY' if v=='' else 'TEXT'
def encode(rows):
    buf=io.StringIO(newline='');w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=buf.getvalue().encode('utf-8-sig');assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()} for r in rows]
    return b
def build(source):
    fs=fst();paths={k.rsplit('/',1)[-1] for k in fs if k.startswith('/Data/Strings/') and k.endswith('.str')}
    assert paths=={p.name for p in source.glob('*.str')} and len(paths)==502
    canon={};existing={}
    for fn in ('strings.csv','locale_ek.csv'):
        for i,r in enumerate(csv.DictReader((OUT/fn).open(encoding='utf-8-sig',newline=''))):
            assert r['EN'] not in canon;canon[r['EN']]=f'{fn}:{i}'
            existing[r['EN']]=r['TR']
    assert len(canon)==3450
    manifest=json.loads((OUT/'locale_sources.json').read_text(encoding='utf-8'))
    groups={}
    for name in sorted(p for p in paths if p.endswith('English.str')):
        prefix=name.removesuffix('English.str')
        groups[name]={l:prefix+s+'.str' for l,s in SUFFIX.items() if prefix+s+'.str' in paths}
    groups['globeng.str']={l:'glob'+s+'.str' for l,s in GLOBAL.items()}
    assert len(groups)==72 and {p for g in groups.values() for p in g.values()}==paths
    compare=[];corpus=[];counts=collections.Counter();matched=collections.Counter();states=collections.Counter();alltext=set();seen=set()
    for base,files in groups.items():
        data={}
        for l,name in files.items():
            raw=(source/name).read_bytes();assert len(raw)==fs['/Data/Strings/'+name]
            if name in manifest:assert sha(raw)==manifest[name]
            n,z,rr=parse(raw)
            data[l]=(sha(raw),n,z,rr)
        _,n,z,en=data['EN']
        assert all((N,Z)==(n,z) for h,N,Z,rr in data.values())
        for j,(ev,eo) in enumerate(en):
            em=meta(ev)
            if base.endswith('English.str') and base!='creditsEnglish.str' and ev[7] and ev[7].strip():alltext.add(ev[7])
            row={'EN_BANK':base,'ROW':j,'IDENTITY_SHA256':sha(em.encode('ascii')),'NATIVE_METADATA':em}
            present=[]
            for l in SUFFIX:
                v=None;offset=0;status='MISSING_BANK'
                if l in data:
                    h,N,Z,rr=data[l];v,offset=rr[j];counts[l]+=1
                    ident=(files[l],j);assert ident not in seen;seen.add(ident)
                    if meta(v)!=em:
                        assert l!='EN' and base=='SP_4.1English.str' and j==0
                        assert [i for i in range(14) if i!=7 and v[i]!=ev[i]]==[6]
                        status='UNALIGNED'
                        corpus.append({'BANK':files[l],'LANG':l,'ROW':j,'SOURCE_SHA256':h,'FIELD7_OFFSET':offset,'STATE':state(v[7]),'TEXT':v[7] if v[7] is not None else '','CANONICAL_REF':canon.get(v[7],''),'NATIVE_METADATA':meta(v),'REASON':'FIELD6_DIFF'})
                    else:
                        status=state(v[7]);present.append(l);matched[l]+=1
                if status in ('TEXT','EMPTY','NULL_PTR'):
                    row[l]=v[7] if v[7] is not None else ''
                    row[l+'_OFFSET']=offset;row[l+'_CANONICAL_REF']=canon.get(v[7],'')
                else:
                    row[l]='';row[l+'_OFFSET']='';row[l+'_CANONICAL_REF']=''
                row[l+'_STATE']=status;states[(l,status)]+=1
            row['PRESENT']='|'.join(present);compare.append(row)
    assert len(compare)==9812 and len(corpus)==6
    assert alltext=={k for k,ref in canon.items() if ref.startswith('strings.csv:')}
    assert counts==collections.Counter({'EN':9812,'UK':9761,'FR':9812,'DE':9812,'IT':9812,'ES':9812,'JP':9761})
    assert sum(counts.values())==len(seen)==len(corpus)+sum(matched.values())
    assert matched==collections.Counter({**{'EN':9812},**{l:counts[l]-1 for l in counts if l!='EN'}})
    print('ROWS',len(compare),'MATCHED',dict(matched),'CORPUS',len(corpus),'SOURCE_VALUES',dict(counts),flush=True)
    print('STATE_COUNTS',dict(states),flush=True)
    return {'dil_karsilastirma.csv':encode(compare),'dil_kaynak_corpus.csv':encode(corpus)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--write',action='store_true');a=ap.parse_args()
    for fn,b in build(a.source).items():
        p=OUT/fn
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
    print('HATA 0: 502 real FST STR source banks, native nontext metadata exact aligned, field7 raw UTF16 and null/empty/absent proof; 6 separate source records')
if __name__=='__main__':main()

