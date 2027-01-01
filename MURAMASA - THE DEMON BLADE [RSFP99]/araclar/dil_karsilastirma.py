"""Native Muramasa FCMP/NMSB source bank inventory and lossless decoded-message proof."""
from pathlib import Path
import argparse,csv,json,struct,hashlib,re
from collections import defaultdict
from dogrula import ROOT,SRC,PATCH,ID,LOCS,NMS,decode,strings,R,encode
C=ROOT/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';M=C/'dil_kaynaklari.json';LIST=ROOT.parent/'raporlar/dosya-listeleri/RSFP99.txt'
MARK=re.compile(r'@(?:/?[a-zA-Z#])(?:\([^)]*\)|\d+)?|%(?:\d+)?[sdf]|%%|\r\n|[\x01-\x1f\x7f-\x9f]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def parse(raw,codec):
    d=decode(raw);assert d[:4]==b'NMSB'
    size,h,z1,z2,n,z3,z4=struct.unpack_from('<7I',d,4);assert h==32 and (z1,z2,z3,z4)==(0,0,0,0)
    q=32+4*n;assert not any(d[32:q]);rows=[]
    for i in range(n):
        a=q;q=d.index(0,q)+1;v=d[a:q-1]
        s=v.decode(codec,errors='replace')
        # Source CP932 Japanese is strict-decodable; Latin source undefined C1 preserved by raw byte hex.
        if codec=='cp932':assert v.decode(codec)==s
        marks=[]
        for m in MARK.finditer(s):
            if codec=='cp932':
                off=len(s[:m.start()].encode(codec));z=len(m.group().encode(codec))
            else:off=m.start();z=len(m.group())
            vv=v[off:off+z];assert vv
            marks.append({'byte_offset':off,'absolute_decoded_offset':a+off,'hex':vv.hex()})
        rows.append({'native_index':i,'decoded_byte_offset':a,'raw_length':q-a,'raw_nul_hex':d[a:q].hex(),'source':s,
            'markers':j(marks),'blank':int(not v),'decode_replacement_count':s.count('\ufffd')})
    meta={'compressed_sha':sha(raw),'compressed_size':len(raw),'FCMP_header_hex':raw[:12].hex(),
        'decoded_sha':sha(d),'decoded_size':len(d),'NMS_header_hex':d[:32].hex(),'slot_count':n,'zero_slot_bytes':4*n,
        'tail_hex':d[q:].hex(),'encoding':codec,'declared_NMS_size':size,'standard_FEOC':d[-16:]==bytes.fromhex('46454f43000000001000000000000000')}
    assert rebuild(rows,meta)==d
    return rows,meta
def rebuild(rows,m):
    out=bytearray(bytes.fromhex(m['NMS_header_hex']))+bytes(m['zero_slot_bytes'])
    for i,r in enumerate(rows):
        assert int(r['native_index'])==i and len(out)==int(r['decoded_byte_offset'])
        raw=bytes.fromhex(r['raw_nul_hex']);assert len(raw)==int(r['raw_length']) and raw.endswith(b'\0');out+=raw
    out+=bytes.fromhex(m['tail_hex']);assert len(out)==m['decoded_size'] and sha(out)==m['decoded_sha']
    return bytes(out)
def collect():
    inventory=set(LIST.read_text(encoding='utf-8-sig').splitlines())
    files={p.relative_to(SRC).as_posix() for p in SRC.rglob('*.nms')}
    expected={p.removeprefix('DATA/files/') for p in inventory if p.startswith('DATA/files/') and '/msgsheet/' in p and p.endswith('.nms')}
    assert files==expected and len(files)==40
    physical=[];banks=defaultdict(dict);meta={'inventory_sha':sha(LIST.read_bytes()),'files':{}}
    for path in sorted(files):
        p=SRC/path;parts=Path(path).parts;loc=parts[0] if parts[0].startswith('_') else 'root_JP';fn=parts[-1]
        codec='cp932' if loc=='root_JP' else 'cp1252'
        r,m=parse(p.read_bytes(),codec)
        # Root original Japanese itemdata has a distinct native tail; do not "repair" source.
        if not m['standard_FEOC']:assert loc=='root_JP' and fn=='_itemdata.nms' and m['tail_hex']=='cd00000000'
        else:assert strings(decode(p.read_bytes()))==[bytes.fromhex(x['raw_nul_hex'])[:-1] for x in r]
        m.update({'disc_path':'/'+path,'locale':loc,'bank':fn,'source_role':'source_only_credits' if fn=='staffroll.nms' else 'separate_Japanese_root' if loc=='root_JP' else 'locale_message_bank'})
        meta['files'][path]=m
        for x in r:physical.append({'file':path,'disc_path':'/'+path,'locale':loc,'bank':fn,'role':m['source_role'],**x})
        banks[loc][fn]=r
    canon={(r['FILE'],int(r['INDEX'])):r for r in read(C/'msgsheet.csv')};assert len(canon)==2891
    wide=[];blankdiff=0;markdiff=0;sourceonly=0
    for fn in NMS:
        us=banks['_US'][fn]
        assert all(len(banks[l][fn])==len(us) for l in LOCS)
        actual=strings(decode((PATCH/ID/'files/_US/msgsheet'/fn).read_bytes()))
        for i,e in enumerate(us):
            c=canon[fn,i];raw=bytes.fromhex(e['raw_nul_hex'])[:-1]
            assert raw.decode('cp1252',errors='replace').replace('\r\n','\n')==c['EN']
            expected=encode(c['TR'].strip()) if c['TR'].strip() else raw;assert expected==actual[i]
            w={'bank':fn,'native_index':i,'identity_basis':'native_bank_ordinal_only_no_semantic_key','canonical_TR':c['TR'],
                'actual_patch_raw_hex':actual[i].hex()}
            bd=[];md=[];so=[]
            for l in LOCS:
                v=banks[l][fn][i];w[l]=v['source'];w[l+'_markers']=v['markers']
                if v['blank']!=e['blank']:bd.append(l)
                if R.findall(v['source'])!=R.findall(e['source']):md.append(l)
                if not v['blank'] and e['blank']:so.append(l)
            w['blank_diff_vs_US']=j(bd);w['native_script_marker_diff_vs_US']=j(md);w['source_only_nonempty_vs_US']=j(so)
            blankdiff+=len(bd);markdiff+=len(md);sourceonly+=len(so);wide.append(w)
    # Every Japanese root and staffroll record is independent, without forced ordinal cross-locale correspondence.
    stats={'source_files':len(files),'native_records':len(physical),'canonical_US_ordinals':len(wide),'western_locale_records':sum(r['locale'] in LOCS and r['bank'] in NMS for r in physical),
           'separate_Japanese_root_records':sum(r['locale']=='root_JP' for r in physical),'western_staffroll_records':sum(r['locale'] in LOCS and r['bank']=='staffroll.nms' for r in physical),
           'blank_differences_vs_US':blankdiff,'script_marker_differences_vs_US':markdiff,'source_only_nonempty_vs_US':sourceonly,
           'source_marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical),'source_decode_replacements':sum(r['decode_replacement_count'] for r in physical)}
    meta['stats']=stats
    return wide,physical,meta
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):
        assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(M.read_text(encoding='utf8'))==m
    groups=defaultdict(list)
    for row in read(P):groups[row['file']].append(row)
    assert set(groups)==set(m['files'])
    for path,r in groups.items():
        meta=m['files'][path];raw=(SRC/path).read_bytes()
        assert sha(raw)==meta['compressed_sha'] and rebuild(r,meta)==decode(raw)
    print('DIL HATA0',m['stats'],'all 40 native decoded NMSB rebuilt byte-exact; FCMP source SHA, original tails, raw marker positions retained')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
