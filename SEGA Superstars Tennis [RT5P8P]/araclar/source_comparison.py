"""Source-only native PAC TEXT inventory, key-tuple and physical-ordinal alignment."""
from pathlib import Path
import argparse,csv,collections,hashlib,io,json,mmap,re,struct
import format as F
G=F.GAME;BASE=G/'varliklar/source_comparison'
TARGET=F.TARGETS|{0x0bc4f552}
TOK=re.compile(r'\{[^}]+\}|%[a-zA-Z][a-zA-Z0-9]*|[\r\n¶\xa0\ue000-\uf8ff]|<[A-Z]>')
def sha(x):return hashlib.sha256(x).hexdigest()
def csvdata(rows,fields):
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue().encode('utf8')
def classify(items):
    """Only repeated source-order slots bracketed by verified English entries.
    Complete tuple and row ordinal are the native identity; no locale inferred for dangling variants.
    """
    labels={};i=0;block=0
    while i<len(items):
        h=items[i][0]
        if h not in TARGET:
            labels[h]=('unverified_slot','unpaired_variant',None);i+=1;continue
        if h==0x0bc4f552:
            labels[h]=('en','verified_english_duplicate',None);i+=1;continue
        candidates=[j for j in range(i+1,min(i+7,len(items))) if items[j][0] in TARGET]
        assert candidates and candidates[0]-i in (5,6),(h,candidates)
        j=candidates[0];assert all(x[0] not in TARGET for x in items[i+1:j])
        seq=['en','fr','de','it']+(['placeholder'] if j-i==6 else [])+['es','en']
        assert len(seq)==j-i+1
        for k,lang in enumerate(seq):
            z=items[i+k]
            if lang=='placeholder':assert all(v=='Empty' for _,v,_ in z[3]) or (z[0]==0x1fec9ffc and [v for _,v,_ in z[3] if v!='Empty']==['OK'])
            labels[z[0]]=(lang, 'verified_english_target' if lang=='en' else ('reserved_placeholder_slot' if lang=='placeholder' else 'source_order_locale_slot'),block)
        i=j+1;block+=1
    return labels
