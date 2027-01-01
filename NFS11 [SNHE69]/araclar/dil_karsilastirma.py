"""Native XGSL source-language export with explicit column IDs and physical byte proof."""
from pathlib import Path
import argparse,csv,json,struct,hashlib,re
from collections import defaultdict
from dogrula import ROOT,SOURCE,PATCH,TEMP,PROTECTED,xlc as native_xlc,fst
C=ROOT/'ceviri';WIDE=C/'dil_karsilastirma.csv';PHYS=C/'dil_karsilastirma_fiziksel.csv';MAN=C/'dil_kaynaklari.json'
NAME='Localisation/nfs_n2wii_hal.XLC';EMPTY='Localisation/nfs_n2wii.XLC'
FST=TEMP/'redaksiyon-source/DATA/sys/fst.bin'
langs={0:'EN',2:'DE',3:'IT',1:'FR',4:'ES',7:'NL',5:'JP'}
MARK=re.compile(r'%[diDsSfFuxX%]|\r\n|[\x01-\x1f\x7f-\x9f\u200b\ue000-\uf8ff]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def decode(b):
    assert b[:4]==b'XGSL' and u32(b,20)==len(b)
    n,c=u32(b,16),u32(b,12);assert c==8 and n in (0,1273)
    start=32+8*(c-1);p=start;header=b[:start];cols=[];meta=[]
    for idx in range(c):
        off=24+8*idx;size,ident=struct.unpack_from('<II',b,off)
        assert size%2==0 and p+size<=len(b)
        limit=p+size;records=[];q=p
        while q<limit:
            q0=q
            while b[q:q+2]!=b'\0\0':
                q+=2;assert q<limit
            q+=2;raw=b[q0:q];text=raw[:-2].decode('utf-16-le')
            markers=[]
            for m in MARK.finditer(text):
                prefix=text[:m.start()].encode('utf-16-le');v=m.group().encode('utf-16-le')
                markers.append({'byte_offset':len(prefix),'absolute_byte_offset':q0+len(prefix),'hex':v.hex()})
            records.append({'index':len(records),'column_index':idx,'column_id':ident,'byte_offset':q0,'column_offset':q0-p,'byte_length':len(raw),
                            'raw_utf16le_hex':raw.hex(),'source':text,'markers':j(markers),'blank':int(not text)})
        assert q==limit and len(records)==n
        cols.append(records);meta.append({'column_index':idx,'column_id':ident,'byte_offset':p,'size':size,'sha256':sha(b[p:limit]),'records':n});p=limit
    assert p==len(b)
    m={'sha256':sha(b),'size':len(b),'header_hex':header.hex(),'columns':meta,'rows':n}
    assert rebuild([r for col in cols for r in col],m)==b
    return cols,m
def rebuild(rows,m):
    by=defaultdict(list)
    for r in rows:by[int(r['column_index'])].append(r)
    out=bytearray(bytes.fromhex(m['header_hex']))
    for c in m['columns']:
        records=by[c['column_index']];assert len(records)==c['records'] and len(out)==c['byte_offset']
        before=len(out)
        for i,r in enumerate(records):
            assert int(r['index'])==i and int(r['column_id'])==c['column_id'] and int(r['byte_offset'])==len(out)
            raw=bytes.fromhex(r['raw_utf16le_hex']);assert len(raw)==int(r['byte_length']) and raw.endswith(b'\0\0')
            assert raw[:-2].decode('utf-16-le')==r['source'];out+=raw
        assert len(out)-before==c['size'] and sha(out[before:])==c['sha256']
    assert len(out)==m['size'] and sha(out)==m['sha256']
    return bytes(out)
def collect():
    fstraw=FST.read_bytes();paths=fst(fstraw)
    assert {x for x in paths if x.lower().endswith('.xlc')}=={'/Data/'+NAME,'/Data/'+EMPTY}
    source=(SOURCE/NAME).read_bytes();empty=(SOURCE/EMPTY).read_bytes();actual=(PATCH/NAME).read_bytes()
    cols,m=decode(source);ec,em=decode(empty);pc,pm=decode(actual)
    assert m['rows']==1273 and em['rows']==0 and all(not c for c in ec)
    om,o=native_xlc(source);nm,n=native_xlc(actual);assert om==nm and o[0]==n[0]
    ids=[x['column_id'] for x in m['columns']];assert ids[0]==6 and set(ids[1:])==set(langs)
    assert len({r['source'] for r in cols[0]})==1273
    # Source lexical witnesses from ordinary UI keys prove language labels; raw IDs remain canonical.
    witnesses={}
    for k in ('CANCEL','CONTINUE','YES','NO','OPTIONS'):
        i=next(r['index'] for r in cols[0] if r['source']==k)
        witnesses[k]={langs[ids[c]]:cols[c][i]['source'] for c in range(1,8)}
    assert witnesses['CANCEL']=={'EN':'CANCEL','DE':'ABBRECHEN','IT':'ANNULLA','FR':'ANNULER','ES':'CANCELAR','NL':'ANNULEREN','JP':'\u30ad\u30e3\u30f3\u30bb\u30eb'}
    meta={'fst_sha':sha(fstraw),'files':{NAME:{**m,'disc':'/Data/'+NAME,'patched_sha':pm['sha256']},EMPTY:{**em,'disc':'/Data/'+EMPTY,'role':'empty_auxiliary_native_table'}},
          'column_ids':{'KEY':ids[0],**{langs[k]:k for k in langs}},'language_witnesses':witnesses}
    canon=list(csv.DictReader((C/'strings.csv').open(encoding='utf-8-sig',newline='')));assert len(canon)==1273
    wide=[];physical=[];sourceonly=0;protected=0
    for i,r in enumerate(canon):
        key=cols[0][i]['source'];assert r['KEY']==key and r['EN']==cols[1][i]['source']
        isprotected=key.startswith(PROTECTED);protected+=isprotected
        so=[langs[ids[c]] for c in range(1,8) if cols[c][i]['source'] and not r['EN']]
        sourceonly+=len(so)
        w={'index':i,'KEY':key,'canonical_TR':r['TR'],'protected_metadata':int(isprotected),'source_only_nonempty_vs_EN':j(so)}
        for c in range(1,8):
            lang=langs[ids[c]];src=cols[c][i]['source'];tr=pc[c][i]['source'];w[lang]=src;w[lang+'_TR_actual']=tr
            assert tr==src if isprotected else tr==(r['TR'] if r['TR'].strip() else r['EN']).replace('\u200b','')
        wide.append(w)
    for c,col in enumerate(cols):
        label='KEY' if c==0 else langs[ids[c]]
        for r in col:
            i=r['index'];key=cols[0][i]['source']
            physical.append({'member':NAME,'language':label,'KEY':key,'role':'native_key' if c==0 else 'source_locale',
                            'protected_metadata':int(key.startswith(PROTECTED)),**r})
    meta['stats']={'native_keys':len(wide),'locale_columns':7,'physical_locale_cells':1273*7,'physical_key_cells':1273,
        'empty_auxiliary_rows':0,'source_only_nonempty_vs_EN':sourceonly,'protected_source_rows':protected,
        'source_blank_cells':sum(r['blank'] for r in physical if r['role']=='source_locale'),
        'marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical if r['role']=='source_locale')}
    return wide,physical,meta
def write(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(w,r,m):
    for path,rows in ((WIDE,w),(PHYS,r)):
        with path.open(encoding='utf-8-sig',newline='') as fp:actual=list(csv.DictReader(fp))
        assert actual==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(MAN.read_text(encoding='utf8'))==m
    with PHYS.open(encoding='utf-8-sig',newline='') as fp:rr=list(csv.DictReader(fp))
    assert rebuild(rr,m['files'][NAME])==(SOURCE/NAME).read_bytes()
    assert rebuild([],m['files'][EMPTY])==(SOURCE/EMPTY).read_bytes()
    print('DIL HATA0',m['stats'],'both XGSL native files byte-exact; native IDs, locale cells and markers')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(WIDE,w);write(PHYS,r);MAN.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
