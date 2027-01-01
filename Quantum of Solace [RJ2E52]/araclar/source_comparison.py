"""RJ2E52 native source-only FF localization audit, exact key identity and control bytes."""
from pathlib import Path
import csv,io,json,hashlib,struct,collections,re,argparse
import yama_uret as Y
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison'
TMP=Path.home()/'AppData/Local/Temp/opencode/wii/RJ2E52/locale-audit/DATA'
MARK=re.compile(rb'\^[0-9A-Za-z]|%[0-9.]*[A-Za-z]|\\[A-Za-z]')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvdata(rows,fields):
    s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode('utf8')
def fst_inventory(b):
    n=struct.unpack_from('>I',b,8)[0];stack=[(n,'')];out={};dirs=[]
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        x,o,z=struct.unpack_from('>III',b,i*12);p=12*n+(x&0xffffff);name=b[p:b.index(0,p)].decode('utf8');path=stack[-1][1]+'/'+name
        if x>>24:stack.append((z,path));dirs.append(path)
        else:out[path]=z
    return out,dirs
def asset_table(d):
    ns,sp,na,ap=struct.unpack_from('>4I',d);assert sp in (0,0xffffffff) and ap==0xffffffff
    p=16+4*ns
    pointers=struct.unpack_from('>'+'I'*ns,d,16);assert all(x in (0,0xffffffff) for x in pointers)
    for x in pointers:
        if x==0xffffffff:p=d.index(0,p)+1
    raw=d[p:p+8*na];rows=list(struct.iter_unpack('>II',raw));assert len(rows)==na and all(q==0xffffffff and t<0x400 for t,q in rows)
    return p,raw,[i for i,(t,q) in enumerate(rows) if t==0x17]
def relaxed(d,start):
    out=[];i=start-1
    while True:
        i=d.find(b'\xff'*4,i+1)
        if i<0 or i+8>len(d):break
        st=i-4
        if st<start:continue
        inline=d[st:i]==b'\xff'*4;p=i+4
        if inline:
            q=d.find(b'\0',p,p+8000)
            if q<0:continue
            text=d[p:q]
            if b'\xff'*4 in text:continue
            k0=q+1
        else:text=None;k0=p
        q2=d.find(b'\0',k0,k0+160)
        if q2<0:continue
        key=d[k0:q2]
        if not Y.KEYRE.fullmatch(key) or (inline and key==b'VERSION' and text==b'2300'):continue
        out.append((st,inline,text,key,d[st:st+4]))
    out.sort(key=lambda r:(r[0],not r[1]));res=[];end=-1
    for r in out:
        if r[0]<end:continue
        end=record_end(r);res.append(r)
    return res
def record_end(r):
    st,il,t,k,_=r;return st+8+(len(t)+1 if il else 0)+len(k)+1
def key_alignment(english,candidates):
    # Unique complete source key-order subsequence, irrespective of inline/reference state.
    expected=[r[3] for r in english];forward=[];at=0
    for k in expected:
        while at<len(candidates) and candidates[at][3]!=k:at+=1
        assert at<len(candidates);forward.append(at);at+=1
    back=[];at=len(candidates)-1
    for k in reversed(expected):
        while at>=0 and candidates[at][3]!=k:at-=1
        assert at>=0;back.append(at);at-=1
    assert forward==back[::-1]
    return [candidates[i] for i in forward],len(candidates)-len(forward)
