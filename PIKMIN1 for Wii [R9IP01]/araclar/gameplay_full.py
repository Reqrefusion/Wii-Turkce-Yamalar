from gameplay_text import *
from gameplay_font_metrics import source
import gameplay_font_metrics as fm
from functools import lru_cache
codes=dict(zip('ğĞıİşŞ','@$*=|^'))
def idx(c,x,y):
    k=ord(c)-32;x+=k%21*24;y+=k//21*24
    return 32+((y//4)*63+x//8)*32+y%4*8+x%8
def font():
    b=bytearray(source())
    for ch,base in zip(codes,'gGiIsS'):
        dst=codes[ch]
        for y in range(24):
            yy=y
            if ch in 'ğĞİ':yy=round((y-5)*22/17) if 5<=y<=22 else y
            if ch in 'şŞ':yy=round(y*22/18) if y<=18 else y
            for x in range(24):
                v=b[idx(base,x,yy)]
                if y<23 and ((ch=='ı' and y<6) or (ch in 'ğĞİ' and y<5) or (ch in 'şŞ' and y>18)):v=0
                b[idx(dst,x,y)]=v
        mark=['##    ##','###  ###',' ###### ','  ####  '] if ch in 'ğĞ' else ['####']*4 if ch=='İ' else ['  ###','   ##',' ####','#### '] if ch in 'şŞ' else []
        for j,line in enumerate(mark):
            for i,c in enumerate(line):
                if c=='#':
                    x=12-len(line)//2+i;y=j+(19 if ch in 'şŞ' else 0)
                    for xx in range(x-1,x+2):
                        for yy in range(max(0,y-1),min(23,y+2)):
                            if not b[idx(dst,xx,yy)]:b[idx(dst,xx,yy)]=240
                    b[idx(dst,x,y)]=255
    return bytes(b)
@lru_cache(None)
def advance(c):
    b=fontdata
    row=[b[idx(c,i,23)]>>4 for i in range(24)]
    l=next((i for i,x in enumerate(row) if not x),-1)
    return next((i for i in range(l+1,24) if row[i]),24)-l
fontdata=font()
def measure(s):
    m=PLURAL.search(s)
    if m:return max(measure(s[:m.start()]+v+s[m.end():]) for v in m.groups()[1:])
    s=ESC.sub(lambda m:'888' if m[0].startswith('\x1bd') else 'WW' if m[0][1].islower() else '',s)
    return sum(advance(c) for c in s)+4
def fit(r,a,p,f):
    w,h=struct.unpack_from('>HH',a,p-24-len(f))
    gap,step,fx,fy=struct.unpack_from('>hhHH',a,p-8)
    s=r['TR'].translate(str.maketrans(codes))
    assert not set(codes.values()).intersection(r['TR'])
    assert ESC.findall(s)==[x for x in ESC.findall(r['EN']) if not x.startswith('\x1bSH[')]
    s=PLURAL.sub(lambda m:m[0].replace(' ','\t'),s)
    s=re.sub(r'\x1bCD\[5\].*?\x1bCU\[5\]',lambda m:m[0].replace(' ','\t'),s)
    for size in range(min(32,fx),4,-1):
        lines=[]
        for para in (s.replace('\n',' ') if len(s)>75 else s).split('\n'):
            line=''
            for word in para.split(' '):
                word=word.replace('\t',' ')
                z=line+' '+word if line else word
                if line and measure(z)*size/24>w:lines.append(line);line=word
                else:line=z
            lines.append(line)
        height=min(fy,h//len(lines))
        if height>=min(size,fy,20) and all(measure(x)*size/24<=w for x in lines):break
    else:raise ValueError((r['id'],w,h,s[:35]))
    return struct.pack('>hhHH',0,min(max(height,step),(h-height)//max(1,len(lines)-1)),size,height),'\n'.join(lines).encode('latin1')
def checked_rows(fp):
    from gameplay_inventory import candidates
    originals = candidates()
    seen = set()
    for i, row in enumerate(csv.DictReader(fp)):
        key = bytes.fromhex(row['source_hex'])
        if (key in seen or key not in originals or row['id'] != f'{i:04d}'
                or row['EN'] != key.decode('latin1')
                or row['refs'].split('|') != originals[key]):
            raise ValueError(f"BLO kaynak veya panel uyuşmazlığı: {i:04d}")
        seen.add(key)
        tr = row['TR']
        if tr is None or None in row:
            raise ValueError(f"Eksik veya fazla CSV sütunu: {i:04d}")
        if tr:
            commands = [x for x in ESC.findall(row['EN']) if not x.startswith('\x1bSH[')]
            if ESC.findall(tr) != commands:
                raise ValueError(f"BLO komut sırası: {i:04d}")
            def branches(s):
                return [(k, ESC.findall(a), ESC.findall(b)) for k,a,b in PLURAL.findall(s)]
            plain = ESC.sub('', PLURAL.sub('', tr))
            if (branches(tr) != branches(row['EN']) or not tr.strip()
                    or any(c in plain for c in '[]') or set(codes.values()).intersection(tr)
                    or any(c != '\n' and (ord(c)<32 or 127<=ord(c)<160) for c in plain)):
                raise ValueError(f"BLO karakter veya sayı seçeneği: {i:04d}")
            tr.translate(str.maketrans(codes)).encode('latin1')
        yield row
    if len(seen) != len(originals):
        raise ValueError("Eksik BLO satırı")

def produce():
    if not __debug__:
        raise RuntimeError("BLO doğrulaması için Python -O kapalı olmalı")
    ar=archive('eng');by=defaultdict(dict)
    with (G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='') as fp:
        for r in checked_rows(fp):
            if not r['TR']:continue
            for ref in r['refs'].split('|'):
                name,o,f,l=ref.split(':');by[name][int(o,16)]=(r,f)
    if sum(map(len,by.values())) != 788:
        raise ValueError("BLO panel kapsamı değişti")
    out={'bigFont.bti':fontdata};sizes=[]
    for name,ed in by.items():
        a=b=(S/'screen'/name).read_bytes()
        if name in ar:assert ar[name][1]==a
        for p,(r,f) in sorted(ed.items(),reverse=True):
            v=bytes.fromhex(r['source_hex']);assert a[p+2:p+2+len(v)]==v
            m,new=fit(r,a,p,f);sizes.append((m[5],r['id']))
            b=b[:p-8]+m+struct.pack('>H',len(new))+new+bytes(-(p+2+len(new))%4)+b[(p+5+len(v))&-4:]
        b=b.rstrip(b'\0')
        assert b.endswith(b'\2'),name
        b=b.ljust(max(len(a),(len(b)+37)&-32),b'\0')
        out['screen/'+name]=b
    directory=bytearray((S/'archives/blo__eng.dir').read_bytes());data=bytearray();p=8
    for n,(_,orig) in ar.items():
        b=out.get('screen/'+n,orig)
        struct.pack_into('>II',directory,p,len(data),len(b));data.extend(b)
        p+=12+int.from_bytes(directory[p+8:p+12],'big')
    out['archives/blo__eng.dir']=directory;out['archives/blo__eng.arc']=data
    print(len(sizes),sorted(sizes)[:10],len(out))
    return out
def make(target, prepared=None):
    for name,b in (produce() if prepared is None else prepared).items():
        file=target/'files'/PREFIX/name;file.parent.mkdir(exist_ok=True,parents=True);file.write_bytes(b)


def verify():
    root=G/'yama/riivolution/R9IP01/files'/PREFIX
    paths=[]
    for name,b in produce().items():
        f=root/name;assert f.read_bytes()==b;paths.append(f)
    arc=(root/'archives/blo__eng.arc').read_bytes()
    directory=(root/'archives/blo__eng.dir').read_bytes()
    p=8;end=0
    for _ in range(int.from_bytes(directory[4:8],'big')):
        off,size,k=struct.unpack_from('>III',directory,p)
        name=directory[p+12:p+12+k].rstrip(b'\0').decode('latin1');p+=12+k
        loose=root/'screen'/name
        assert off==end and arc[off:off+size]==(loose if loose.exists() else S/'screen'/name).read_bytes()
        end+=size
    assert end==len(arc) and p==len(directory)
    with (G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='') as fp:
        rows={bytes.fromhex(r['source_hex']):r for r in csv.DictReader(fp) if r['TR']}
    seen=set();count=0
    for file in (root/'screen/eng_blo').glob('*.blo'):
        a=(S/'screen/eng_blo'/file.name).read_bytes();b=file.read_bytes()
        i=j=0
        for (u,f,v),(q,h,new) in zip(records(a),records(b),strict=True):
            assert f==h and a[i:u-8]==b[j:q-8]
            if v in rows:
                tr=new.decode('latin1').translate(str.maketrans({y:x for x,y in codes.items()}))
                assert tr.split()==rows[v]['TR'].split(),rows[v]['id']
                seen.add(v);count+=1
            else:assert v==new and a[u-8:u]==b[q-8:q]
            i=(u+5+len(v))&-4;j=(q+5+len(new))&-4
        assert a[i:].rstrip(b'\0')==b[j:].rstrip(b'\0')
    assert len(seen)==len(rows)==434 and count==788
    print('Verified BLO',len(seen),count)
    return paths
