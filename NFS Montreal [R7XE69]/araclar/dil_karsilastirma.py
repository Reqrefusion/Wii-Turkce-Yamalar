"""Native EA Global source-language inventory and lossless text-chunk check.
No inferred locale alignment; source hash and Labels keys required."""
from pathlib import Path
import argparse,csv,hashlib,json,re,struct
from collections import defaultdict
ROOT=Path(__file__).resolve().parent.parent
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/R7XE69/kaynak/DATA/files/LANGUAGES'
C=ROOT/'ceviri'
WIDE=C/'dil_karsilastirma.csv';PHYS=C/'dil_karsilastirma_fiziksel.csv';META=C/'dil_kaynaklari.json'
CAN=C/'English_Global.csv';OUT=ROOT/'yama/riivolution/R7XE69/files/LANGUAGES/English_Global.bin'
LIST=ROOT.parent/'raporlar/dosya-listeleri/R7XE69.txt'
LOCALES=('English','French','German','Italian','Spanish','Dutch')
NAMES=LOCALES+('Labels','Largest')
TOK=re.compile(rb'%(?:\d+|[sdif]|%)|[\x01-\x1f\x7f-\x9f]|\^')
TRMAP={ord(c):v for c,v in zip('\u011f\u011e\u0131\u0130\u015f\u015e',range(0x87,0x8d))}
def sha(b):return hashlib.sha256(b).hexdigest()
def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def parse(b):
    magic,h1,n,h3,h4=struct.unpack_from('<5I',b);base=36+8*n;end=h1+8
    assert (magic,n,h3,h4)==(0x39000,1402,0x1c,11244) and base<=end<=len(b)
    pool=b[base:end];covered=bytearray(len(pool));rows=[]
    for i in range(n):
        key,off=struct.unpack_from('<II',b,36+i*8);assert 0<=off<len(pool)
        q=pool.index(0,off);raw=pool[off:q+1]
        for x in range(off,q+1):covered[x]=1
        txt=raw[:-1]
        markers=[{'byte_offset':m.start(),'hex':m.group().hex(),'type':'placeholder' if m.group().startswith(b'%') else 'linebreak' if m.group()==b'^' else 'control'} for m in TOK.finditer(txt)]
        if txt.startswith(b'*'):markers.insert(0,{'byte_offset':0,'hex':'2a','type':'leading_ui_marker'})
        rows.append({'physical_index':i,'hash':f'{key:08X}','pool_offset':off,'raw_length':len(raw),'raw_hex':raw.hex(),
            'source':txt.decode('latin1'),'markers':j(markers),'blank':int(not txt)})
    assert len({r['hash'] for r in rows})==n
    gaps=[];q=0
    while q<len(pool):
        if covered[q]:q+=1;continue
        q0=q
        while q<len(pool) and not covered[q]:q+=1
        gaps.append({'offset':q0,'hex':pool[q0:q].hex()})
    meta={'sha256':sha(b),'size':len(b),'header_hex':b[:36].hex(),'text_chunk_size':end,'text_chunk_sha':sha(b[:end]),
          'pool_length':len(pool),'gaps':gaps,'tail_size':len(b)-end,'tail_sha':sha(b[end:]),'entries':n}
    assert rebuild(rows,meta,b[end:])==b
    return rows,meta
def rebuild(rows,m,tail):
    assert len(tail)==m['tail_size'] and sha(tail)==m['tail_sha']
    pool=bytearray(m['pool_length']);filled=bytearray(len(pool))
    def put(o,b):
        assert 0<=o<=o+len(b)<=len(pool)
        for i,v in enumerate(b,o):
            if filled[i]:assert pool[i]==v
            else:pool[i]=v;filled[i]=1
    ent=bytearray()
    for i,r in enumerate(rows):
        assert int(r['physical_index'])==i
        raw=bytes.fromhex(r['raw_hex']);assert len(raw)==int(r['raw_length']) and raw.endswith(b'\0')
        off=int(r['pool_offset']);ent+=struct.pack('<II',int(r['hash'],16),off);put(off,raw)
    for g in m['gaps']:put(g['offset'],bytes.fromhex(g['hex']))
    assert all(filled)
    b=bytes.fromhex(m['header_hex'])+ent+pool
    assert len(b)==m['text_chunk_size'] and sha(b)==m['text_chunk_sha']
    return b+tail