def inventory():
    fst=(TMP/'sys/fst.bin').read_bytes();paths,dirs=fst_inventory(fst)
    locales={l:sorted(p for p in paths if p.startswith('/'+l+'/') and p.lower().endswith('.ff')) for l in ('english','french','german','italian','spanish')}
    assert len(locales['english'])==len(locales['french'])==24 and all(not locales[l] for l in ('german','italian','spanish'))
    assert [Path(p).name for p in locales['english']]==[Path(p).name for p in locales['french']]
    specs={r['KEY']:r['EN'] for r in csv.DictReader(Y.CSV.open(encoding='utf-8-sig',newline=''))};assert len(specs)==3190
    aligned=[];unaligned=[];banks={};seen=set()
    for name in sorted(Path(p).name for p in locales['english']):
        records={};datas={};slots={};info={}
        for l in ('english','french'):
            path=f'/{l}/{name}';p=Y.KAYNAK/path[1:] if l=='english' and name in Y.FF_DOSYALAR else TMP/'files'/path[1:]
            b=p.read_bytes();assert len(b)==paths[path];_,d,zoff=Y.ff_coz(b);o,t,ids=asset_table(d);datas[l]=d;slots[l]=ids
            info[l]={'disc_path':path,'source_size':len(b),'source_sha256':sha(b),'zone_sha256':sha(d),'zone_size':len(d),'asset_table_offset':o,'asset_table_sha256':sha(t),'native_localize_count':len(ids),'source_role':'canonical_bank' if name in Y.FF_DOSYALAR else 'source_only_bank'}
            if not ids:records[l]=[];continue
            c=relaxed(d,o+len(t))
            if l=='english':
                if name in Y.FF_DOSYALAR:
                    c0=Y._adaylar(d);assert len(c0)==len(ids);records[l]=c0
                else:
                    runs=[]
                    for r in c:
                        if not runs or r[0]!=record_end(runs[-1][-1]):runs.append([])
                        runs[-1].append(r)
                    match=[r for r in runs if len(r)==len(ids)];assert len(match)==1;records[l]=match[0]
                info[l]['excluded_heuristic_candidates']=len(c)-len(records[l])
            else:
                records[l],n=key_alignment(records['english'],c);assert len(records[l])==len(ids);info[l]['excluded_heuristic_candidates']=n
        assert [r[3] for r in records['english']]==[r[3] for r in records['french']]
        for i,er in enumerate(records['english']):
            key=er[3].decode('ascii');canonical=name in Y.FF_DOSYALAR and key in specs and er[1]
            if canonical:
                assert er[2]==specs[key].encode('latin1');seen.add(key)
            for l,locale in [('english','en'),('french','fr')]:
                r=records[l][i];st,inline,text,k,pre=r;assert k==er[3];d=datas[l];end=record_end(r)
                role='canonical_aligned' if canonical else 'source_only_reference' if name in Y.FF_DOSYALAR and not er[1] else 'source_only_bank'
                # Retain exact source value only when aligned to existing canonical material.
                # Unaligned source/mission material is proven by raw length/hash and control bytes, not newly assembled text.
                value=text.decode('latin1') if inline and canonical else ''
                rec={'locale':locale,'bank':name,'native_ordinal':i,'asset_table_localize_slot':slots[l][i],'native_key':key,'status':role,'representation':'inline' if inline else 'reference_only','zone_offset':st,'native_record_size':end-st,'native_record_sha256':sha(d[st:end]),'prefix_hex':pre.hex(),'source_value':value,'source_value_bytes':len(text) if inline else '', 'source_value_sha256':sha(text) if inline else '', 'control_bytes_json':json.dumps([f'{v:02x}' for v in text if v<32 or v==0x7f or v==0xff]) if inline else '[]','format_markers_json':json.dumps([v.decode('latin1') for v in MARK.findall(text)]) if inline else '[]'}
                (aligned if canonical else unaligned).append(rec)
        banks[name]=info
    assert seen==set(specs)
    aux=[];auxmeta={}
    cols=('ja','en','de','fr','es','it','nl','zh-Hans','en_duplicate_unlabelled','ko')
    for p in ('/hbm/home.csv','/hbm/home_nosave.csv','/hbm/config.txt'):
        b=(TMP/'files'/p[1:]).read_bytes();assert len(b)==paths[p];auxmeta[p]={'sha256':sha(b),'size':len(b)}
        if p.endswith('.txt'):auxmeta[p]['config_ascii']=b.decode('ascii');continue
        assert b[:2]==b'\xfe\xff'
        rs=list(csv.reader(io.StringIO(b[2:].decode('utf-16-be'),newline=''),delimiter='\t'));assert all(len(r)==10 and r[8]==r[1] for r in rs)
        for j,row in enumerate(rs):
            for k,v in enumerate(row):aux.append({'source_path':p,'native_row':j,'native_column':k,'source_locale':cols[k],'status':'source_only_auxiliary_not_main_ff','source_text':v,'source_sha256':sha(v.encode('utf-16-be')),'control_chars_json':json.dumps([f'U+{ord(c):04X}' for c in v if ord(c)<32 or ord(c)==127 or c in '①②③④'])})
    fields=tuple(aligned[0]);files={'native_aligned.csv':csvdata(aligned,fields),'native_unaligned.csv':csvdata(unaligned,fields),'home_source_only.csv':csvdata(aux,tuple(aux[0]))}
    meta={'title_id':'RJ2E52','region':'USA','source_fst_sha256':sha(fst),'main_native_locale_bank_counts':{l:len(v) for l,v in locales.items()},'empty_locale_directories':[l for l in ('german','italian','spanish') if '/'+l in dirs and not locales[l]],'banks':banks,'canonical_unique_keys':len(seen),'aligned_rows':len(aligned),'source_only_rows':len(unaligned),'source_only_roles':dict(collections.Counter(r['status'] for r in unaligned)),'home_source_only_fields':len(aux),'home_source_members':auxmeta,'file_sha256':{k:sha(v) for k,v in files.items()}}
    return files,meta
def check_archived():
    m=json.loads((D/'manifest.json').read_text(encoding='utf8'))
    assert all(sha((D/k).read_bytes())==v for k,v in m['file_sha256'].items())
    canon={r['KEY']:r['EN'] for r in csv.DictReader(Y.CSV.open(encoding='utf-8-sig',newline=''))};r=list(csv.DictReader((D/'native_aligned.csv').open(encoding='utf8',newline='')))
    assert len(r)==m['aligned_rows'] and {x['native_key'] for x in r if x['locale']=='en'}==set(canon)
    for x in r:
        if x['representation']=='inline':
            b=x['source_value'].encode('latin1');assert sha(b)==x['source_value_sha256'] and len(b)==int(x['source_value_bytes'])
        if x['locale']=='en':assert x['source_value']==canon[x['native_key']]
    print('ARCHIVED SOURCE COMPARISON HATA 0',m['canonical_unique_keys'],m['aligned_rows'],m['source_only_rows'])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');ap.add_argument('--source-check',action='store_true');a=ap.parse_args()
    if a.export or a.source_check:
        f,m=inventory()
        if a.export:
            assert not (D/'manifest.json').exists()
            for k,v in f.items():(D/k).write_bytes(v)
            (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        assert all((D/k).read_bytes()==v for k,v in f.items()) and json.loads((D/'manifest.json').read_text(encoding='utf8'))==m
        print('NATIVE SOURCE COMPARISON HATA 0', {k:v for k,v in m.items() if k not in ('banks','home_source_members','file_sha256')})
    check_archived()
if __name__=='__main__':main()
