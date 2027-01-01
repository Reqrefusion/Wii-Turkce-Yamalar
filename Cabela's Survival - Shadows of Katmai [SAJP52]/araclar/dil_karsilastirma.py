"""Selective native Fun Labs ARC locale source audit: exact IDs and Lua assignments."""
from pathlib import Path
import argparse,csv,json,re,struct,zlib,hashlib,collections
from dogrula import ROOT,SOURCE,Source,footer,fst_size,FIELDS,SIG,SEC
PATCH=ROOT/"yama/riivolution"
C=ROOT/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';M=C/'dil_kaynaklari.json'
LANGS=('EN','FR','GER','IT','SP')
LANGRE=re.compile(r'_(EN|FR|GER|IT|SP)(\.(?:INC|DEF))$')
ASSIGN=re.compile(rb'^[ \t]*([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*"((?:\\.|[^"\\])*)"',re.M)
BRANCH=re.compile(rb'^[ \t]*(if\b[^\r\n]*?\bthen\b|elseif\b[^\r\n]*?\bthen\b|else\b|end\b)',re.M)
MARK=re.compile(rb'\{[^}]*\}|%(?:\d+\$)?[0-9.+-]*[a-zA-Z%]|\\[nrt"\\]|\r\n|[\r\n\t]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def markers(b,off):
    return j([{'byte_offset':m.start(),'absolute_member_offset':off+m.start(),'hex':m.group().hex()} for m in MARK.finditer(b)])
def parse(raw):
    rows=[];spans=[]
    for i,m in enumerate(FIELDS.finditer(raw)):
        start,end=m.span(2);v=m[2];spans.append((m.start(),m.end()))
        rows.append({'kind':'native_id','native_key':m[1].decode('ascii'),'branch':'','native_index':i,'byte_offset':start,'byte_length':end-start,
                     'raw_text_hex':v.hex(),'source':v.decode('cp1252'),'markers':markers(v,start)})
    branch=[]
    for i,m in enumerate(ASSIGN.finditer(raw)):
        if any(a<=m.start()<b for a,b in spans):continue
        start,end=m.span(2);v=m[2]
        # No positional alignment of branch-local repetitions. Record only actual lexical branch context.
        stack=[]
        for b in BRANCH.finditer(raw,0,m.start()):
            x=b[1].decode('ascii',errors='backslashreplace').strip()
            if x.startswith('if '):stack.append(x)
            elif x.startswith('elseif ') or x=='else':
                if stack:stack[-1]=x if x!='else' else 'else of '+stack[-1]
            elif x=='end' and stack:stack.pop()
        rows.append({'kind':'literal_assignment','native_key':m[1].decode('ascii'),'branch':j(stack),'native_index':i,'byte_offset':start,'byte_length':end-start,
                     'raw_text_hex':v.hex(),'source':v.decode('cp1252'),'markers':markers(v,start)})
    rows.sort(key=lambda r:r['byte_offset']);gaps=[];q=0
    for r in rows:
        p=r['byte_offset'];assert p>=q;gaps.append({'start':q,'end':p,'sha256':sha(raw[q:p])});q=p+r['byte_length']
    gaps.append({'start':q,'end':len(raw),'sha256':sha(raw[q:])})
    meta={'sha256':sha(raw),'size':len(raw),'records':len(rows),'source_wrapper_gaps':gaps}
    assert rebuild(rows,meta,raw)==raw
    return rows,meta
def rebuild(rows,m,original):
    out=bytearray();gaps=m['source_wrapper_gaps'];assert len(gaps)==len(rows)+1
    for r,g in zip(rows,gaps):
        b=original[g['start']:g['end']];assert len(out)==g['start'] and sha(b)==g['sha256'];out+=b
        v=bytes.fromhex(r['raw_text_hex']);assert len(out)==int(r['byte_offset']) and len(v)==int(r['byte_length']);out+=v
    g=gaps[-1];b=original[g['start']:g['end']];assert len(out)==g['start'] and sha(b)==g['sha256'];out+=b
    assert len(out)==m['size'] and sha(out)==m['sha256'];return bytes(out)
def collect():
    src=Source(SOURCE/'files/Data/DATA.arc');fst=(SOURCE/'sys/fst.bin').read_bytes();assert fst_size(fst,'/Data/DATA.arc')==src.size
    tail=(PATCH/'SAJP52/files/data_tail.bin').read_bytes();_,ne=footer(tail,src.start)
    canon=collections.defaultdict(dict);extra=collections.defaultdict(dict)
    for fn in ('texttable.csv','other.csv'):
        for r in read(C/fn):canon[r['member']][int(r['index'])]=r
    for r in read(C/'extra.csv'):extra[r['member']][int(r['offset'])]=r
    assert sum(map(len,canon.values()))+sum(map(len,extra.values()))==709
    names=sorted(k for k in src.entries if LANGRE.search(k));groups=collections.defaultdict(dict);physical=[];meta={'source_FST_sha':sha(fst),'source_ARC_size':src.size,'source_ARC_index_start':src.start,'files':{}}
    used=0
    for name in names:
        l=LANGRE.search(name)[1];family=LANGRE.sub(r'\2',name)
        source=src.read(name);rows,m=parse(source)
        enname=re.sub(r'\.(INC|DEF)$',r'_EN.\1',family);role='canonical_family' if enname in canon else 'independent_source_only_platform_or_credits'
        m.update({'native_member':name,'family':family,'locale':l,'role':role,'index_record_sha':sha(src.entries[name][-1])})
        meta['files'][name]=m
        # Only current canonical EN members get a patch-text crosscheck; other locales are original source.
        patchrows={}
        if name in canon:
            off,num,size,cs,flag,_=ne[name];a=off*SEC-src.start;raw=tail[a:a+cs];actual=zlib.decompress(raw) if flag else raw
            assert len(actual)==size
            target=collections.defaultdict(list)
            for r in rows:
                if r['kind']=='native_id':
                    cr=canon[name][r['native_index']];assert cr['key']==r['native_key'] and cr['EN']==r['source']
                    patchrows[r['byte_offset']]=cr['TR'];used+=1
                elif r['byte_offset'] in extra[name]:
                    cr=extra[name][r['byte_offset']];assert cr['EN']==r['source'];patchrows[r['byte_offset']]=cr['TR'];used+=1
            out=bytearray();q=0
            for r in rows:
                off=r['byte_offset'];out+=source[q:off]
                out+=patchrows[off].encode('cp1254') if off in patchrows else bytes.fromhex(r['raw_text_hex'])
                q=off+r['byte_length']
            out+=source[q:];assert out==actual
            m['patch_sha']=sha(actual)
        for r in rows:
            a={'member':name,'family':family,'locale':l,'role':role,**r,'TR_actual':patchrows.get(r['byte_offset'],'')}
            physical.append(a)
            # Literal assignments are independently identified by exact variable name and lexical branch context;
            # duplicate keys in a locale are retained in list form, never matched by occurrence index.
            key=(family,r['kind'],r['native_key'],r['branch'])
            groups[key].setdefault(l,[]).append(a)
    assert used==709
    available=collections.defaultdict(set)
    for m in meta['files'].values():available[m['family']].add(m['locale'])
    wide=[];duplicate=missing=sourceonly=0
    for (family,kind,key,branch),ls in sorted(groups.items()):
        miss=available[family]-set(ls);sourceonlyloc=[l for l in LANGS if l in ls and any(x['source'] for x in ls[l]) and not any(x['source'] for x in ls.get('EN',[]))]
        amb=[l for l,v in ls.items() if len(v)>1];duplicate+=sum(len(v)-1 for v in ls.values());missing+=len(miss);sourceonly+=len(sourceonlyloc)
        w={'family':family,'kind':kind,'native_key':key,'branch':branch,'ambiguous_duplicate_locales':j(amb),
           'missing_key_locales':j(sorted(miss)),'missing_bank_locales':j(sorted(set(LANGS)-available[family])),
           'source_only_nonempty_vs_EN':j(sourceonlyloc)}
        for l in LANGS:
            v=ls.get(l,[])
            w[l]=v[0]['source'] if len(v)==1 else '';w[l+'_duplicate_sources']=j([{'source':x['source'],'byte_offset':x['byte_offset']} for x in v]) if len(v)>1 else ''
            w[l+'_TR_actual']=v[0]['TR_actual'] if len(v)==1 else ''
        wide.append(w)
    meta['stats']={'native_source_members':len(names),'canonical_source_members':sum(m['role']=='canonical_family' for m in meta['files'].values()),
        'source_only_members':sum(m['role']!='canonical_family' for m in meta['files'].values()),'physical_records':len(physical),
        'native_id_records':sum(r['kind']=='native_id' for r in physical),'literal_assignment_records':sum(r['kind']=='literal_assignment' for r in physical),
        'family_key_branch_groups':len(wide),'duplicate_unaligned_occurrences':duplicate,'missing_keys_in_existing_bank':missing,'source_only_nonempty_vs_EN':sourceonly,
        'canonical_EN_patch_rows_verified':used,'marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical)}
    return wide,physical,meta
def write(p,r):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
def verify(w,r,m):
    for p,rows in ((W,w),(P,r)):
        assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(M.read_text(encoding='utf8'))==m
    groups=collections.defaultdict(list)
    for r in read(P):groups[r['member']].append(r)
    src=Source(SOURCE/'files/Data/DATA.arc')
    assert set(groups)<=set(m['files'])
    for name,mm in m['files'].items():
        original=src.read(name);assert rebuild(groups[name],mm,original)==original
    print('DIL HATA0',m['stats'],'all selected locale native text members exact; source code gaps verified locally, no media read')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,m=collect()
    if a.export:
        write(W,w);write(P,r);M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,m)
