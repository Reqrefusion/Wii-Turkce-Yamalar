"""RVVP78 native StringTable source locales by actual 32-bit keys, read-only."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,collections,struct
from dogrula import table,fst_paths,SRC,LOCS,EN_SHA,MARKS
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison'
FIELDS=('locale','canonical_ordinal','native_ordinal','native_id','identity_kind','status','pool_offset','raw_offset','raw_length','raw_sha256','value','markers_json','control_bytes_hex','leading_ws_hex','trailing_ws_hex','shared_offset_ids_json','tail_record_hex')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvdata(rows):
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=FIELDS,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue().encode('utf8')
def inventory():
    fst=(SRC/'sys/fst.bin').read_bytes();paths=fst_paths(fst)
    bp=SRC/'files/locale/en/stringtable/stringTable.asset';base=bp.read_bytes();assert sha(base)==EN_SHA
    canonical,_,basetail=table(base);keys=[v[0] for v in canonical];en={v[0]:v[2] for v in canonical}
    spec=list(csv.DictReader((G/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
    assert [(r['ID'],r['EN']) for r in spec]==[(k,en[k]) for k in keys]
    aligned=[];unaligned=[];meta={}
    for loc in LOCS:
        path=f'/locale/{loc}/stringtable/stringTable.asset';raw=(SRC/'files'/path[1:]).read_bytes();assert paths[path]==len(raw)
        rr,end,tail=table(raw);assert tail==basetail
        idx={k:i for i,(k,o,s,q) in enumerate(rr)};aliases=collections.defaultdict(list)
        for k,o,s,q in rr:aliases[o].append(k)
        counts=collections.Counter()
        for j,k in enumerate(keys):
            z=idx.get(k)
            if z is None:unaligned.append({'locale':loc,'canonical_ordinal':j,'native_id':k,'status':'missing_native_id'});counts['missing_native_id']+=1;continue
            i,o,s,q=rr[z];b=raw[48+o:q-1];assert b.decode('utf8')==s
            x={'locale':loc,'canonical_ordinal':j,'native_ordinal':z,'native_id':k,'identity_kind':'implicit_extra_slot' if k=='EXTRA' else 'native_u32_id','status':'aligned_empty' if not s else 'aligned','pool_offset':o,'raw_offset':48+o,'raw_length':len(b),'raw_sha256':sha(b),'value':s,'markers_json':json.dumps(MARKS.findall(s),ensure_ascii=False),'control_bytes_hex':json.dumps([f'{c:02x}' for c in b if c<32 or c==127]),'leading_ws_hex':re.match(r'^\s*',s).group().encode('utf8').hex(),'trailing_ws_hex':re.search(r'\s*$',s).group().encode('utf8').hex(),'shared_offset_ids_json':json.dumps(aliases[o]),'tail_record_hex':tail[8*z:8*z+8].hex()}
            aligned.append(x);counts[x['status']]+=1;counts['markers']+=len(MARKS.findall(s));counts['marker_sequence_diff_vs_en']+=MARKS.findall(s)!=MARKS.findall(en[k])
        for z,(k,o,s,q) in enumerate(rr):
            if k in en:continue
            b=raw[48+o:q-1];unaligned.append({'locale':loc,'native_ordinal':z,'native_id':k,'status':'source_only_unaligned','pool_offset':o,'raw_offset':48+o,'raw_length':len(b),'raw_sha256':sha(b),'value':s,'markers_json':json.dumps(MARKS.findall(s),ensure_ascii=False),'control_bytes_hex':json.dumps([f'{c:02x}' for c in b if c<32 or c==127]),'tail_record_hex':tail[8*z:8*z+8].hex()});counts['source_only_unaligned']+=1
        meta[loc]={'disc_path':path,'source_sha256':sha(raw),'source_size':len(raw),'pool_end':end,'tail_sha256':sha(tail),'native_ids':len(rr),'unique_offsets':len(aliases),'same_order':list(idx)==keys,'counts':dict(counts)}
    files={'native_aligned.csv':csvdata(aligned),'native_unaligned.csv':csvdata(unaligned)}
    return files,{'source_fst_sha256':sha(fst),'native_key_count':len(keys),'aligned_rows':len(aligned),'unaligned_rows':len(unaligned),'locales':meta,'files_sha256':{k:sha(v) for k,v in files.items()}}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args();files,m=inventory()
    if a.export:
        assert not (D/'manifest.json').exists()
        for n,b in files.items():(D/n).write_bytes(b)
        (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all((D/n).read_bytes()==b for n,b in files.items()) and json.loads((D/'manifest.json').read_text(encoding='utf8'))==m
    print('SOURCE COMPARISON HATA 0',m['aligned_rows'],'aligned',m['unaligned_rows'],'unaligned',{k:v['counts'] for k,v in m['locales'].items()})
if __name__=='__main__':main()
