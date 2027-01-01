"""Ordinary UI-only source comparison of selected native MJ.bf locale records.
Original MJ.bf unavailable locally; non-English members have historical unchanged-source audit,
current byte proof only. English source is canonical CSV, original raw offsets not claimed."""
from pathlib import Path
import argparse,csv,json,struct,hashlib,re
from collections import defaultdict
from yama_uret import abe_sabitler,abe_kayitlar,lzo1x_coz
from dogrula import OYUN,DST
C=OYUN/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';M=C/'dil_kaynaklari.json'
SELECT={'28017c60':0,'28017c65':2,'28017c6a':0,'28017c6f':1,'28017c79':0,'28017c7e':1}
LANGS=('FR','EN','DE','IT','ES')
MARK=re.compile(r'//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|%%|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|[\u221a\u2248\u25ca\u03c0\u2021\u2030\u00a4\u00b0\u00a9\u2019]|\\.|#(?:[A-Z]{3})+|\r\n|[\x01-\x1f\x7f-\x9f\u200b]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def member(f,ent):
    f.seek(ent['off']);h=f.read(32);csize,usize,ref,typ=struct.unpack_from('<4I',h)
    if typ==2:
        b=f.read(csize);assert len(b)==csize==usize
    elif typ==4:
        one,n=struct.unpack('<II',f.read(8));assert one==1
        sizes=struct.unpack('<'+'I'*n,f.read(4*n));blocks=[lzo1x_coz(f.read(x)) for x in sizes];b=b''.join(blocks);assert len(b)==usize
    else:raise AssertionError(typ)
    return b,h
def parse_object(b,selected):
    p=0;objects=[];rows=None
    while p<len(b):
        oi=len(objects)
        if oi==0:
            assert struct.unpack_from('<I',b,p+4)[0]==0xDEAFBEEF
            key,fa,fb,ver,n=struct.unpack_from('<5I',b,p+8);h=28;kind='root'
        else:
            assert struct.unpack_from('<I',b,p)[0]==0xDEAFBEEF
            key,v=struct.unpack_from('<2I',b,p+4)
            if v==0:objects.append({'object_index':oi,'kind':'stub','native_object_key':f'{key:08X}','decoded_offset':p,'length':12});p+=12;continue
            sz,fh,ver,n=struct.unpack_from('<4I',b,p+8);h=24;kind='obj'
        ent=p+h;u=struct.unpack_from('<I',b,ent+28*n)[0];pool=ent+28*n+4;end=pool+2*u;assert end<=len(b)
        if kind=='obj':assert sz==end-p-12
        desc={'object_index':oi,'kind':kind,'native_object_key':f'{key:08X}','decoded_offset':p,'length':end-p,'record_count':n,'pool_units':u}
        objects.append(desc)
        if oi==selected:
            rows=[];desc.update({'header_hex':b[p:ent].hex(),'pool_offset':pool,'native_object_sha':sha(b[p:end])})
            for i in range(n):
                q=ent+i*28;tag,off=struct.unpack_from('<II',b,q);a=pool+2*off;assert a<end
                z=a
                while b[z:z+2]!=b'\0\0':z+=2;assert z<end
                z+=2;raw=b[a:z];text=raw[:-2].decode('utf-16-le')
                marks=[]
                for m in MARK.finditer(text):
                    loc=len(text[:m.start()].encode('utf-16-le'));v=m.group().encode('utf-16-le')
                    marks.append({'byte_offset':loc,'absolute_decoded_offset':a+loc,'hex':v.hex()})
                rows.append({'object_index':oi,'native_object_key':f'{key:08X}','record_index':i,'entry_key':f'{tag:08X}',
                    'native_record_offset':q,'native_record_hex':b[q:q+28].hex(),'pool_unit_offset':off,
                    'text_decoded_offset':a,'raw_nul_hex':raw.hex(),'current_member_text':text,'markers':j(marks)})
        # All unselected objects are skipped by header/length only; no lyrics/music/song/title/credit/tutorial text decoded.
        p=end
    assert p==len(b) and rows is not None and len({r['entry_key'] for r in rows})==len(rows)
    return rows,objects
def collect():
    canon=defaultdict(dict)
    for r in read(C/'metinler.csv'):
        g=r['Dosya']
        if g in SELECT and int(r['Nesne'])==SELECT[g]:
            key=r['Key'];assert key not in canon[g];canon[g][key]=r
    assert sum(map(len,canon.values()))==382
    meta={'source_status':'original MJ.bf unavailable locally; non-English selected members are current patch members covered by prior original-unchanged audit; independent original raw bytes unverified',
        'English_source_status':'canonical metinler.csv EN source text; current patched English raw retained separately, no original raw/offset claim',
        'scope':'ordinary UI objects only; other objects skipped using native header/size; no lyrics/song/credit/tutorial/audio/video export',
        'historical_audit_reference':'README prior 687 unchanged BF records byte-equal original; no prior per-entry SHA available',
        'current_BF_size':DST.stat().st_size,'selected_members':{},'excluded_family':'28017c74 song/album/video metadata not accessed'}
    bank={};physical=[]
    with DST.open('rb') as f:
        n,base=abe_sabitler(f.read(64));f.seek(0);header=f.read(base);meta['current_BF_header_sha']=sha(header)
        entries={r['ad']:r for r in abe_kayitlar(header,n)};assert n==694
        for g,oi in SELECT.items():
            bank[g]={};baseid=int(g,16)
            for di,l in zip((-1,0,1,2,3),LANGS):
                name=f'{baseid+di:08x}.bin';ent=entries[name];b,h=member(f,ent)
                rows,objects=parse_object(b,oi);assert set(canon[g])=={r['entry_key'] for r in rows}
                # Actual native object keys differ by locale; exact entry key in corresponding object is used.
                meta['selected_members'][name]={'member':name,'family':g,'locale':l,'current_slot':ent['slot'],'current_offset':ent['off'],
                    'current_decoded_sha':sha(b),'current_decoded_size':len(b),'current_native_header_hex':h.hex(),
                    'selected_object_index':oi,'selected_rows':len(rows),'objects':objects,
                    'source_provenance':'canonical_EN_text_only_current_patch_fields' if l=='EN' else 'historical_unchanged_audit_current_member_raw'}
                bank[g][l]={r['entry_key']:r for r in rows}
                for r in rows:
                    cr=canon[g][r['entry_key']]
                    assert int(cr['Sira'])==r['record_index']
                    if l=='EN':assert r['current_member_text']==cr['TR']
                    physical.append({'family':g,'member':name,'locale':l,
                        'provenance':meta['selected_members'][name]['source_provenance'],
                        'source_text':cr['EN'] if l=='EN' else r['current_member_text'],**r})
    wide=[];witness={}
    for g in SELECT:
        for key,cr in canon[g].items():
            w={'family':g,'object_index':SELECT[g],'entry_key':key,'EN_CANONICAL_SOURCE':cr['EN'],'TR_actual':bank[g]['EN'][key]['current_member_text']}
            for l in LANGS:
                r=bank[g][l][key]
                if l!='EN':w[l+'_historical_source']=r['current_member_text'];w[l+'_markers']=r['markers']
                w[l+'_native_object_key']=r['native_object_key']
            wide.append(w)
            if cr['EN']=='Back' and g=='28017c6a':
                witness[key]={'EN_CANONICAL_SOURCE':cr['EN'],**{l:bank[g][l][key]['current_member_text'] for l in LANGS if l!='EN'}}
    assert witness.get('09319BA3')=={'EN_CANONICAL_SOURCE':'Back','FR':'Retour','DE':'Zur\u00fcck','IT':'Indietro','ES':'Atr\u00e1s'}
    meta['language_witness']=witness
    meta['stats']={'ordinary_UI_keys_physical_per_language':len(wide),'selected_members':len(meta['selected_members']),
        'ordinary_UI_physical_records':len(physical),'historical_source_non_EN_records':sum(r['locale']!='EN' for r in physical),
        'canonical_EN_records':sum(r['locale']=='EN' for r in physical),'current_marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical),
        'excluded_canonical_rows':2660-len(wide)}
    return wide,physical,meta
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(M.read_text(encoding='utf8'))==m
    # Independent selected native record bytes, not reconstruction of excluded mixed-content objects.
    groups=defaultdict(list)
    for x in read(P):groups[x['member']].append(x)
    with DST.open('rb') as f:
        n,base=abe_sabitler(f.read(64));f.seek(0);entries={r['ad']:r for r in abe_kayitlar(f.read(base),n)}
        for name,rows in groups.items():
            b,h=member(f,entries[name]);assert sha(b)==m['selected_members'][name]['current_decoded_sha']
            for r in rows:
                q=int(r['native_record_offset']);raw=bytes.fromhex(r['native_record_hex']);assert b[q:q+28]==raw
                q=int(r['text_decoded_offset']);raw=bytes.fromhex(r['raw_nul_hex']);assert b[q:q+len(raw)]==raw
    print('DIL HATA0',m['stats'],'selected current native UI bytes exact; original raw source unavailable, historical non-English provenance and canonical EN only')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