def inventory():
    texts={};aligned=[];unaligned=[];alts=[];groupsmeta=[];canon={}
    specs=[]
    for p in [G/'ceviri/metin.csv']:specs.extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    row_spec={r['EN']:r for r in specs};assert len(row_spec)==len(specs)==1697
    def txtid(v):
        h=sha(v.encode('utf8'))
        if h not in texts:texts[h]={'text_sha256':h,'text':v,'markers_json':json.dumps(TOK.findall(v),ensure_ascii=False),'control_chars_json':json.dumps([f'U+{ord(c):04X}' for c in v if ord(c)<32 or ord(c)==127 or 0xe000<=ord(c)<=0xf8ff or c in '¶\xa0'],ensure_ascii=False)}
        else:assert texts[h]['text']==v
        return h
    with F.SOURCE.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        source_sha=sha(b);_,index=F.entries(b);groups=F.scan(b,index)
        # The exceptionally remote legal screen is a byte-identical TEXT copy.
        def chunk(h):
            o,s,*_=index[h];return next(d for tag,p,d in F.chunks(b[o:o+s]) if tag==b'TEXT')
        assert chunk(0x0bc4f552)==chunk(0x7544ca86)
        for keys,items0 in groups.items():
            group=sha(b''.join(struct.pack('>I',k) for k in keys));items=sorted(items0,key=lambda x:x[1])
            has=any(x[0] in TARGET for x in items)
            labels=classify(items) if has else {x[0]:('unverified_slot','source_only_template',None) for x in items}
            gm={'group_key_tuple_sha256':group,'record_count':len(keys),'key_tuple':[f'{k:08x}' for k in keys],'aligned_to_english_target':has,'members':[]}
            for hi,(h,o,pos,a) in enumerate(items):
                lang,role,block=labels[h];_,s,*_=index[h];raw=b[o:o+s];textchunk=next(d for mag,p,d in F.chunks(raw) if mag==b'TEXT')
                assert [k for k,v,x in a]==list(keys) and F.texts(textchunk)==a
                gm['members'].append({'member':f'{h:08x}','offset':o,'chunk_offset':pos,'chunk_sha256':sha(textchunk),'locale_slot':lang,'role':role,'block':block,'empty_count':sum(v in ('','Empty') for _,v,_ in a)})
                for j,(k,v,x) in enumerate(a):
                    target=aligned if has else unaligned
                    target.append({'group_key_tuple_sha256':group,'member':f'{h:08x}','entry_offset':o,'text_chunk_offset':pos,'native_ordinal':j,'key_hash':f'{k:08x}','pointer_from_chunk_data':x,'locale_slot':lang,'role':role,'block':block if block is not None else '', 'status':'literal_Empty' if v=='Empty' else 'source_empty' if not v else 'source_text','text_sha256':txtid(v),'canonical_id':row_spec[v]['id'] if h in TARGET and v in row_spec else ''})
                    if h not in TARGET:continue
                    rec=canon.get(v)
                    if rec is not None:rec['adet']+=1;continue
                    rec=canon[v]={'hash':f'{k:08x}','dosya':f'{h:08x}','adet':1};r=row_spec[v]
                    assert (r['hash'],r['dosya'])==(rec['hash'],rec['dosya']) and int(r['id'])==len(canon)-1
                    candidates=collections.OrderedDict()
                    for hh,oo,pp,aa in items:
                        value=aa[j][1]
                        if hh in TARGET or value==v or value=='Empty':continue
                        l,ro,bl=labels[hh]
                        candidates.setdefault(value,[]).append({'member':f'{hh:08x}','locale_slot':l,'role':ro,'block':bl})
                    vals=list(candidates)
                    for col in range(1,5):
                        actual=r[f'ALT{col}'];expected=vals[col-1] if col<=len(vals) else ''
                        matches=candidates.get(actual,[]) if col<=len(vals) or actual else []
                        alts.append({'canonical_id':r['id'],'group_key_tuple_sha256':group,'english_member':f'{h:08x}','native_ordinal':j,'native_key':f'{k:08x}','column':f'ALT{col}','status':'source_match' if actual==expected and matches else 'source_blank' if actual==expected else 'legacy_mismatch','actual_sha256':txtid(actual),'expected_sha256':txtid(expected),'source_members_json':json.dumps(matches,ensure_ascii=False)})
            groupsmeta.append(gm)
    assert len(canon)==len(specs) and all(int(r['adet'])==canon[r['EN']]['adet'] for r in specs)
    fields=tuple(aligned[0]);files={'native_aligned.csv':csvdata(aligned,fields),'native_unaligned.csv':csvdata(unaligned,fields),
        'source_texts.csv':csvdata(list(texts.values()),tuple(next(iter(texts.values())))),
        'legacy_alt_provenance.csv':csvdata(alts,tuple(alts[0]))}
    stats={'source_pac_sha256':source_sha,'target_records':sum(1 for r in aligned if int(r['member'],16) in TARGET),'aligned_records':len(aligned),'source_only_records':len(unaligned),'unique_source_strings':len(texts),'groups':len(groupsmeta),'roles':dict(collections.Counter(r['role'] for r in aligned)),'locale_slots':dict(collections.Counter(r['locale_slot'] for r in aligned)),'native_status':dict(collections.Counter(r['status'] for r in aligned+unaligned)),'legacy_alt_status':dict(collections.Counter(r['status'] for r in alts)),'groups_metadata':groupsmeta,'files_sha256':{k:sha(v) for k,v in files.items()}}
    return files,stats
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args();files,m=inventory()
    if a.export:
        assert not (BASE/'manifest.json').exists()
        for k,v in files.items():(BASE/k).write_bytes(v)
        (BASE/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all((BASE/k).read_bytes()==v for k,v in files.items()) and json.loads((BASE/'manifest.json').read_text(encoding='utf8'))==m
    print('SOURCE COMPARISON HATA 0', {k:v for k,v in m.items() if k not in ('groups_metadata','files_sha256')})
if __name__=='__main__':main()
