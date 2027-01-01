"""RSBP01 native source language sidecar. Default verifies; --write writes only sidecar."""
import argparse,csv,io,json,struct,collections,hashlib
from pathlib import Path
import yama_uret as y
import native_arc as a
OUT=y.OYUN/'ceviri/dil_karsilastirma.csv'
LOCALE=y.KAYNAK.parent.parent/'locale_source/DATA/files'
COLS=('EN','FR','DE','IT','ES','NL','JP')
def fst(base):
    b=(base.parent/'sys/fst.bin').read_bytes();n=int.from_bytes(b[8:12],'big');stack=[];files={}
    for i in range(1,n):
        t,o,z=struct.unpack_from('>III',b,i*12)
        while stack and i>=stack[-1][0]:stack.pop()
        name=b[n*12+(t&0xffffff):].split(b'\0',1)[0].decode('ascii')
        p='/'.join([s[1] for s in stack]+[name])
        if t>>24:stack.append((z,name))
        else:files[p]=z
    return files
def unpack(path,rel,fs):
    b=path.read_bytes();assert len(b)==fs[rel],rel;return b
def leaves(b,key=(),hdr=()):
    if b[:4]!=b'ARC\0':yield key,(hdr,b);return
    _,m=a.parse_arc(b)
    for i,(h,v,_) in enumerate(m):yield from leaves(v,key+(i,),hdr+(h[:4]+h[8:],))
def bank(b):
    rr=y.msbin_oku(b);assert y.msbin_yaz(rr)==b
    tt=[y.disp(r) for r in rr];assert all(y.enc(t)==r for t,r in zip(tt,rr))
    return tt
def build(loc):
    source=y.KAYNAK;fs=fst(source); master=list(csv.DictReader((y.OYUN/'ceviri/mensajes.csv').open(encoding='utf-8-sig',newline='')))
    by=collections.defaultdict(dict)
    for r in master:by[r['Dosya']][int(r['Sira'])]=r['EN']
    e=a.extra_rows(); inv=json.loads(a.MAP.read_text(encoding='utf-8'))
    result=[];count=collections.Counter()
    def add(kind,rel,member,sha,key,i,d):
        row={'KIND':kind,'FST_EN':'/files/'+rel,'MEMBER':member,'EN_SHA256':sha,'CANONICAL_KEY':key,'IDX':i,'PRESENT':'|'.join(l for l in COLS if l in d)}
        for l in COLS:
            row[l]=d.get(l,'')
            if l in d:count[(kind,l)]+=1
        result.append(row)
    for fn,canonical in sorted(by.items()):
        rel='menu/msg/'+fn;raw=unpack(source/rel,rel,fs);en=bank(raw)
        assert dict(enumerate(en))==canonical
        if fn=='snd_title_en.msbin':continue
        data={'EN':en}
        for l in COLS[1:]:
            alt=rel.replace('_en.',f'_{l.lower()}.')
            if alt in fs:data[l]=bank(unpack(source/alt,alt,fs));assert len(data[l])==len(en)
        for i in range(len(en)):add('MSBIN',rel,'',a.sha(raw),fn,i,{l:t[i] for l,t in data.items()})
    all_extra=set();arc_count=0;failed=[]
    wanted=set()
    for x in inv['archives']:
        selected=[q for q in x['banks'] if q['sha256'] in e or (q['standalone'] and q['standalone']!='snd_title_en.msbin')]
        if not selected:continue
        rel=x['file'];raw=unpack(source/rel,rel,fs);assert a.sha(raw)==x['sha256']
        en=dict(leaves(a.dec(raw)));other={}
        for l in COLS[1:]:
            alt=rel.replace('_en.',f'_{l.lower()}.')
            if alt in fs:
                wanted.add(alt)
                other[l]=dict(leaves(a.dec(unpack(loc/alt,alt,fs))))
        arc_count+=1
        for q in selected:
            member=tuple(q['path']);hdr,b=en[member];assert a.sha(b)==q['sha256'];tt=bank(b);assert len(tt)==q['rows']
            if q['sha256'] in e:
                canonical={i:r['EN'] for i,r in e[q['sha256']].items()};key=q['sha256'];all_extra.add(key)
            else:key=q['standalone'];canonical=by[key]
            assert dict(enumerate(tt))==canonical
            data={'EN':tt}
            for l,lookup in other.items():
                if member not in lookup:failed.append((rel,l,member,'missing'));continue
                oh,v=lookup[member]
                if oh!=hdr or a.ms_count(v)!=len(tt):failed.append((rel,l,member,'identity/count'));continue
                data[l]=bank(v)
            for i in range(len(tt)):add('ARC_EXTRA' if q['sha256'] in e else 'ARC_COPY',rel,':'.join(map(str,member)),q['sha256'],key,i,{l:t[i] for l,t in data.items()})
        print(rel,'ok',flush=True)
    got={p.relative_to(loc).as_posix() for p in loc.rglob('*.pac')}
    assert wanted==got,(len(wanted),len(got),wanted-got,got-wanted)
    assert all_extra==set(e) and not failed,failed
    # HOME native table contains seven original language columns in the same source member.
    rel='system/homebutton/home_eng.pac';p=source/rel
    if not p.exists():p=source.parent.parent/'home_audit/files'/rel
    raw=unpack(p,rel,fs);member=dict(a.leaves(a.dec(raw)))[(2,)];assert member[:2]==b'\xfe\xff'
    text=member[2:].decode('utf-16-be');assert b'\xfe\xff'+text.encode('utf-16-be')==member
    rows=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'));canon=list(csv.DictReader((y.OYUN/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rows)==len(canon)==4
    for i,r in enumerate(rows):
        assert len(r)==7 and canon[i]['EN']==r[1] and canon[i]['source_sha256']==a.sha(member)
        add('HOME',rel,'2',a.sha(member),'home.csv',i,dict(zip(('JP','EN','DE','FR','ES','IT','NL'),r)))
    q=io.StringIO(newline='');w=csv.DictWriter(q,fieldnames=list(result[0]),lineterminator='\r\n');w.writeheader();w.writerows(result)
    b=q.getvalue().encode('utf-8-sig');back=list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))
    assert [{k:str(v) for k,v in r.items()} for r in result]==back
    print('MAPPED',arc_count,len(result),dict(count),flush=True)
    return b
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--locale-source',type=Path,default=LOCALE);ap.add_argument('--write',action='store_true');args=ap.parse_args()
    b=build(args.locale_source)
    if args.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
    print('HATA 0: source FST / ARC native member header+ordinal and MSBIN lossless record proof; HOME seven columns')
if __name__=='__main__':main()

