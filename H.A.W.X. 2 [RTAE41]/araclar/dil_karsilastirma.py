"""RTAE41 source-only CCD locale comparison and independent INI source corpus."""
import argparse,csv,io,struct,hashlib,collections
from pathlib import Path
import yama_uret as y
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/RTAE41'
SRC=BASE/'kaynak/DATA/files/data/ini'
LOC=BASE/'locale_source'
OUT=y.OYUN/'ceviri'
LANGS={'EN':'english','FR':'French','DE':'German','IT':'Italian','ES':'Spanish'}
def u(b,p):return struct.unpack_from('>I',b,p)[0]
def sha(b):return hashlib.sha256(b).hexdigest()
def text(b):
    s=b.decode('cp1252');assert s.encode('cp1252')==b;return s
def fst(path):
    b=path.read_bytes();n=u(b,8);names=b[n*12:];stack=[];files={}
    for i in range(1,n):
        while stack and i>=stack[-1][0]:stack.pop()
        op,o,z=struct.unpack_from('>3I',b,12*i);nm=names[op&0xffffff:].split(b'\0',1)[0].decode('ascii')
        rel='/'.join([v[1] for v in stack]+[nm])
        if op>>24:stack.append((z,nm))
        else:files[rel]=z
    return files
def ccd(b):
    n=u(b,4);rs=u(b,28);assert rs==28+4*n and rs+44*n<=len(b)
    pool={};p=rs+44*n
    while p<len(b):
        e=b.index(0,p);pool[p]=b[p:e];p=e+1
    assert b''.join(v+b'\0' for v in pool.values())==b[rs+44*n:]
    assert pool[u(b,0)]==b'strings';rows=[]
    for i in range(n):
        p=rs+44*i;assert u(b,28+4*i)==p
        v=struct.unpack_from('>11I',b,p);assert v[6]==2
        assert v[0] in pool and v[7] in pool and v[8] in pool and v[9] in pool and v[10] in pool
        assert (pool[v[0]],pool[v[7]],pool[v[9]])==(b'string',b'id',b'value')
        ident=pool[v[8]].decode('ascii');raw=pool[v[10]];s=text(raw)
        assert b[v[10]:v[10]+len(raw)+1]==s.encode('cp1252')+b'\0'
        rows.append((ident,s,v[1:7],v[8],v[10]))
    assert len({r[0] for r in rows})==len(rows)
    return rows
def render(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\r\n');w.writeheader();w.writerows(rows)
    b=f.getvalue().encode('utf-8-sig');assert list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')))==[{k:str(v) for k,v in r.items()}for r in rows]
    return b
def build(src,loc):
    fs=fst(loc/'sys/fst.bin');data={};banks={};corpus=[];line_count=collections.Counter();assignment_count=collections.Counter();duplicate_count=collections.Counter();blanks=collections.Counter()
    wanted={'data/ini/'+name+'.ccd' for name in LANGS.values()}|{'data/ini/'+name.lower()+'.ini' for name in LANGS.values()}
    assert wanted<set(fs) and {k for k in fs if k.startswith('data/ini/') and k.lower().endswith('.ccd') and k.rsplit('/',1)[-1].split('.')[0].lower() in {'english','french','german','italian','spanish','japanese','dutch'}}=={x for x in wanted if x.endswith('.ccd')}
    for l,name in LANGS.items():
        rel='data/ini/'+name+'.ccd'
        p=src/(name+'.ccd')
        if not p.is_file():p=loc/'files'/rel
        b=p.read_bytes();assert len(b)==fs[rel]
        data[l]=ccd(b);banks[l]=sha(b)
        assert len(data[l])==1375
        blanks[l]=sum(not rr[1] for rr in data[l]);assert blanks[l]==1
        # INI files are a separate source namespace, not inferred CCD mappings.
        rel='data/ini/'+name.lower()+'.ini';raw=(src/(name.lower()+'.ini')).read_bytes()
        assert len(raw)==fs[rel]
        digest=sha(raw);section='';keys=collections.Counter();back=[]
        for i,line in enumerate(raw.splitlines(keepends=True)):
            if line.endswith(b'\r\n'):body=line[:-2];ending='CRLF';eol=b'\r\n'
            elif line.endswith(b'\n'):body=line[:-1];ending='LF';eol=b'\n'
            elif line.endswith(b'\r'):body=line[:-1];ending='CR';eol=b'\r'
            else:body=line;ending='NONE';eol=b''
            content=text(body);back.append(content.encode('cp1252')+eol)
            t=body.strip();k,sep,val=body.partition(b'=');key='';value='';duplicate=''
            if not t:kind='BLANK'
            elif t.startswith((b';',b'//',b'#')):kind='COMMENT'
            elif t.startswith(b'[') and t.endswith(b']'):kind='SECTION';section=text(t)
            elif sep:
                kind='ASSIGNMENT';key=text(k);value=text(val)
                keys[(section,key.strip())]+=1;duplicate=keys[(section,key.strip())]
                assignment_count[l]+=1
            else:kind='UNPARSED'
            line_count[l]+=1
            corpus.append(dict(LOCALE=l,FILE=rel,SOURCE_SHA256=digest,LINE=i,SECTION=section,KIND=kind,KEY=key,VALUE=value,KEY_OCCURRENCE=duplicate,SOURCE_LINE=content,EOL=ending))
        assert b''.join(back)==raw
        duplicate_count[l]=sum(n-1 for n in keys.values())
    assert line_count==collections.Counter({'EN':1362,'FR':2572,'DE':2565,'IT':2566,'ES':2566})
    assert assignment_count==collections.Counter({'EN':1110,'FR':2330,'DE':2324,'IT':2328,'ES':2328})
    master=list(csv.DictReader(y.CSV.open(encoding='utf-8-sig',newline='')))
    assert len(master)==1375
    result=[]
    for i,en in enumerate(data['EN']):
        ident,val,meta,io,vo=en;m=master[i];assert (m['Sira'],m['ID'],m['EN'])==(str(i),ident,val)
        row={'SIRA':i,'ID':ident,'NATIVE_META':','.join(str(x) for x in meta),'PRESENT':'|'.join(LANGS)}
        for l,rr in data.items():
            k,t,a,b,c=rr[i];assert (k,a)==(ident,meta)
            row[l]=t;row[l+'_STATE']='TEXT' if t else 'EMPTY';row[l+'_ID_OFFSET']=b;row[l+'_VALUE_OFFSET']=c;row[l+'_CCD_SHA256']=banks[l]
        result.append(row)
    print('HATA 0: CCD 1375 unique IDs x 5 source languages, 5500 additional values, all native ID/ordinal/nonpointer metadata and CP1252 bytes exact')
    print('INI independent corpus',len(corpus),'physical lines',sum(assignment_count.values()),'assignments',dict(duplicate_count),'duplicate keys; original INI bytes roundtrip exact')
    return {'dil_karsilastirma.csv':render(result),'dil_ini_korpus.csv':render(corpus)}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SRC);ap.add_argument('--locale-source',type=Path,default=LOC);ap.add_argument('--write',action='store_true');a=ap.parse_args()
    for fn,b in build(a.source,a.locale_source).items():
        p=OUT/fn
        if a.write:p.write_bytes(b)
        assert p.read_bytes()==b
if __name__=='__main__':main()

