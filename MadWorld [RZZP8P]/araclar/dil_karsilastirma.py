"""RZZP8P native source locale archive, exact MSD words and proven visible glyph shapes.
No original/prior translation/patch is changed; --write writes source CSVs only.
"""
import argparse,csv,io,collections,struct,hashlib,json
from pathlib import Path
import madworld_codec as m
from native_patch import read_csv
OUT=m.ROOT/'ceviri'
LOC=m.SOURCE.parent/'locale_source'
LANGS={'fr':'FR','it':'IT','sp':'ES','base':'BASE_UNLABELLED'}
def sha(b):return hashlib.sha256(b).hexdigest()
def raw_words(q):return struct.pack('>'+str(len(q))+'H',*q).hex()
def records(d):
    r=m.msd(d);n=len(r);offset=8+12*n;head=bytearray(struct.pack('>I',n)+d[4:8]);tail=bytearray()
    for key,q in r:
        text=bytes.fromhex(raw_words(q));head+=struct.pack('>3I',key,offset,len(text));tail+=text;offset+=len(text)
    b=head+tail;assert b+d[len(b):]==d and not any(d[len(b):])
    return r
def signature(c,metric,style):
    i,im,_=c;box=im.getbbox()
    z=im.crop(box) if box else im
    return (style,z.size,bytes(1 if v else 0 for v in z.tobytes()),metric[1:])
def sig_hash(s):
    style,size,pix,metric=s
    return sha(repr((style,size,metric)).encode('ascii')+pix)
def get_locale(loc,ms,mt,parts,l,fs):
    rels=[p.relative_to(m.SOURCE).as_posix().replace('_us.',f'_{l}.' if l!='base' else '.') for p in (ms,mt)]
    if not all(p in fs for p in rels):return None
    msp,mtp=(loc/p for p in rels);raw=msp.read_bytes()
    if parts is None:return rels,raw,mtp.read_bytes()
    pp={t:raw[a:z] for t,a,z in m.idpac(raw)}
    assert b'MSD\0' in pp and b'MTD\0' in pp
    return rels,pp[b'MSD\0'],pp[b'MTD\0']
def render(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=f.getvalue().encode('utf-8-sig')
    assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()} for r in rows]
    return b
