"""Source-bound Just Dance 3 native text-bank export. Only selected BF text entries are read."""
from pathlib import Path
import argparse,csv,json,re,struct,hashlib
from collections import defaultdict
from yama_uret import BigFile,loc_sec_parse,loc_strings,OYUN,LOC_DOSYALARI,RI_KLASOR
import ui_native
C=OYUN/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';J=C/'dil_kaynaklari.json'
LOCAL=Path.home()/'AppData/Local/Temp/opencode/wii/SJDX41/acik'
PROOF=OYUN/'araclar/protected_source.json'
MAP='fcf19953.bin'
FILES=tuple(f'5ecab2f{i}.bin' for i in range(9))
LABELS=('FR','EN_ID1','EN_ID3','DE','IT','ES','EN_ID29','AUX_ID30','AUX_ID31')
MARK=re.compile(r'//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|%%|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|[\u221a\u2248\u25ca\u03c0\u2021\u2030\u00a4\u00b0\u00a9\u2019]|\\.|#(?:[A-Z]{3})+|\r\n|[\x01-\x1f\x7f-\x9f\u200b]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def parse(b):
    secs=loc_sec_parse(b);rows=[];meta={'sha256':sha(b),'size':len(b),'sections':[]}
    for si,s in enumerate(secs):
        hlen=4*len(s['hdr']);start=s['start'];count=len(s['recs']);q=start+hlen+count*28
        units=struct.unpack_from('<I',b,q)[0];pool_start=q+4;pool=b[pool_start:s['end']]
        assert len(pool)==units*2
        cover=bytearray(len(pool));ss=[]
        for i,(tag,off) in enumerate(s['recs']):
            rec=b[start+hlen+i*28:start+hlen+(i+1)*28];assert rec[:8]==struct.pack('<II',tag,off)
            if off==0xffffffff:
                raw=b'';text='';isnull=1;markers=[];po=''
            else:
                a=2*off;assert a<len(pool);q=a
                while pool[q:q+2]!=b'\0\0':q+=2;assert q<len(pool)
                q+=2;raw=pool[a:q];text=raw[:-2].decode('utf-16-le');isnull=0;po=pool_start+a
                for p in range(a,q):cover[p]=1
                markers=[]
                for m in MARK.finditer(text):
                    o=len(text[:m.start()].encode('utf-16-le'));v=m.group().encode('utf-16-le')
                    markers.append({'byte_offset':o,'absolute_byte_offset':po+o,'hex':v.hex()})
            r={'section':si,'record_index':i,'tag':f'{tag:08x}','native_pool_unit_offset':off,'record_byte_offset':start+hlen+i*28,'raw_record_hex':rec.hex(),
               'decoded_string_byte_offset':po,'raw_nul_hex':raw.hex(),'source':text,'native_null':isnull,'markers':j(markers)}
            rows.append(r);ss.append(r)
        gaps=[];q=0
        while q<len(pool):
            if cover[q]:q+=1;continue
            q0=q
            while q<len(pool) and not cover[q]:q+=1
            gaps.append({'offset':q0,'hex':pool[q0:q].hex()})
        meta['sections'].append({'section':si,'start':start,'end':s['end'],'header_hex':b[start:start+hlen].hex(),'count':count,
            'pool_units':units,'pool_start':pool_start,'pool_sha':sha(pool),'gaps':gaps})
    assert len({r['tag'] for r in rows})==len(rows)
    assert rebuild(rows,meta)==b
    return rows,meta
def rebuild(rows,m):
    groups=defaultdict(list)
    for r in rows:groups[int(r['section'])].append(r)
    out=bytearray()
    for s in m['sections']:
        rr=groups[s['section']];assert len(rr)==s['count'] and len(out)==s['start'];out+=bytes.fromhex(s['header_hex'])
        pool=bytearray(s['pool_units']*2);covered=bytearray(len(pool))
        def put(o,v):
            assert 0<=o<=o+len(v)<=len(pool)
            for k,b in enumerate(v,o):
                if covered[k]:assert pool[k]==b
                else:pool[k]=b;covered[k]=1
        for i,r in enumerate(rr):
            rec=bytes.fromhex(r['raw_record_hex']);assert len(rec)==28 and int(r['record_index'])==i and int(r['record_byte_offset'])==len(out)
            assert rec[:8]==struct.pack('<II',int(r['tag'],16),int(r['native_pool_unit_offset']));out+=rec
            if int(r['native_null']):assert int(r['native_pool_unit_offset'])==0xffffffff and not r['raw_nul_hex']
            else:
                raw=bytes.fromhex(r['raw_nul_hex']);assert raw.endswith(b'\0\0')
                put(int(r['native_pool_unit_offset'])*2,raw)
        for g in s['gaps']:put(g['offset'],bytes.fromhex(g['hex']))
        assert all(covered) and sha(pool)==s['pool_sha'];out+=struct.pack('<I',s['pool_units']);assert len(out)==s['pool_start'];out+=pool
        assert len(out)==s['end']
    assert len(out)==m['size'] and sha(out)==m['sha256'];return bytes(out)
def collect():
    proof=json.loads(PROOF.read_text(encoding='utf8'));current=(RI_KLASOR/'files/JD3.bf').read_bytes()
    bf=BigFile(current);entries={e['nm']:e for e in bf.files}
    mp=(LOCAL/MAP).read_bytes();assert len(mp)==112 and bf.read(entries[MAP])==mp
    n=struct.unpack_from('<I',mp)[0];assert n==9
    native_map=list(struct.iter_unpack('<III',mp[4:]));assert [f'{k:08x}.bin' for k,_,_ in native_map]==list(FILES) and all(z==0 for _,z,_ in native_map)
    assert [i for _,_,i in native_map]==[0,1,3,5,6,7,29,30,31]
    meta={'original_BF_sha_from_verified_proof':proof['source_bf_sha256'],'current_BF_sha':sha(current),'map_entry':{'name':MAP,'sha256':sha(mp),'raw_hex':mp.hex(),
        'records':[{'table':f,'native_language_id':i,'label':label} for f,(_,_,i),label in zip(FILES,native_map,LABELS)]},'tables':{},'language_witnesses':{}}
    physical=[];banks={};actual={}
    for f,(_,_,lid),label in zip(FILES,native_map,LABELS):
        b=(LOCAL/f).read_bytes()
        if f in LOC_DOSYALARI:assert sha(b)==proof['tables'][f]['source_table_sha256'];provenance='original_source_table_recorded_sha256'
        else:assert bf.read(entries[f])==b;provenance='unchanged_archive_entry_matches_local_extracted'
        r,m=parse(b);pm=bf.read(entries[f]);pr,_=parse(pm)
        m.update({'source_table':f,'native_language_id':lid,'label':label,'provenance':provenance,'current_patch_sha':sha(pm),'role':'main_locale' if f in LOC_DOSYALARI else 'auxiliary_localisation_id_not_assumed_language'})
        meta['tables'][f]=m
        banks[f]={x['tag']:x for x in r};actual[f]={x['tag']:x for x in pr};assert set(banks[f])==set(actual[f])
        for x in r:physical.append({'table':f,'native_language_id':lid,'label':label,'role':m['role'],**x,'TR_actual':actual[f][x['tag']]['source']})
    en=banks['5ecab2f1.bin'];assert all(set(banks[f])==set(en) for f in LOC_DOSYALARI)
    for t in ('fb800028','fb800029','fb800075','fb800076','fb8009b5'):
        meta['language_witnesses'][t]={LABELS[i]:banks[f][t]['source'] for i,f in enumerate(LOC_DOSYALARI)}
    assert meta['language_witnesses']['fb800028']==dict(zip(LABELS[:7],('Oui','Yes','Yes','Ja','S\u00ec','S\u00ed','Yes')))
    rows={r['ID'].lower().removeprefix('0x').zfill(8):r for r in read(C/'localisation.csv')};assert len(rows)==3157 and set(rows)==set(en)
    _,updates=ui_native.load();uirows,up=ui_native.load();active=ui_native.effective_updates(uirows,up)
    wide=[];sourceonly=0;nulls=0
    for key,e in en.items():
        r=rows[key];assert r['EN']==e['source'] and int(r['BOLUM'])==e['section']
        tr=active.get(int(key,16),r['TR'])
        w={'tag':key,'section':e['section'],'canonical_TR_effective':tr,'native_null_EN':e['native_null'],'source_only_nonempty_vs_EN':j([LABELS[i] for i,f in enumerate(LOC_DOSYALARI) if banks[f][key]['source'] and not e['source']])}
        sourceonly+=len(json.loads(w['source_only_nonempty_vs_EN']))
        for i,f in enumerate(LOC_DOSYALARI):
            x=banks[f][key];a=actual[f][key];assert x['section']==e['section']
            assert a['source']==tr and a['native_null']==x['native_null']
            if e['section'] in proof['protected_sections']:assert x['source']==a['source']
            w[LABELS[i]]=x['source'];w[LABELS[i]+'_markers']=x['markers'];w[LABELS[i]+'_native_null']=x['native_null'];nulls+=x['native_null']
        wide.append(w)
    assert set(banks[FILES[7]])==set(banks[FILES[8]]) and set(banks[FILES[7]])<=set(en)
    meta['stats']={'main_locale_tables':7,'auxiliary_tables':2,'native_main_tags':len(wide),'main_physical_records':7*len(wide),
        'auxiliary_physical_records':sum(len(banks[f]) for f in FILES[7:]),'source_only_nonempty_vs_EN':sourceonly,'native_null_main':nulls,
        'marker_occurrences':sum(len(json.loads(x['markers'])) for x in physical),'protected_tags_per_main_bank':proof['protected_count']}
    return wide,physical,meta
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):
        assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(J.read_text(encoding='utf8'))==m
    g=defaultdict(list)
    for r in read(P):g[r['table']].append(r)
    assert set(g)==set(FILES)
    for f,rows in g.items():assert rebuild(rows,m['tables'][f])==(LOCAL/f).read_bytes()
    assert bytes.fromhex(m['map_entry']['raw_hex'])==(LOCAL/MAP).read_bytes()
    print('DIL HATA0',m['stats'],'nine selected native text tables plus language map rebuilt byte exact; no media extraction')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);J.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
