"""Spyborgs native LCL hash-key source alignment; auxiliary HOME fields separate."""
from pathlib import Path
import argparse,csv,io,hashlib,json,re,struct,collections
import lcl_codec as L
from wad_codec import read_wad
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison'
LOCS=('american','english','french','french_eu','german','italian','spanish','spanish_eu')
FIELDS=('locale','native_ordinal','native_hash_key','status','canonical_american_id','canonical_english_id','pool_offset','raw_byte_count','raw_text_sha256','source_text','binary_escape_bytes_json','control_bytes_json','marker_signature_json','native_secondary_a_hex','native_secondary_c_hex','secondary_pointer_sha256','alias_count','alias_group_id')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvdata(rows,fields):
    s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode('utf8')
def fst_paths(b):
    n=struct.unpack_from('>I',b,8)[0];stack=[(n,'')];out={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        x,o,z=struct.unpack_from('>III',b,12*i);p=12*n+(x&0xffffff);name=b[p:b.index(0,p)].decode('ascii');full=stack[-1][1]+'/'+name
        if x>>24:stack.append((z,full))
        else:out[full]=z
    return out
def inventory():
    fst=(L.SOURCE/'sys/fst.bin').read_bytes();paths=fst_paths(fst)
    assert sorted(p for p in paths if p.endswith('.lcl'))==sorted('/'+l+'.lcl' for l in LOCS)
    tables={};meta={}
    for l in LOCS:
        path='/'+l+'.lcl';b=(L.SOURCE/'files'/path[1:]).read_bytes();assert len(b)==paths[path]
        rr,txt=L.read_bank(b);tables[l]=(b,rr,txt)
    a=tables['american'];e=tables['english'];keys=[r[0] for r in a[1]];assert keys==[r[0] for r in e[1]]
    specs=[r for p in sorted((G/'ceviri').glob('metin.csv')) for r in csv.DictReader(p.open(encoding='utf-8-sig',newline=''))]
    original=L.export_rows();assert len(specs)==len(original)==1429 and all(all(str(n[k])==r[k] for k in ('id','adet','ornek','EN')) for n,r in zip(original,specs))
    canon={r['EN']:r['id'] for r in specs}
    source_en={k:(L.human(a[2][a[1][i][1]]),L.human(e[2][e[1][i][1]])) for i,k in enumerate(keys)}
    aligned=[];unaligned=[];alias_rows=[]
    for l,(b,rr,txt) in tables.items():
        assert len(rr)==len(keys) and [r[0] for r in rr]==keys
        aliases=collections.defaultdict(list)
        for h,o,z,c in rr:aliases[o].append(f'{h:08x}')
        for offset,members in aliases.items():
            if len(members)>1:alias_rows.append({'locale':l,'pool_offset':offset,'alias_group_id':f'{l}:{offset:x}','member_count':len(members),'native_key_hashes_json':json.dumps(members)})
        stats=collections.Counter();placeholder=not any(txt.values())
        for i,(h,o,z,c) in enumerate(rr):
            raw=txt[o];text=L.human(raw);assert L.native(text)==raw
            us,uk=source_en[h];isref=bool(us or uk)
            if placeholder:status='source_only_empty_bank'
            elif not isref:status='source_only_nonempty_key' if text else 'source_only_empty_key'
            else:status='aligned' if text else 'aligned_missing_text'
            stats[status]+=1;stats['physical_nonempty']+=bool(text);stats['binary_escape_count']+=len(L.TOKEN.findall(text))
            secondary=''
            if z==0:assert c<len(b);secondary=sha(b[c:b.index(0,c)])
            rec={'locale':l,'native_ordinal':i,'native_hash_key':f'{h:08x}','status':status,'canonical_american_id':canon.get(us,'') if us else '', 'canonical_english_id':canon.get(uk,'') if uk else '', 'pool_offset':o,'raw_byte_count':len(raw),'raw_text_sha256':sha(raw),'source_text':text,'binary_escape_bytes_json':json.dumps(L.TOKEN.findall(text)),'control_bytes_json':json.dumps([f'{v:02x}' for v in raw if v<32 or v==127]),'marker_signature_json':json.dumps(L.signature(text),ensure_ascii=False),'native_secondary_a_hex':f'{z:08x}','native_secondary_c_hex':f'{c:08x}','secondary_pointer_sha256':secondary,'alias_count':len(aliases[o]),'alias_group_id':f'{l}:{o:x}' if len(aliases[o])>1 else ''}
            (aligned if status.startswith('aligned') else unaligned).append(rec)
        meta[l]={'disc_path':'/'+l+'.lcl','source_sha256':sha(b),'source_size':len(b),'key_count':len(rr),'same_order':True,'unique_primary_offsets':len(txt),'role':'native_empty_placeholder_bank' if placeholder else 'actual_nonempty_source_locale','counts':dict(stats)}
    auxiliary=[];wadmeta={}
    cols=('ja','en','de','fr','es','it','nl','zh-Hans','en_duplicate_unlabelled','ko')
    for l in ('american','english'):
        p='Global/'+l+'.wad';b=(L.SOURCE/'files'/p).read_bytes();assert len(b)==paths['/'+p]
        rows,tail,refs,names=read_wad(b);h,n,o=rows[0];assert b[o:o+n]==tables[l][0]
        h,n,o=rows[4];hraw=b[o:o+n];assert hraw[:2]==b'\xfe\xff'
        rs=list(csv.reader(io.StringIO(hraw[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
        assert len(rs)==4 and all(len(r)==10 and r[8]==r[1] for r in rs)
        wadmeta[l]={'disc_path':'/'+p,'archive_sha256':sha(b),'lcl_member':0,'lcl_hash':f'{rows[0][0]:08x}','lcl_sha256':sha(tables[l][0]),'home_member':4,'home_hash':f'{h:08x}','home_member_name':names[h].decode('ascii'),'home_sha256':sha(hraw)}
        for i,r in enumerate(rs):
            for j,v in enumerate(r):
                auxiliary.append({'wad':p,'member_index':4,'member_hash':f'{h:08x}','native_row':i,'native_column':j,'locale_by_actual_source_text':cols[j],'status':'source_only_auxiliary_home_not_lcl','source_text':v,'source_text_sha256':sha(v.encode('utf-16-be')),'controls_json':json.dumps([f'U+{ord(c):04X}' for c in v if ord(c)<32 or ord(c)==127 or c in '①②③④'])})
    files={'native_aligned.csv':csvdata(aligned,FIELDS),'native_unaligned.csv':csvdata(unaligned,FIELDS),'home_source_only.csv':csvdata(auxiliary,tuple(auxiliary[0])),'alias_groups.csv':csvdata(alias_rows,tuple(alias_rows[0]))}
    return files,{'title_id':'RSWE08','region':'USA','source_fst_sha256':sha(fst),'native_key_count':len(keys),'canonical_unique_texts':len(specs),'aligned_rows':len(aligned),'source_only_rows':len(unaligned),'source_statuses':dict(collections.Counter(x['status'] for x in aligned+unaligned)),'home_source_only_fields':len(auxiliary),'locales':meta,'verified_source_wad_copies':wadmeta,'files_sha256':{k:sha(v) for k,v in files.items()}}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args();files,m=inventory()
    if a.export:
        assert not (D/'manifest.json').exists()
        for k,v in files.items():(D/k).write_bytes(v)
        (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all((D/k).read_bytes()==v for k,v in files.items()) and json.loads((D/'manifest.json').read_text(encoding='utf8'))==m
    print('SOURCE COMPARISON HATA 0', {k:v for k,v in m.items() if k not in ('locales','verified_source_wad_copies','files_sha256')})
    for l,v in m['locales'].items():print(l,v['role'],v['counts'])
if __name__=='__main__':main()
