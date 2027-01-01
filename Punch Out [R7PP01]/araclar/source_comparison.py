"""Read-only native NLOC hash-key alignment; CSV and exact markers from user source."""
from pathlib import Path
import argparse,csv,hashlib,json,re,struct,io,collections
import yama_uret as Y
from dogrula import native_nloc
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison'
FIELDS=('canonical_index','native_key','locale','role','status','native_index','utf16_offset','source_text','markers_json','control_chars_json','utf16_sha256')
def sha(b):return hashlib.sha256(b).hexdigest()
def inventory():
    tables={}
    for p in sorted(Y.K.glob('*.loc')):
        raw=p.read_bytes();head,keys,text=native_nloc(raw)
        _,locale,n,enc=struct.unpack_from('>4I',head,4)
        offs=[struct.unpack_from('>II',raw,20+i*8)[1] for i in range(n)]
        tables[p.stem]=(raw,locale,keys,text,offs)
    assert set(tables)=={'english','ukenglish','french','german','italian','spanish','nafrench','naspanish','id','longest'}
    canon=tables['english'][2];en=tables['english'][3];cset=set(canon)
    spec=list(csv.DictReader(Y.CSV.open(encoding='utf-8-sig',newline='')))
    assert len(spec)==len(canon) and all(r['anahtar']==f'msg_{i}' and r['EN']==en[i] for i,r in enumerate(spec))
    rows=[];summary={}
    for loc,(raw,lid,keys,txt,offs) in tables.items():
        kmap={k:i for i,k in enumerate(keys)}
        role='canonical_source' if loc=='english' else ('native_identifier' if loc=='id' else ('diagnostic_longest' if loc=='longest' else 'localized_source'))
        stats=collections.Counter()
        for i,k in enumerate(canon):
            j=kmap.get(k)
            if j is None:
                status='missing_key';text='';offset='';hashval='';index=''
            else:
                text=txt[j];offset=offs[j];hashval=sha(text.encode('utf-16-be'));index=j;status='aligned_empty' if not text else 'aligned'
            markers=Y.TOKEN.findall(text);controls=[f'U+{ord(c):04X}' for c in text if ord(c)<32 or ord(c)==127]
            stats[status]+=1;stats['markers']+=len(markers)
            if j is not None and role not in ('native_identifier','diagnostic_longest'):
                stats['marker_sequence_diff_vs_en']+=markers!=Y.TOKEN.findall(en[i])
            rows.append(dict(zip(FIELDS,(i,f'{k:08x}',loc,role,status,index,offset,text,json.dumps(markers,ensure_ascii=False),json.dumps(controls),hashval))))
        for j,k in enumerate(keys):
            if k in cset:continue
            text=txt[j];stats['unaligned_extra']+=1
            rows.append(dict(zip(FIELDS,('',f'{k:08x}',loc,role,'unaligned_extra',j,offs[j],text,json.dumps(Y.TOKEN.findall(text),ensure_ascii=False),json.dumps([f'U+{ord(c):04X}' for c in text if ord(c)<32 or ord(c)==127]),sha(text.encode('utf-16-be'))))))
        summary[loc]={'source_file':loc+'.loc','source_sha256':sha(raw),'locale_id':lid,'native_count':len(keys),'native_order_same':keys==canon,'role':role,'counts':dict(stats),'missing_keys':[f'{k:08x}' for k in canon if k not in kmap],'unaligned_extra_keys':[f'{k:08x}' for k in keys if k not in cset],'empty_keys':[f'{k:08x}' for k in keys if not txt[kmap[k]]]}
    out=io.StringIO(newline='');cw=csv.DictWriter(out,FIELDS,lineterminator='\n');cw.writeheader();cw.writerows(rows)
    b=out.getvalue().encode('utf8')
    return b,{'canonical_file':'english.loc','canonical_key_count':len(canon),'row_count':len(rows),'csv_sha256':sha(b),'tables':summary}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args();b,m=inventory()
    if a.export:
        assert not (D/'native_alignment.csv').exists()
        (D/'native_alignment.csv').write_bytes(b)
        (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert (D/'native_alignment.csv').read_bytes()==b and json.loads((D/'manifest.json').read_text(encoding='utf8'))==m
    print('SOURCE COMPARISON HATA 0:',m['row_count'],'records')
    for k,v in m['tables'].items():print(k,v['role'],v['counts'], 'order same',v['native_order_same'])
if __name__=='__main__':main()
