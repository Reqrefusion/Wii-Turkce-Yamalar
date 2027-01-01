"""Read-only locale BMG audit; native MID1 IDs, exact physical bytes and independent language records."""
from pathlib import Path
import argparse,csv,json,struct
from collections import defaultdict,Counter
from dogrula import ROOT,SRC,OUT,LOCS,REL,FST_SHA,SOURCE_SHA,sha,fpaths,yaz,node_paths,bmg
C=ROOT/'ceviri'
WIDE=C/'dil_karsilastirma.csv'
PHYS=C/'dil_karsilastirma_fiziksel.csv'
MAN=C/'dil_kaynaklari.json'
def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def section(b):
    q=32;d={}
    for tag in (b'INF1',b'DAT1',b'MID1'):
        assert b[q:q+4]==tag
        n=struct.unpack_from('>I',b,q+4)[0];assert n%32==0 and n>=8
        d[tag]=b[q:q+n];q+=n
    assert q==len(b);return d
def parse(b):
    msg,esc,masked,mid,hdr,offs=bmg(b);ss=section(b);inf,dat,mid=(ss[k] for k in (b'INF1',b'DAT1',b'MID1'))
    count=len(msg);assert struct.unpack_from('>H',mid,8)[0]==count
    ids=struct.unpack_from('>'+str(count)+'I',mid,16);assert len(set(ids))==count
    pool=dat[8:];covered=bytearray(len(pool));rows=[]
    for idx,(m,e,off,midid) in enumerate(zip(msg,esc,offs,ids)):
        q=off;parts=[];ctrl=[];n=0
        while True:
            token=pool[q:q+2];assert len(token)==2
            if token==b'\0\0':q+=2;break
            if token==b'\0\x1a':
                z=pool[q+2];v=pool[q:q+z];assert v==e[n];parts.append('[['+str(n)+']]')
                ctrl.append({'byte_offset':q-off,'pool_offset':q,'hex':v.hex(),'length':z});q+=z;n+=1
            else:parts.append(token.decode('utf-16-be'));q+=2
        assert ''.join(parts)==m and n==len(e)
        raw=pool[off:q]
        for x in range(off,q):covered[x]=1
        rows.append({'index':idx,'mid_id':midid,'mid_hex':f'{midid:08X}','source_pool_offset':off,'raw_length':len(raw),'raw_utf16be_hex':raw.hex(),
                    'inf_entry_hex':inf[16+idx*12:28+idx*12].hex(),'source':m,'control_markers':j(ctrl),'blank':int(not m)})
    gaps=[];q=0
    while q<len(pool):
        if covered[q]:q+=1;continue
        q0=q
        while q<len(pool) and not covered[q]:q+=1
        gaps.append({'offset':q0,'hex':pool[q0:q].hex()})
    meta={'sha256':sha(b),'size':len(b),'rows':count,'header_hex':b[:32].hex(),'inf_header_hex':inf[:16].hex(),'inf_tail_hex':inf[16+12*count:].hex(),
          'dat_header_hex':dat[:8].hex(),'dat_pool_len':len(pool),'dat_gaps':gaps,'mid_header_hex':mid[:16].hex(),'mid_tail_hex':mid[16+4*count:].hex()}
    assert rebuild(rows,meta)==b
    return rows,meta
def rebuild(rows,m):
    pool=bytearray(m['dat_pool_len']);filled=bytearray(len(pool))
    def put(o,b):
        assert 0<=o<=o+len(b)<=len(pool)
        for i,v in enumerate(b,o):
            if filled[i]:assert pool[i]==v
            else:pool[i]=v;filled[i]=1
    for r in rows:
        raw=bytes.fromhex(r['raw_utf16be_hex']);assert len(raw)==int(r['raw_length']);put(int(r['source_pool_offset']),raw)
    for g in m['dat_gaps']:put(g['offset'],bytes.fromhex(g['hex']))
    assert all(filled)
    inf=bytes.fromhex(m['inf_header_hex'])+b''.join(bytes.fromhex(r['inf_entry_hex']) for r in rows)+bytes.fromhex(m['inf_tail_hex'])
    dat=bytes.fromhex(m['dat_header_hex'])+pool
    mid=bytes.fromhex(m['mid_header_hex'])+b''.join(struct.pack('>I',int(r['mid_id'])) for r in rows)+bytes.fromhex(m['mid_tail_hex'])
    return bytes.fromhex(m['header_hex'])+inf+dat+mid
