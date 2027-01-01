"""Virtua Tennis 4 resource.bin and XML2 codec."""
import struct,mmap,csv,collections,re
from pathlib import Path
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SV4E8P/kaynak/files/resource.bin'
def dec(b,n):
    o=bytearray();p=0
    while p<len(b):
        x=b[p];p+=1
        if x<128:
            assert p+x+1<=len(b)
            o+=b[p:p+x+1];p+=x+1
        else:
            assert p<len(b)
            d=((x&112)<<4)+b[p]+1;p+=1
            assert d<=len(o)
            for _ in range((x&15)+3):o.append(o[-d])
    assert len(o)==n,(len(o),n)
    return bytes(o)
def unpack(data):
    while len(data)>8 and struct.unpack_from('>I',data,4)[0]==len(data)-8:
        sz,cs=struct.unpack_from('>II',data);data=dec(data[8:],sz)
    return data
def entries(b):
    off=struct.unpack_from('>I',b,len(b)-4)[0]
    x=unpack(b[off:-4]);pos=4;records={}
    for _ in range(struct.unpack_from('>I',x)[0]):
        o,s,z,fl=struct.unpack_from('>IIIB',x,pos);end=x.index(0,pos+13)
        name=x[pos+13:end].decode('ascii')
        assert name not in records
        records[name]=(o,s,z,fl,pos)
        assert o+(s&0x7fffffff)<=off
        pos=end+1
    assert pos==len(x)
    return off,x,records
def payload(b,record):
    o,s,z,fl,_=record
    return unpack(b[o:o+(s&0x7fffffff)])
def xml2(data):
    assert data[:4]==b'XML2'
    a,b,d,extra=struct.unpack_from('>IIII',data,4);pool=data[20:20+d];p=20+d
    nodes=[];inline=attrs=0
    def uvar():
        nonlocal p
        v=0;n=0
        while True:
            y=data[p];p+=1;v|=(y&127)<<n;n+=7
            if not y&128:return v
    def st():
        nonlocal p,inline
        start=p
        if data[p:p+5]==b'\xff\xff\xff\xff\x0f':
            p+=5;return '',start,p,0
        x=data[p];p+=1;v=x&63
        if x&64:v|=uvar()<<6
        if x&128:
            assert v>0
            q=data[p:p+v-1];p+=v-1;inline+=v
            return q.decode('utf-8'),start,p,v
        assert v<len(pool)
        return pool[v:pool.index(0,v)].decode('utf-8'),start,p,0
    def node(path):
        nonlocal attrs
        t=st()[0];n=uvar();attrs+=n
        at={}
        for _ in range(n):
            k=st()[0];at[k]=st()
        n=uvar()
        nodes.append((path,t,at,n))
        for i in range(n):node(path+(i,))
    node(())
    assert p==len(data) and len(nodes)==b and attrs==a and inline==extra
    return nodes
def language_rows(b,record,common=False):
    rows={}
    groups={}
    for path,tag,attrs,n in xml2(payload(b,record)):
        if tag=='G':groups[path]=attrs.get('v',('',))[0]
        if (tag=='L' or common and tag=='D') and 'v' in attrs:
            value=attrs['v'][0]
            rows[path]=(value,groups.get(path[:-2],''),path[1] if common and len(path)>2 else -1)
    return rows
def export():
    out=GAME/'ceviri';out.mkdir(exist_ok=True)
    with SOURCE.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        _,_,rec=entries(b)
        values={}
        for name,record in rec.items():
            if not(name.startswith('Frontend/text/ENG/') and name.endswith('.sto')):continue
            common=name.endswith('TR_COMMON.sto')
            langs={}
            for lang in ('FRA','GER','ITA','SPA','JPN'):
                alt=name.replace('/ENG/','/'+lang+'/')
                if alt in rec:langs[lang]=language_rows(b,rec[alt],common)
            for path,(en,group,section) in language_rows(b,record,common).items():
                if en in values:values[en]['adet']+=1;continue
                alts={l:v.get(path,('',))[0] for l,v in langs.items()}
                original=(not en.strip() or not re.search(r'[A-Za-z]',en)
                          or re.fullmatch(r'(?:%[0-9]+|\$[A-Za-z]|[\s\d.,:/+%-])+',en)
                          or common and section in (0,1,2,3,4,5,6,10,11,12,13,14,21,29,30))
                values[en]={'dosya':name.split('/')[-1],'baglam':str(section) if common else group,
                            'adet':1,'EN':en,**{l:alts.get(l,'') for l in ('FRA','GER','ITA','SPA','JPN')},
                            'scope':'original' if original else 'TR','TR':en if original else ''}
        # Common names should not suppress equal natural words in normal labels; preserve original if first occurrence is common.
        rows=list(values.values())
        print('unique',len(rows),'needs TR',sum(r['scope']=='TR' for r in rows),'runtime',sum(r['adet'] for r in rows))
        file=out/'metin.csv';assert not file.exists()
        with file.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader()
            w.writerows({'id':i,**r} for i,r in enumerate(rows))
        print(file.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
