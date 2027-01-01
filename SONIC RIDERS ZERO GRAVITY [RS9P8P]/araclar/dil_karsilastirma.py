"""RS9P8P source-language FONTSTLB inventory; writes only source sidecar CSVs."""
import argparse,csv,io,collections,hashlib,struct
from pathlib import Path
import yama_uret as y
import home_native as h
from riders_codec import walk,read,story
OUT=y.ROOT/'ceviri/kaynak_diller'
LANGS={'F':'FR','G':'DE','I':'IT','J':'JP','S':'ES','UK':'EN_UK'}
def sha(b):return hashlib.sha256(b).hexdigest()
def render(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=f.getvalue().encode('utf-8-sig')
    assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()} for r in rows]
    return b
def raw_rows(raw):
    a,g,b,end,mp,rows=story(raw)
    n=struct.unpack_from('>I',raw,b+16)[0];assert n==len(rows)
    offsets=struct.unpack_from('>'+str(n)+'I',raw,b+20)
    result=[]
    for i,o in enumerate(offsets):
        pos=b+o;words=[];controls=[];v=[]
        while True:
            x=struct.unpack_from('>I',raw,pos)[0];pos+=4;words.append(x)
            if x==0x1000000:break
            if x in mp:v.append(mp[x])
            elif x==0x1000002:v.append('\n');controls.append(x)
            else:v.append(f'[{x:08X}]');controls.append(x)
        assert (''.join(v),tuple(controls))==rows[i]
        bwords=struct.pack('>'+str(len(words))+'I',*words)
        assert bwords==raw[b+o:pos]
        if i+1<n:assert pos==b+offsets[i+1]
        result.append((''.join(v),tuple(controls),bwords.hex(),o))
    return result
def structural(r):return tuple(x for x in r[1] if x!=0x1000002)
def build():
    current=y.source_groups();tr=y.translation(current)
    master={}
    for pat in ('metin.csv','ek.csv','mission_yeni.csv'):
        for p in sorted((y.ROOT/'ceviri').glob(pat)):
            for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
                assert r['EN'] not in master;master[r['EN']]=f'{p.name}:{r["ID"]}'
    assert set(master)==set(tr) and len(master)==1705
    result=[];corpus=[];counts=collections.Counter();matched=collections.Counter();seen=set();source_paths=set()
    with y.SOURCE.open('rb') as f:
        inv=walk(f);assert len(inv)==1629;names={r[0]:r for r in inv}
        eb=[n for n in names if y.wanted(n) or n=='/FNTE1.P;1']
        assert len(eb)==25
        for n in eb:
            if n in ('/FNTEUK2.P;1','/FNTPECEUK.P;1'):continue
            raw=read(f,names[n]);er=raw_rows(raw);source_paths.add(n);e_sha=sha(raw)
            alts={}
            if n!='/FNTENM.P;1':
                if n.startswith('/E'):alts={l:n.replace('LE.;1','L'+l+'.;1') for l in 'FGIJS'}
                elif n.startswith('/FNTE'):alts={l:n.replace('/FNTE','/FNT'+l,1) for l in 'FGIJS'}
                elif n.startswith('/FNTPECE'):alts={l:n.replace('PECE','PEC'+l,1) for l in 'FGIJS'}
                else:alts={l:n.replace('_ME','_M'+l,1) for l in 'FGIJS'}
                if n=='/FNTE2.P;1':alts['UK']='/FNTEUK2.P;1'
                elif n=='/FNTPECE.P;1':alts['UK']='/FNTPECEUK.P;1'
            local={}
            for l,p in alts.items():
                z=read(f,names[p]);source_paths.add(p);rr=raw_rows(z);assert len(rr)==len(er)
                local[l]=(p,sha(z),rr)
                counts[l]+=len(rr)
            for i,ent in enumerate(er):
                text,ctrl,rawhex,offset=ent
                ref=master.get(text,'') if n!='/FNTE1.P;1' else ''
                if ref:seen.add(ref)
                row={'BANK_EN':n,'ROW':i,'EN_SHA256':e_sha,'EN_WORD_OFFSET':offset,'EN':text,'EN_CONTROL':'|'.join(f'{x:08X}' for x in ctrl),'EN_RAW_WORDS':rawhex,'EN_CANONICAL_REF':ref}
                present=['EN']
                for l,col in LANGS.items():
                    status='MISSING_BANK';t='';controls='';raw_q='';p='';hh='';o='';ref=''
                    if l in local:
                        p,hh,rr=local[l];rt,rc,rq,ro=rr[i];raw_q=rq;o=ro;controls='|'.join(f'{x:08X}' for x in rc)
                        if structural(rr[i])!=structural(ent):
                            status='UNALIGNED'
                            corpus.append(dict(BANK=p,LANG=col,ROW=i,SOURCE_SHA256=hh,WORD_OFFSET=ro,TEXT=rt,CONTROL=controls,RAW_WORDS=rq,REASON='NON_LINEBREAK_CONTROL_TRACE'))
                        else:
                            t=rt;status='EMPTY' if not t else 'TEXT';present.append(col);matched[l]+=1
                            if l=='UK':ref=master[t];seen.add(ref)
                    row[col]=t;row[col+'_BANK']=p;row[col+'_SHA256']=hh;row[col+'_WORD_OFFSET']=o;row[col+'_CONTROL']=controls;row[col+'_RAW_WORDS']=raw_q;row[col+'_STATE']=status
                    if l=='UK':row[col+'_CANONICAL_REF']=ref
                row['PRESENT']='|'.join(present);result.append(row)
        assert len(source_paths)==135 and len(result)==2069
        assert counts==collections.Counter({'F':2068,'G':2068,'I':2068,'J':2068,'S':2068,'UK':146})
        assert matched==collections.Counter({'F':2061,'G':2061,'I':2062,'J':2065,'S':2062,'UK':146})
        assert len(corpus)==29 and sum(counts.values())==sum(matched.values())+len(corpus)
        assert seen==set(master.values())
        # Existing HOME source prefix only (before audio U8). The native seven
        # language columns share actual physical row and field identities.
        p=names[h.DATA];f.seek(p[1]);prefix=f.read(2720);assert h.sha(prefix)==h.DATA_SHA
        raw=prefix[160:].rstrip(b'\0');assert raw[:2]==b'\xfe\xff'
        text=raw[2:].decode('utf-16-be');assert b'\xfe\xff'+text.encode('utf-16-be')==raw
        home=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'));canon=h.home_rows(y.ROOT)
        assert len(home)==len(canon)==4
        homes=[]
        for i,values in enumerate(home):
            assert len(values)==7 and canon[i]['EN']==values[1] and canon[i]['source_sha256']==sha(raw)
            row={'BANK':h.DATA,'MEMBER':0,'ROW':i,'SOURCE_SHA256':sha(raw)}
            row.update(dict(zip(('JP','EN','DE','FR','ES','IT','NL'),values)));homes.append(row)
    print('HATA 0: native banks',len(source_paths),'EN rows',len(result),'matched locale values',sum(matched.values()),'unaligned',len(corpus),'HOME',len(homes),'canonical',len(master))
    print('COUNTS',dict(counts),'MATCHED',dict(matched))
    return {'dil_karsilastirma.csv':render(result),'dil_kaynak_corpus.csv':render(corpus),'dil_home.csv':render(homes)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');a=ap.parse_args()
    files=build()
    if a.write:OUT.mkdir(exist_ok=True)
    for fn,b in files.items():
        p=OUT/fn
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
if __name__=='__main__':main()

