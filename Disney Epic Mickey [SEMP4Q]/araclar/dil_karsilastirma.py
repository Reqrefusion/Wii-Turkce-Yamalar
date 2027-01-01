"""SEMP4Q native source locale DICT tables, source-only. --write emits two CSVs."""
import argparse,csv,io,json,struct,hashlib,collections
from pathlib import Path
import dict_codec as d
OUT=d.ROOT/'ceviri'
LOC=d.S.parent.parent/'locale_source/DATA/files'
DOT=d.S.parent.parent/'dot_locale/files'
BANKS={'EN_PAL':'English_PAL','EN_NTSC':'English_NTSC','FR_PAL':'French_PAL','FR_NTSC':'French_NTSC','DE':'German','IT':'Italian','ES_PAL':'Spanish_PAL','ES_NTSC':'Spanish_NTSC','NL':'Dutch','JP':'Japanese'}
def sha(b):return hashlib.sha256(b).hexdigest()
def fst():
    b=(d.S.parent/'sys/fst.bin').read_bytes();n=d.u(b,8,'>');names=b[n*12:];stack=[(n,'')];paths={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        op,o,l=struct.unpack_from('>3I',b,12*i);s=names[op&0xffffff:].split(b'\0',1)[0].decode('utf8');name=stack[-1][1]+'/'+s
        if op>>24:stack.append((l,name))
        else:paths[name.lstrip('/')]=l
    return paths
def parse_dict(a):
    assert a[:4]==b'DICT'
    n=d.u(a,16);assert 20+12*n<=len(a)
    rows=[]
    for i in range(n):
        pos=20+12*i;h,o,m=struct.unpack_from('<III',a,pos)
        if h and o and m==0:
            q=pos+4+o+1;assert q>pos and a[q-1]==0
            end=a.index(0,q)
            text=a[q:end].decode('utf8');assert text.encode('utf8')==a[q:end]
            rows.append((i,h,q,text))
    assert len({h for i,h,q,t in rows})==len(rows)
    return rows
def startup_parse(b,name):
    # Root .pak is little-endian; .pak_wii is big-endian. Directory pointer
    # at offset 12 is 64 (EN) or 32 (DE); actual uncompressed DICT at 32 KiB.
    assert b[:4]==b'PACK';e='>' if name.endswith('_wii') else '<';align=32 if e=='>' else 8
    assert d.u(b,4,e)==1
    t=d.u(b,12,e);assert t in (32,64)
    n,size,n2,aligned=struct.unpack_from(e+'4I',b,t)
    assert n==1 and size==n2 and aligned==(size+align-1)//align*align
    assert len(b)==32768+aligned and not any(b[32768+size:])
    a=b[32768:32768+size];return a,parse_dict(a)
def render(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=f.getvalue().encode('utf-8-sig')
    assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()} for r in rows]
    return b
def build(loc):
    paths=fst();native={};data={};payload={}
    for lang,bank in BANKS.items():
        rel='packfiles/'+bank+'.pak'
        p=next(q/rel for q in (d.S,DOT,loc) if (q/rel).is_file())
        raw=p.read_bytes();assert len(raw)==paths[rel]
        st,sz,fields,a,rr=d.parse(raw,rel)
        assert rr==parse_dict(a) and d.u(a,16)==8696 and len(rr)==7245
        native[lang]=(rel,sha(raw),sha(a));data[lang]=rr;payload[lang]=a
    identified=[(i,h) for i,h,q,t in data['EN_PAL']]
    assert all([(i,h) for i,h,q,t in rr]==identified for rr in data.values())
    assert all(len({h for i,h,q,t in rr})==7245 for rr in data.values())
    master={}
    canonical=d.source_rows()
    for r in canonical:assert r['EN'] not in master;master[r['EN']]=r['id']
    d.translations() # validates current canonical EN and source identities without changing data
    result=[];seen=set();empty=collections.Counter()
    for j,(i,h) in enumerate(identified):
        row={'INDEX':i,'KEY':f'{h:08x}','PRESENT':'|'.join(BANKS)}
        for lang in BANKS:
            I,H,q,t=data[lang][j];assert (I,H)==(i,h)
            raw=t.encode('utf8');a=payload[lang]
            assert a[q:q+len(raw)]==raw and a[q-1]==a[q+len(raw)]==0
            row[lang]=t;row[lang+'_OFFSET']=q
            if lang.startswith('EN_'):
                row[lang+'_CANONICAL_ID']=master[t];seen.add(master[t])
            if not t:empty[lang]+=1
        result.append(row)
    assert empty['JP']==7187
    # Start-up root PACK aliases contain different EN and DE native keys.
    corpus=[];groups={};rootpaths=set()
    for lang,bank in [('EN','English_NTSC'),('DE','German')]:
        group=[]
        for ext in ('.pak','.pak_wii'):
            rel=bank+ext;rootpaths.add(rel)
            p=next(q/rel for q in (d.S,loc) if (q/rel).is_file())
            raw=p.read_bytes();assert len(raw)==paths[rel]
            a,rr=startup_parse(raw,rel);assert d.u(a,16)==8 and len(rr)==5
            group.append((a,rr))
            for i,h,q,t in rr:
                key=master[t] if lang=='EN' else ''
                if lang=='EN':seen.add(key)
                corpus.append(dict(FILE=rel,LANG=lang,INDEX=i,KEY=f'{h:08x}',OFFSET=q,SOURCE_SHA256=sha(raw),DICT_SHA256=sha(a),TEXT=t,STATE='TEXT' if t else 'EMPTY',EN_CANONICAL_ID=key,REASON='STARTUP_DISTINCT_KEYS'))
        assert group[0]==group[1];groups[lang]=group[0]
    assert not ({h for i,h,q,t in groups['EN'][1]} & {h for i,h,q,t in groups['DE'][1]})
    assert len(seen)==len(master) and len(corpus)==20 and len(result)==7245
    logical={x[0] for x in native.values()}|rootpaths
    assert len(logical)==14
    # Exact source bank manifest in a game-local text file is unnecessary:
    # immutable dictionary/relative source key identities and source file names
    # are fixed above, startup alias SHA appears in corpus, UTF8 proof runs on source.
    print('HATA 0: main rows',len(result),'additional locale values',len(result)*8,'startup corpus',len(corpus),'canonical ids',len(master),'native banks',len(logical),flush=True)
    print('EMPTY',dict(empty),'source bank hashes',{lang:v[1] for lang,v in native.items()},flush=True)
    return {'dil_karsilastirma.csv':render(result),'dil_kaynak_corpus.csv':render(corpus)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--locale-source',type=Path,default=LOC);
    ap.add_argument('--write',action='store_true');a=ap.parse_args()
    for fn,b in build(a.locale_source).items():
        p=OUT/fn
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
if __name__=='__main__':main()