def build(loc):
    fs={l.strip().removeprefix('./') for l in (m.ROOT.parent/'raporlar/dosya-listeleri/RZZP8P.txt').read_text(encoding='utf-8-sig').splitlines()}
    packs=[x for x in m.packs() if x[0] in m.MAPS];assert len(packs)==22
    master={(r['pack'],int(r['row'])):r for r in read_csv()};assert len(master)==697
    known=collections.defaultdict(lambda:collections.defaultdict(list))
    for n,ms,mt,db,fb,parts in packs:
        r,met,_,crop,_=m.mtd(fb);bold=m.styles(met)
        assert len(r)==len(m.MAPS[n])
        for c,ch in zip(crop,m.MAPS[n]):
            if ch=='?':continue # existing codebook contains some ambiguous placeholders
            s=signature(c,met[c[0]],int(c[0]>=bold))
            known[s][ch].append((n,c[0],sha(fb)))
    compare=[];corpus=[];glyphs=[];counts=collections.Counter();seen=set();want=set();masterseen=set()
    def analyze(n,l,rels,d,f):
        r,met,_,crop,_=m.mtd(f);bold=m.styles(met);maps={};h=sha(f)
        for c in crop:
            i=c[0];st=int(i>=bold);s=signature(c,met[i],st);cand=known.get(s,{})
            char='';evidence=''
            if len(cand)==1:
                char=next(iter(cand));evidence=json.dumps(cand[char],separators=(',',':'));maps[i]=char
            glyphs.append({'PACK':n,'LOCALE':LANGS[l],'MTD_FILE':rels[1],'MTD_SHA256':h,'GLYPH_ID':i,'STYLE':st,'NATIVE_METRIC':json.dumps(met[i][1:]),'INK_MASK_SHA256':sig_hash(s),'CHAR':char,'EN_CANDIDATES':evidence,'STATE':'UNIQUE_VISIBLE_SHAPE' if char else 'RAW_ONLY'})
        counts[(l,'mapped_glyph')]+=len(maps);counts[(l,'glyph')]+=len(r)
        data=[]
        for j,(k,q) in enumerate(records(d)):
            used={v-0x1000 for v in q if 0x1000<=v<0x1000+len(r)}
            un=sorted(used-maps.keys())
            state='RAW_ONLY' if un else 'CONTROL_ONLY' if not used else 'VISIBLE_SHAPE'
            # Font shapes establish visible glyphs, not a guessed Unicode encoding;
            # raw word sequence remains authoritative even for fully readable records.
            t='' if un else m.decode(q,[maps.get(i,'') for i in range(len(r))],bold)
            assert tuple(struct.unpack('>'+str(len(q))+'H',bytes.fromhex(raw_words(q))))==q
            data.append(dict(PACK=n,LOCALE=LANGS[l],MSD_FILE=rels[0],MTD_FILE=rels[1],MSD_SHA256=sha(d),MTD_SHA256=h,ROW=j,KEY=k,RAW_WORDS=raw_words(q),GLYPH_COUNT=len(r),UNMAPPED_GLYPHS='|'.join(str(i) for i in un),TEXT=t,STATE=state))
            counts[(l,'records')]+=1;counts[(l,state)]+=1
        return data
    for n,ms,mt,db,fb,parts in packs:
        en=records(db);local={}
        for l in LANGS:
            q=get_locale(loc,ms,mt,parts,l,fs)
            if q is None:assert l=='base';continue
            rels,d,f=q;want.update(rels)
            rr=analyze(n,l,rels,d,f)
            if l=='base':
                # FST does not label these files by language; never substitute them for JP.
                for rec in rr:
                    rec['REASON']='UNLABELLED_BASE';corpus.append(rec)
                continue
            assert len(rr)==len(en) and [v['KEY'] for v in rr]==[key for key,_ in en]
            local[l]=rr
        for j,(key,q) in enumerate(en):
            k=(n,j);canonical=master.get(k);en_text=canonical['EN'] if canonical else ''
            if canonical:
                assert int(canonical['key'])==key;masterseen.add(k)
            row={'PACK':n,'EN_MSD_FILE':ms.relative_to(m.SOURCE).as_posix(),'ROW':j,'KEY':key,'EN_CANONICAL_ID':canonical['id'] if canonical else '','EN_TEXT':en_text,'EN_RAW_WORDS':raw_words(q),'EN_MSD_SHA256':sha(db),'EN_MTD_SHA256':sha(fb),'PRESENT':'FR|IT|ES'}
            for l in ('fr','it','sp'):
                rec=local[l][j];ident=(rec['MSD_FILE'],j);assert ident not in seen;seen.add(ident)
                pref=LANGS[l]
                for f in ('MSD_FILE','MTD_FILE','MSD_SHA256','MTD_SHA256','RAW_WORDS','GLYPH_COUNT','UNMAPPED_GLYPHS','STATE','TEXT'):row[pref+'_'+f]=rec[f]
                if rec['STATE']=='RAW_ONLY':
                    rec['REASON']='UNMAPPED_NATIVE_GLYPH';corpus.append(rec)
            compare.append(row)
    assert masterseen==set(master) and len(compare)==814 and len(seen)==2442
    assert want=={p.relative_to(loc).as_posix() for p in (loc/'files').rglob('*') if p.is_file()} and len(want)==104
    assert {l:counts[(l,'records')] for l in LANGS}=={'fr':814,'it':814,'sp':814,'base':753}
    assert len(corpus)==753+sum(counts[(l,'RAW_ONLY')] for l in ('fr','it','sp'))
    print('SOURCE_ROWS',len(compare),'RAW_CORPUS',len(corpus),'GLYPH_ROWS',len(glyphs),flush=True)
    print('COUNTS',dict(counts),flush=True)
    return {'dil_karsilastirma.csv':render(compare),'dil_kaynak_corpus.csv':render(corpus),'dil_glif_esleme.csv':render(glyphs)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--locale-source',type=Path,default=LOC);ap.add_argument('--write',action='store_true');a=ap.parse_args()
    for fn,b in build(a.locale_source).items():
        p=OUT/fn
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
    print('HATA 0: exact FST source identities, native MSD raw words and shape evidence; missing source text not inferred')
if __name__=='__main__':main()