def collect():
    fst=LIST.read_text(encoding='utf-8-sig').splitlines()
    expected={f'DATA/files/LANGUAGES/{n}_Global.bin' for n in NAMES}
    assert {s.strip() for s in fst if s.strip().startswith('DATA/files/LANGUAGES/') and s.strip().endswith('_Global.bin')}==expected
    allrows={};meta={'source_inventory_sha':sha(LIST.read_bytes()),'files':{}}
    for n in NAMES:
        path=SRC/(n+'_Global.bin');b=path.read_bytes();r,m=parse(b);allrows[n]=r
        m['disc_path']='/LANGUAGES/'+path.name;m['role']='locale' if n in LOCALES else 'labels' if n=='Labels' else 'longest_source_bank'
        meta['files'][n]=m
    index={n:{r['hash']:r for r in rs} for n,rs in allrows.items()}
    label=index['Labels'];eng=index['English'];keys=set(eng)
    assert all(set(v)==keys for v in index.values())
    assert len({r['source'] for r in allrows['Labels']})==len(label)
    canon=list(csv.DictReader(CAN.open(encoding='utf-8-sig',newline='')));assert len(canon)==1402
    pr,pm=parse(OUT.read_bytes());patch={r['hash']:r for r in pr};assert set(patch)==keys
    assert pm['tail_sha']==meta['files']['English']['tail_sha']
    meta['patched_english_sha']=pm['sha256']
    physical=[];wide=[];sourceonly=0;longest=0
    for i,(r,c) in enumerate(zip(allrows['English'],canon)):
        h=r['hash'];k=label[h]['source'];assert int(c['ID'])==i and c['KEY']==k and c['EN']==r['source']
        assert bytes.fromhex(patch[h]['raw_hex'])[:-1]==bytes(TRMAP.get(ord(ch),ord(ch)) for ch in c['TR'])
        # Largest is stored separately: actual native bytes equal a maximum-byte-length locale, proven per key.
        lens={n:int(index[n][h]['raw_length']) for n in LOCALES}
        same=[n for n in LOCALES if index[n][h]['raw_hex']==index['Largest'][h]['raw_hex']]
        longest_agrees=[n for n in same if lens[n]==max(lens.values())]
        assert longest_agrees;longest+=1
        so=[n for n in LOCALES if index[n][h]['source'] and not r['source']];sourceonly+=len(so)
        w={'ID':i,'hash':h,'KEY':k,'TR':c['TR'],'source_only_nonempty_vs_EN':j(so),'Largest_matches_longest_locale':j(longest_agrees),'Largest':index['Largest'][h]['source']}
        for n in LOCALES:w[n]=index[n][h]['source'];w[n+'_markers']=index[n][h]['markers']
        wide.append(w)
    for n in NAMES:
        for r in allrows[n]:
            h=r['hash'];physical.append({'bank':n,'disc_path':meta['files'][n]['disc_path'],'role':meta['files'][n]['role'],'KEY':label[h]['source'],**r})
    meta['stats']={'locale_banks':len(LOCALES),'auxiliary_banks':2,'physical_rows':len(physical),'locale_rows':len(LOCALES)*len(keys),
        'native_keys':len(keys),'source_only_nonempty_vs_EN':sourceonly,'longest_bank_exact_max_matches':longest,
        'marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical if r['role']=='locale'),
        'locale_blank':sum(r['blank'] for r in physical if r['role']=='locale')}
    return wide,physical,meta
def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(w,r,m):
    for path,rows in ((WIDE,w),(PHYS,r)):
        with path.open(encoding='utf-8-sig',newline='') as fp:actual=list(csv.DictReader(fp))
        assert actual==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(META.read_text(encoding='utf8'))==m
    groups=defaultdict(list)
    with PHYS.open(encoding='utf-8-sig',newline='') as fp:
        for row in csv.DictReader(fp):groups[row['bank']].append(row)
    assert set(groups)==set(NAMES)
    for n,rows in groups.items():
        meta=m['files'][n];source=(SRC/(n+'_Global.bin')).read_bytes()
        b=rebuild(rows,meta,source[meta['text_chunk_size']:]);assert b==source and sha(b)==meta['sha256']
    print('DIL HATA0',m['stats'],'8 native text chunks rebuilt exact; source tails not copied; raw marker offsets and native keys preserved')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write_csv(WIDE,w);write_csv(PHYS,r);META.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
