"""Lossless actual CP1252 dictionary source locale audit; native file family and numeric ID only."""
from pathlib import Path
import argparse,csv,json,re
from collections import defaultdict
from dogrula import ROOT,SOURCE,FST,PATCH,FST_SHA,sha,fst_paths,MARKER,native_decode
C=ROOT/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';J=C/'dil_kaynaklari.json'
LAN={'0':'EN','0A':'EN_0A','1':'ES','2':'FR','3':'DE','4':'IT'}
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def parse(raw):
    rows=[];q=0
    for i,line in enumerate(raw.splitlines(keepends=True)):
        off=q;q+=len(line)
        if line.endswith(b'\r\n'):data=line[:-2];ending='CRLF'
        elif line.endswith(b'\n'):data=line[:-1];ending='LF'
        elif line.endswith(b'\r'):data=line[:-1];ending='CR'
        else:data=line;ending='NONE'
        assert b'\r' not in data and b'\n' not in data
        if b' ' in data:
            ident,text=data.split(b' ',1);assert ident.isdigit();ident=ident.decode('ascii');head=len(ident)+1;kind='text'
        else:ident='';text=data;head=0;kind='literal'
        txt=text.decode('cp1252');markers=[]
        for m in MARKER.finditer(txt):
            k=len(txt[:m.start()].encode('cp1252'));value=m.group().encode('cp1252')
            markers.append({'byte_offset':k,'line_byte_offset':head+k,'file_byte_offset':off+head+k,'hex':value.hex()})
        # Explicit C0 controls in native literal/blank rows (tab, etc.) are distinct from visible placeholders.
        for k,v in enumerate(text):
            if v<32 or v==127:markers.append({'byte_offset':k,'line_byte_offset':head+k,'file_byte_offset':off+head+k,'hex':f'{v:02x}'})
        markers.sort(key=lambda m:m['byte_offset'])
        rows.append({'line':i,'file_byte_offset':off,'line_bytes':len(line),'ending':ending,'raw_line_hex':line.hex(),'kind':kind,'native_id':ident,'source':txt,'markers':j(markers)})
    assert q==len(raw)
    assert b''.join(bytes.fromhex(r['raw_line_hex']) for r in rows)==raw
    ids=[r['native_id'] for r in rows if r['kind']=='text'];assert len(ids)==len(set(ids))
    return rows
def collect():
    f=FST.read_bytes();assert sha(f)==FST_SHA;paths=fst_paths(f)
    manifest=read_csv(C/'kaynaklar.csv');can=read_csv(C/'sozluk.csv');canon={(r['file'],int(r['line'])):r for r in can};assert len(canon)==2727
    source_files={r['path'] for r in manifest};assert source_files=={p.relative_to(SOURCE).as_posix() for p in (SOURCE/'others/dict').rglob('*.txt')}
    assert {'/data/'+r for r in source_files}=={p for p in paths if p.startswith('/data/others/dict/') and p.lower().endswith('.txt')}
    physical=[];bank=defaultdict(dict);meta={'fst_sha':sha(f),'files':{},'language_evidence':{},'source_folder_codes':LAN}
    for m in manifest:
        rel=m['path'];p=SOURCE/rel;parts=Path(rel).parts;code=parts[-2];lang=LAN[code];file=parts[-1]
        family='MCDic' if re.fullmatch(r'MCDic'+re.escape(code)+r'\.txt',file) else file.removesuffix('.txt')
        assert family in ('MCDic','menu','fore')
        data=p.read_bytes();assert len(data)==int(m['bytes'])==paths['/data/'+rel] and sha(data)==m['sha256']
        patch=(PATCH/'RM4P41/files/data'/rel).read_bytes();q=parse(data);assert len(q)==int(m['rows'])
        out=patch[:-2].split(b'\r\n');assert patch.endswith(b'\r\n') and len(out)==len(q)
        meta['files'][rel]={'sha256':sha(data),'size':len(data),'rows':len(q),'disc_path':'/data/'+rel,'folder':code,'locale':lang,'family':family,
                           'patch_sha':sha(patch),'patch_size':len(patch)}
        evidence={}
        for r,line in zip(q,out):
            c=canon[rel,r['line']];assert c['kind']==r['kind'] and c['id']==r['native_id'] and c['SRC']==r['source']
            if r['kind']=='text':
                ident,txt=line.split(b' ',1);assert ident.decode('ascii')==r['native_id']
                tr=native_decode(txt);assert tr==c['TR'] and MARKER.findall(r['source'])==MARKER.findall(tr)
                key=(family,int(r['native_id']));assert lang not in bank[key]
            else:
                assert line.decode('cp1252')==r['source']==c['TR'];tr=c['TR']
            phys={'file':rel,'disc_path':'/data/'+rel,'folder':code,'locale':lang,'family':family,**r,'TR_actual':tr}
            physical.append(phys)
            if r['kind']=='text':
                bank[key][lang]=phys
                if family=='menu' and r['native_id'] in ('0','2','3','5'):evidence[r['native_id']]=r['source']
        if evidence:meta['language_evidence'][code]=evidence
    # Source lexical evidence for language code mapping.
    assert [meta['language_evidence'][k]['3'] for k in LAN]==['Back','Back','Atr\u00e1s','Retour','Zur\u00fcck','Indietro']
    available={name:{m['locale'] for m in meta['files'].values() if m['family']==name} for name in ('menu','fore','MCDic')}
    wide=[];sourceonly=missingid=0
    for (family,ident),cells in sorted(bank.items()):
        present=set(cells);miss=available[family]-present;sourceonlyloc=[l for l in LAN.values() if l in cells and cells[l]['source'] and not cells.get('EN',{}).get('source')]
        sourceonly+=len(sourceonlyloc);missingid+=len(miss)
        w={'family':family,'native_id':ident,'source_only_nonempty_vs_EN':j(sourceonlyloc),'missing_id_locales':j(sorted(miss)),
           'missing_bank_locales':j(sorted(set(LAN.values())-available[family]))}
        for l in LAN.values():
            w[l]=cells[l]['source'] if l in cells else '';w[l+'_TR_actual']=cells[l]['TR_actual'] if l in cells else ''
            w[l+'_physical_source']=j({'file':cells[l]['file'],'line':cells[l]['line']}) if l in cells else ''
        wide.append(w)
    meta['stats']={'files':len(manifest),'physical_lines':len(physical),'native_id_rows':sum(r['kind']=='text' for r in physical),
        'literal_unaligned_rows':sum(r['kind']=='literal' for r in physical),'native_family_ids':len(wide),
        'source_only_nonempty_vs_EN':sourceonly,'missing_ids_in_existing_banks':missingid,
        'marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical),'source_blank_text_rows':sum(not r['source'].strip() for r in physical if r['kind']=='text')}
    return wide,physical,meta
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):
        assert read_csv(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(J.read_text(encoding='utf8'))==m
    groups=defaultdict(list)
    for r in read_csv(P):groups[r['file']].append(r)
    assert set(groups)==set(m['files'])
    for path,rows in groups.items():
        buf=bytearray()
        for i,row in enumerate(rows):
            assert int(row['line'])==i and int(row['file_byte_offset'])==len(buf)
            x=bytes.fromhex(row['raw_line_hex']);assert len(x)==int(row['line_bytes']);buf+=x
        assert sha(buf)==m['files'][path]['sha256'] and buf==(SOURCE/path).read_bytes()
    print('DIL HATA0',m['stats'],'all 16 original CP1252 files byte exact; native IDs, CRLF, literal lines and controls')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);J.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