def collect():
    fs=(SRC/'sys/fst.bin').read_bytes();assert sha(fs)==FST_SHA
    paths=fpaths(fs)
    canon={r['anahtar']:r for r in csv.DictReader((C/'msbt/RSPP01.csv').open(encoding='utf-8-sig',newline=''))}
    overrides={(r['locale'],r['anahtar']):r for r in csv.DictReader((C/'msbt/locale_overrides.csv').open(encoding='utf-8-sig',newline=''))}
    physical=[];meta={'fst_sha':sha(fs),'archives':{},'banks':{}};banks=defaultdict(dict)
    enidx={};seen=set()
    for l in LOCS:
        arc=(SRC/'files'/l/REL).read_bytes();arcpath=f'/{l}/{REL}';assert sha(arc)==SOURCE_SHA[l] and len(arc)==paths[arcpath]
        patch=(OUT/'RSPP01/files'/l/REL).read_bytes();a=node_paths(yaz(arc));ap=node_paths(yaz(patch));assert a.keys()==ap.keys()
        meta['archives'][l]={'disc':arcpath,'source_sha':sha(arc),'source_size':len(arc),'patch_sha':sha(patch),'patch_size':len(patch)}
        textpaths=[p for p,b in a.items() if b is not None and b.startswith(b'MESGbmg1')]
        assert set(textpaths)=={'/common_message.bmg','/sports_message.bmg'}
        for p in textpaths:
            rr,m=parse(a[p]);out,om=parse(ap[p]);outmap={r['mid_id']:r for r in out};assert len(rr)==len(out)
            key=l+':'+p;meta['banks'][key]={**m,'locale':l,'archive':arcpath,'member':p,'patch_sha':om['sha256']}
            for r in rr:
                native=(p,r['mid_id']);pr=outmap[r['mid_id']]
                assert pr['index']==r['index']
                assert bytes.fromhex(r['inf_entry_hex'])[4:]==bytes.fromhex(pr['inf_entry_hex'])[4:]
                assert [x['hex'] for x in json.loads(r['control_markers'])]==[x['hex'] for x in json.loads(pr['control_markers'])]
                if l=='EN':
                    k=p.split('/')[-1].split('_')[0]+'_'+str(r['index']);enidx[native]=k;assert canon[k]['EN']==r['source']
                k=enidx.get(native,'');v=overrides.get((l,k));t=pr['source']
                if k:
                    assert t==(v['TR'] if v else canon[k]['TR'])
                    if v:assert v['SRC']==r['source'];seen.add((l,k))
                physical.append({'locale':l,'archive':arcpath,'member':p,'canonical_key':k,**r,'TR_actual':t,'override':int(v is not None)})
                assert l not in banks[native];banks[native][l]=physical[-1]
    assert seen==set(overrides)
    wide=[]
    for (p,mid),m in sorted(banks.items()):
        e=enidx.get((p,mid),'')
        row={'member':p,'mid_id':mid,'mid_hex':f'{mid:08X}','canonical_key':e,'locale_status':j({l:'present' if l in m else 'missing' for l in LOCS}),
             'source_nonempty_locales':j([l for l in LOCS if l in m and m[l]['source']]),'source_only_vs_EN':j([l for l in LOCS if l in m and m[l]['source'] and not m.get('EN',{}).get('source')])}
        for l in LOCS:row[l]=m[l]['source'] if l in m else '';row[l+'_TR']=m[l]['TR_actual'] if l in m else ''
        wide.append(row)
    stats={'physical_rows':len(physical),'native_unique_ids':len(wide),'banks':len(meta['banks']),'archives':len(meta['archives']),
           'source_blank':sum(r['blank'] for r in physical),'source_nonempty':sum(not r['blank'] for r in physical),
           'source_controls':sum(len(json.loads(r['control_markers'])) for r in physical),'source_only_nonempty_vs_EN':sum(len(json.loads(r['source_only_vs_EN'])) for r in wide),
           'missing_locale_records':sum(len(LOCS)-len(x) for x in banks.values()),'locale_overrides':len(seen)}
    meta['stats']=stats
    return wide,physical,meta
def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(wide,physical,meta):
    for path,rows in ((WIDE,wide),(PHYS,physical)):
        with path.open(encoding='utf-8-sig',newline='') as fp:got=list(csv.DictReader(fp))
        assert got==[{k:str(v) for k,v in r.items()} for r in rows]
    stored=json.loads(MAN.read_text(encoding='utf8'));assert stored==meta
    with PHYS.open(encoding='utf-8-sig',newline='') as fp:
        grouped=defaultdict(list)
        for r in csv.DictReader(fp):grouped[r['locale']+':'+r['member']].append(r)
    assert set(grouped)==set(stored['banks'])
    for k,rows in grouped.items():
        m=stored['banks'][k];b=rebuild(rows,m);assert len(b)==m['size'] and sha(b)==m['sha256']
    print('DIL HATA0',meta['stats'],'all physical BMG bytes rebuilt exactly; native IDs, locale source/control markers preserved')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args()
    assert args.export or args.check
    w,r,m=collect()
    if args.export:
        write_csv(WIDE,w);write_csv(PHYS,r);MAN.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if args.check:verify(w,r,m)
