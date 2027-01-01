# Native Data.pak resource index, Data.dat mixed zlib streams, localization hash/offset table.
from pathlib import Path
import struct,zlib,csv,collections,re
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SRXE52/kaynak/DATA/files'
def index(b):
    assert struct.unpack_from('<I',b,0)[0]==2 and struct.unpack_from('<I',b,28)[0]==len(b)
    pos=32;out=[]
    while pos+20<len(b):
        at=pos;o,flag,h,c,s=struct.unpack_from('<5I',b,pos);pos+=20
        n=struct.unpack_from('<I',b,pos)[0];pos+=4;name=b[pos:pos+n].decode('ascii');pos+=n
        n=struct.unpack_from('<I',b,pos)[0];pos+=4;typ=b[pos:pos+n].decode('ascii');pos+=n
        out.append((name,typ,o,flag,h,c,s,at))
    assert len(out)==44666 and b[pos:]==bytes(16)
    return out
def stream(d,o):
    n,raw=struct.unpack_from('<2I',d,o);assert n>=4 and n%4==0
    sizes=struct.unpack_from('<'+'I'*(n//4-1),d,o+8);a=o+4+n;out=bytearray()
    for s in sizes:
        want=min(4096,raw-len(out));q=d[a:a+s];v=q if s==want else zlib.decompress(q);assert len(v)==want
        out+=v;a+=s
    assert len(out)==raw
    return bytes(out),a
def packstream(raw):
    chunks=[]
    for i in range(0,len(raw),4096):
        a=raw[i:i+4096];b=zlib.compress(a,9);chunks.append(b if len(b)<len(a) else a)
    return struct.pack('<II',4+4*len(chunks),len(raw))+b''.join(struct.pack('<I',len(c)) for c in chunks)+b''.join(chunks)
def asset(d,row):
    name,typ,o,flag,h,c,s,at=row
    n=struct.unpack_from('<I',d,o+4+struct.unpack_from('<I',d,o)[0]+8)[0]
    assert h==struct.unpack_from('<I',d,o)[0]+12+8*n
    xml,end=stream(d,o+h+4);assert len(xml)==s and end==o+h+4+c
    out=[xml];sizes=[]
    for i in range(n):
        cp,raw=struct.unpack_from('<II',d,o+h+4-8*n+8*i)
        z,e=stream(d,end);assert len(z)==raw and e-end==cp;out.append(z);sizes.append(cp);end=e
    return out,end
def loc(q):
    n,v=struct.unpack_from('>2I',q);assert (n,v)==(2396,1);pool=8+n*12;out={}
    for i in range(n):
        k=struct.unpack_from('>Q',q,8+8*i)[0];ptr=struct.unpack_from('>I',q,8+8*n+4*i)[0];at=pool+ptr
        assert k not in out and pool<=at<len(q)
        end=q.index(0,at);s=q[at:end].decode('utf8')
        out[k]=(ptr,s)
    assert list(out)==sorted(out)
    return out
def locpack(q,lookup):
    rr=loc(q);n=len(rr);pool=8+12*n;out=bytearray(q[:pool]);offsets={}
    for k,(ptr,en) in sorted(rr.items(),key=lambda kv:kv[1][0]):
        offsets[k]=len(out)-pool;out+=lookup[en].encode('utf8')+b'\0'
    for i,k in enumerate(rr):struct.pack_into('>I',out,8+8*n+4*i,offsets[k])
    result=bytes(out);assert {k:t for k,(p,t) in loc(result).items()}=={k:lookup[t] for k,(p,t) in rr.items()}
    return result
def export():
    d=(SOURCE/'Data.dat').read_bytes();idx=index((SOURCE/'Data.pak').read_bytes())
    maps={r[0].split('~')[1][12:]:loc(asset(d,r)[0][1]) for r in idx if r[1]=='ResourceLoc'}
    print('locales',maps.keys())
    unique={}
    for lang in ('english_usa','english_1'):
        rr=maps[lang]
        for key,(ptr,en) in sorted(rr.items(),key=lambda kv:kv[1][0]):
            if en in unique:unique[en]['adet']+=1;continue
            orig=not en.strip() or not re.search('[A-Za-z]',en) or bool(re.fullmatch(r'english_wii(?:_europe)?_text_[12]',en))
            unique[en]={'hash':f'{key:016x}','locale':lang,'adet':1,'EN':en,
              **{f:maps[l][key][1] for f,l in [('FR','french_usa'),('DE','german_1'),('IT','italian_1'),('ES','spanish_1')]},
              'scope':'original' if orig else 'TR','TR':en if orig else ''}
    rows=list(unique.values());print('unique',len(rows),'runtime',sum(r['adet'] for r in rows))
    out=GAME/'ceviri';out.mkdir(exist_ok=True)
    f=out/'metin.csv';assert not f.exists()
    with f.open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(f.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
