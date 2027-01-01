"""SB3P08 native foreign MSG source corpus and strictly aligned comparison.
Never modifies master CSVs or game data. --write writes two source-only CSVs.
"""
import argparse,csv,io,json,struct,collections,hashlib,re
from pathlib import Path
import format as f
from yama_uret import encode
LANGS={'eng':'EN','ger':'DE','fre':'FR','spa':'ES','ita':'IT'}
OUT=f.GAME/'ceviri'
def sha(b):return hashlib.sha256(b).hexdigest()
def words(q):return ''.join(f'{v:04x}' for v in q)
def native_trace(q):
    if q is None:return None
    out=[];k=0
    while k<len(q):
        v=q[k]
        if v in f.ARGS:
            n=1+f.ARGS[v];assert k+n<=len(q)
            out.append(tuple(q[k:k+n]));k+=n
        else:k+=1
    return tuple(out)
def fst():
    b=(f.BASE/'gfxsource/sys/fst.bin').read_bytes();n=int.from_bytes(b[8:12],'big');stack=[];files={}
    for i in range(1,n):
        t,o,z=struct.unpack_from('>III',b,i*12)
        while stack and i>=stack[-1][0]:stack.pop()
        name=b[n*12+(t&0xffffff):].split(b'\0',1)[0].decode('ascii')
        path='/'.join([v[1] for v in stack]+[name])
        if t>>24:stack.append((z,name))
        else:files[path]=z
    return files
def render(rows):
    q=io.StringIO(newline='');w=csv.DictWriter(q,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=q.getvalue().encode('utf-8-sig')
    assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()} for r in rows]
    return b
