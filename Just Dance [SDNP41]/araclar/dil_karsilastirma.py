"""Native TextPackages source comparison; only the selected BIG member is read."""
from pathlib import Path
import argparse,csv,json,struct,hashlib,re
from collections import defaultdict
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SDNP41/kaynak'
BF=SOURCE/'files/WD_bin_wii.bf';DST=ROOT/'yama/riivolution/SDNP41/files/WD_bin_wii.bf'
C=ROOT/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';M=C/'dil_kaynaklari.json'
LABELS=('KEY','EN_C1','FR_C2','ES_C3','IT_C4','DE_C5','EN_C6','UNASSIGNED_C7','EN_C8','UNASSIGNED_C9')
MARK=re.compile(r'<[^>]+>|\[[^]]+\]|%(?:\d+|[-+0# .\d]*[sdifuxXc%])|\\[nrt]|\r\n|[\x01-\x1f\x7f-\x9f\u200b\ue000-\uf8ff]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def selected(path):
    # The source BIG is read only at header/TOC offsets and TextPackages payload; no audio/video members.
    with path.open('rb') as f:
        h=f.read(40112+124*24);assert h[:4]==b'BIG\0' and struct.unpack_from('<I',h,8)[0]==24
        offsets=[struct.unpack_from('<I',h,112+8*i)[0] for i in range(24)]+[path.stat().st_size]
        assert offsets[0]==0x107b31 and all(a<b for a,b in zip(offsets,offsets[1:]))
        matches=[]
        for i in range(24):
            o=40112+124*i;n=h[o+20:o+84].split(b'\0')[0].decode('ascii')
            if n=='TextPackages.bin':matches.append((i,o))
        assert len(matches)==1 and matches[0][0]==3
        i,o=matches[0];a,z=offsets[i:i+2];f.seek(a);data=f.read(z-a);assert len(data)==z-a and data[:4]==h[o:o+4]
        return data,{'BIG_size':path.stat().st_size,'member_index':i,'member_name':'TextPackages.bin','member_offset':a,'member_length':z-a,'member_sha':sha(data),'TOC_record_hex':h[o:o+124].hex()}
def parse(b):
    assert struct.unpack_from('<III',b,0)==(len(b)-8,9,215)
    p=12;rows=[]
    for i in range(215):
        row=[]
        for c in range(10):
            start=p;n=struct.unpack_from('<H',b,p)[0];assert n>=2 and n%2==0
            raw=b[p+2:p+2+n];assert len(raw)==n and raw[-2:]==b'\0\0';p+=2+n
            s=raw.decode('utf-16-le');t=s.rstrip('\0');nulls=len(s)-len(t);assert nulls>=1
            marks=[]
            for m in MARK.finditer(t):
                off=len(t[:m.start()].encode('utf-16-le'));v=m.group().encode('utf-16-le')
                marks.append({'byte_offset':off,'absolute_member_offset':start+2+off,'hex':v.hex()})
            row.append({'record_index':i,'native_field_index':c,'label':LABELS[c],'field_byte_offset':start,'payload_byte_length':n,
                        'raw_length_prefixed_hex':b[start:p].hex(),'payload_sha':sha(raw),'source':t,'trailing_nul_units':nulls,'markers':j(marks)})
        key=row[0]['source'];assert key
        for r in row:r['ID']=key
        rows.extend(row)
    assert b[p:]==b'\0'*4
    m={'header_hex':b[:12].hex(),'tail_hex':b[p:].hex(),'size':len(b),'sha':sha(b),'records':215,'fields_per_record':10}
    assert rebuild(rows,m)==b
    return rows,m
def rebuild(rows,m):
    out=bytearray(bytes.fromhex(m['header_hex']))
    for i,r in enumerate(rows):
        assert int(r['record_index'])==i//10 and int(r['native_field_index'])==i%10 and int(r['field_byte_offset'])==len(out)
        raw=bytes.fromhex(r['raw_length_prefixed_hex']);assert int.from_bytes(raw[:2],'little')==int(r['payload_byte_length'])==len(raw)-2
        assert sha(raw[2:])==r['payload_sha'];out+=raw
    out+=bytes.fromhex(m['tail_hex']);assert len(out)==m['size'] and sha(out)==m['sha']
    return bytes(out)
def collect():
    old,om=selected(BF);new,nm=selected(DST);a,am=parse(old);b,bm=parse(new);assert len(a)==len(b)==2150
    fst=(SOURCE/'sys/fst.bin').read_bytes();count=struct.unpack_from('>I',fst,8)[0];names=12*count;stack=[(count,'')];files={}
    for i in range(1,count):
        while i>=stack[-1][0]:stack.pop()
        t,o,z=struct.unpack_from('>III',fst,i*12);q=names+(t&0xffffff);name=fst[q:fst.index(0,q)].decode('utf8');path=stack[-1][1]+'/'+name
        if t>>24:stack.append((z,path))
        else:files[path]=z
    assert files['/WD_bin_wii.bf']==om['BIG_size']
    can=read(C/'ana_metin.csv');assert len(can)==215
    wide=[];physical=[];witness={};same=[0]*10;blank=[0]*10
    for i,r in enumerate(can):
        source=a[i*10:(i+1)*10];actual=b[i*10:(i+1)*10]
        assert r['ID']==source[0]['source'] and int(r['index'])==i and r['EN']==source[1]['source'] and r['TR']==actual[1]['source']
        assert r['english_sha256']==source[1]['payload_sha'] and int(r['nulls'])==source[1]['trailing_nul_units']==actual[1]['trailing_nul_units']
        w={'record_index':i,'ID':r['ID'],'canonical_TR':r['TR']}
        for c,(x,y) in enumerate(zip(source,actual)):
            if c!=1:assert x['raw_length_prefixed_hex']==y['raw_length_prefixed_hex']
            if c in (7,9):assert x['source']==' '
            same[c]+=x['raw_length_prefixed_hex']==source[1]['raw_length_prefixed_hex'];blank[c]+=not x['source'].strip()
            physical.append({**x,'role':'native_key' if c==0 else 'unassigned_space_placeholder' if c in (7,9) else 'source_text_column','TR_actual':y['source']})
            if c:w[LABELS[c]]=x['source'];w[LABELS[c]+'_markers']=x['markers']
        if r['ID'] in ('ID_yes','ID_back','ID_no','ID_help','ID_main_06'):
            witness[r['ID']]={LABELS[c]:source[c]['source'] for c in range(1,10)}
        wide.append(w)
    assert len({r['ID'] for r in wide})==215
    assert witness['ID_yes']==dict(zip(LABELS[1:],('Yes','Oui','S\u00ed','S\u00ec','Ja','Yes',' ','Yes',' ')))
    meta={'fst_sha':sha(fst),'source':{**om,**am,'disc_path':'/WD_bin_wii.bf'},'patch':{**nm,**bm},'language_witnesses':witness,
          'native_column_id_status':'No explicit locale numeric IDs in TextPackages: use actual field ordinal only',
          'columns':[{'index':c,'label':LABELS[c],'same_raw_as_english':same[c],'blank_or_whitespace':blank[c]} for c in range(10)],
          'stats':{'native_keys':len(wide),'physical_fields':len(physical),'source_text_slots':215*9,'populated_language_variant_columns':7,'unassigned_space_columns':2,
          'unassigned_space_cells':430,'marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical),'english_changes':sum(a[10*i+1]['raw_length_prefixed_hex']!=b[10*i+1]['raw_length_prefixed_hex'] for i in range(215))}}
    return wide,physical,meta
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(M.read_text(encoding='utf8'))==m
    source,_=selected(BF);assert rebuild(read(P),m['source'])==source
    print('DIL HATA0',m['stats'],'native TextPackages entire member byte exact; only text member read')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