def build():
    master={}
    for p in (OUT/'metin.csv',):
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            assert r['EN'] not in master
            master[r['EN']]=r['id']
    scope=json.loads((OUT/'ingilizce_kapsam.json').read_text(encoding='utf-8'))
    foreign_only=set(master.values())-set(scope['eligible_ids_runtime'])
    assert len(master)==21527 and len(foreign_only)==7257
    fs=fst();groups={};assets=collections.Counter()
    for path,p in f.sources():
        if not re.fullmatch(r'rom/eng/tenka/tenka_pl0(?:0[0-9]|1[0-5])\.arc',path):continue
        b=p.read_bytes();assert len(b)==fs['nativeWii/'+path]
        for e in f.arc(b):
            if e[1]!=f.MSGT:continue
            name=e[0];parts=name.split('\\');l=next(x for x in parts if x in LANGS)
            key=(path,'\\'.join('{LANG}' if x==l else x for x in parts));assert l not in groups.setdefault(key,{})
            raw=f.item(b,e);groups[key][l]=(name,sha(raw),e[-1],f.messages(raw)[2]);assets[l]+=1
    assert len(groups)==32 and assets==collections.Counter(dict.fromkeys(LANGS,32)),assets
    compare={};corpus=[];matched=collections.Counter();unmatched=collections.Counter();total=collections.Counter();seen=set();ids=set()
    def segrec(k,l,rec,j,s,ordinal,why):
        name,h,arc_entry,records=rec;q=records[j][2];st,end,t=s
        assert tuple(encode(t))==q[st:end]
        mid=master[t];ids.add(mid)
        return dict(FST='/nativeWii/'+k[0],MEMBER=name,MEMBER_NORMALIZED=k[1],ARC_ENTRY_OFFSET=arc_entry,MSG_SHA256=h,LANG=LANGS[l],ROW=j,SEGMENT=ordinal,WORD_START=st,WORD_END=end,CANONICAL_ID=mid,TEXT=t,RAW_WORDS=words(q[st:end]),ROW_SHA256=sha(bytes.fromhex(words(q))),REASON=why)
    for k,langs in sorted(groups.items()):
        assert set(langs)==set(LANGS)
        en=langs['eng']
        for l,rec in langs.items():
            if l=='eng':continue
            rows=rec[3];assert len(rows)==len(en[3])
            for j,(offset,n,q) in enumerate(rows):
                if q is None:continue
                sg=f.segments(q);eq=en[3][j][2];es=f.segments(eq) if eq is not None else []
                for ordinal,s in enumerate(sg):
                    total[l]+=1
                    key=(k,l,j,ordinal);assert key not in seen;seen.add(key)
                    why=''
                    if eq is None:why='EN_ROW_MISSING'
                    elif len(sg)!=len(es):why='SEGMENT_COUNT'
                    elif native_trace(q)!=native_trace(eq):why='STRUCTURAL_TRACE'
                    elif s[0]!=es[ordinal][0]:why='WORD_START'
                    r=segrec(k,l,rec,j,s,ordinal,why)
                    if why:
                        corpus.append(r);unmatched[l]+=1;continue
                    matched[l]+=1
                    e=segrec(k,'eng',en,j,es[ordinal],ordinal,'')
                    ck=(k,j,ordinal)
                    if ck not in compare:
                        compare[ck]=dict(FST=e['FST'],MEMBER_NORMALIZED=e['MEMBER_NORMALIZED'],ROW=j,SEGMENT=ordinal,WORD_START=e['WORD_START'],EN_MEMBER=e['MEMBER'],EN_MSG_SHA256=e['MSG_SHA256'],EN_WORD_END=e['WORD_END'],EN_CANONICAL_ID=e['CANONICAL_ID'],EN=e['TEXT'],EN_RAW_WORDS=e['RAW_WORDS'],EN_ROW_SHA256=e['ROW_SHA256'])
                    rr=compare[ck];lc=LANGS[l];assert lc not in rr
                    for suffix,field in (('_MEMBER','MEMBER'),('_ARC_ENTRY_OFFSET','ARC_ENTRY_OFFSET'),('_MSG_SHA256','MSG_SHA256'),('_WORD_END','WORD_END'),('_CANONICAL_ID','CANONICAL_ID'),('','TEXT'),('_RAW_WORDS','RAW_WORDS'),('_ROW_SHA256','ROW_SHA256')):
                        rr[lc+suffix]=r[field]
    assert foreign_only<=ids
    assert total==collections.Counter({k:scope['runtime_by_language'][k] for k in LANGS if k!='eng'})
    assert matched==collections.Counter({'ger':1074,'fre':1103,'spa':971,'ita':1127})
    assert total==matched+unmatched
    result=[]
    for k,r in sorted(compare.items()):
        r['PRESENT']='|'.join(['EN',*[v for l,v in LANGS.items() if l!='eng' and v in r]])
        for l,v in LANGS.items():
            if l=='eng':continue
            for suffix in ('_MEMBER','_ARC_ENTRY_OFFSET','_MSG_SHA256','_WORD_END','_CANONICAL_ID','','_RAW_WORDS','_ROW_SHA256'):r.setdefault(v+suffix,'')
        result.append(r)
    # Fix column order regardless of which locale first matched.
    fields=['FST','MEMBER_NORMALIZED','ROW','SEGMENT','WORD_START','PRESENT','EN_MEMBER','EN_MSG_SHA256','EN_WORD_END','EN_CANONICAL_ID','EN','EN_RAW_WORDS','EN_ROW_SHA256']
    for l,v in LANGS.items():
        if l!='eng':fields.extend(v+s for s in ('_MEMBER','_ARC_ENTRY_OFFSET','_MSG_SHA256','_WORD_END','_CANONICAL_ID','','_RAW_WORDS','_ROW_SHA256'))
    result=[{k:r[k] for k in fields} for r in result]
    print('MATCHED_EN_ROWS',len(result),'MATCHED_VALUES',sum(matched.values()),'CORPUS_ROWS',len(corpus),'TOTAL',sum(total.values()),'FOREIGN_ONLY_UNIQUE',len(foreign_only),flush=True)
    print('MATCHED',matched,'UNMATCHED',unmatched,'REASONS',collections.Counter(r['REASON'] for r in corpus),flush=True)
    return {'dil_karsilastirma.csv':render(result),'dil_kaynak_corpus.csv':render(corpus)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');a=ap.parse_args()
    files=build()
    for name,b in files.items():
        p=OUT/name
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
    print('HATA 0: FST, source ARC member identities, raw glyph/control words, canonical IDs, full foreign-source coverage')
if __name__=='__main__':main()

