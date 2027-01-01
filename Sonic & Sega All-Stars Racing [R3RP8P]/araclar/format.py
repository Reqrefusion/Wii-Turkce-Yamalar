"""Native Sumo STZ Wii localization container."""
from pathlib import Path
import struct,zlib,csv,collections,re
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R3RP8P/kaynak/DATA/files/Resource/SumoToolResources'
def unpack(b):
    assert len(b)>=72
    rows=list(struct.iter_unpack('>3I',b[:72]))
    out=[]
    for o,n,c in rows:
        assert 72<=o<=len(b) and o+c<=len(b)
        d=zlib.decompress(b[o:o+c]) if c else b''
        assert len(d)==n
        out.append(d)
    return out
def repack(old,blocks):
    rows=list(struct.iter_unpack('>3I',old[:72]))
    orig=unpack(old)
    if orig==blocks:return old
    out=bytearray(72)
    for i,d in enumerate(blocks):
        o,n,c=rows[i]
        if d==orig[i]: packed=old[o:o+c]
        else: packed=zlib.compress(d,9) if d else b''
        struct.pack_into('>3I',out,i*12,len(out),len(d),len(packed))
        out+=packed
        out+=b'\0'*((-len(out)+72)%64)
    out+=b'\0'*((-len(out))%32)
    result=bytes(out)
    assert unpack(result)==blocks
    return result
def chunks(data):
    pos=0
    while pos+16<=len(data):
        mag,n,used,marker=struct.unpack_from('>4sIII',data,pos)
        if marker!=0x44332211 or n<16 or pos+n>len(data):break
        yield mag,pos,data[pos:pos+n]
        pos+=n
    assert pos==len(data),(pos,len(data))
def texts(d):
    assert d[:4]==b'TEXT'
    n=struct.unpack_from('>I',d,24)[0]
    used=struct.unpack_from('>I',d,8)[0]+16
    rows=[]
    for i in range(n):
        key,x=struct.unpack_from('>II',d,28+i*8);at=x+16
        assert 28+n*8<=at<used and d[at-1]==0
        end=d.index(0,at);assert end<used
        rows.append((key,d[at:end].decode('utf8'),x))
    return rows
def textpack(d,lookup):
    rows=texts(d);pool=min(x for k,v,x in rows)+16
    out=bytearray(d[:pool])
    # Preserve original physical value order and distinct, duplicate hash records.
    ptrs={}
    for i,(k,en,x) in sorted(enumerate(rows),key=lambda kv:kv[1][2]):
        assert en in lookup,en
        if x not in ptrs:
            ptrs[x]=len(out)-16
            out+=lookup[en].encode('utf8')+b'\0'
        struct.pack_into('>I',out,32+i*8,ptrs[x])
    struct.pack_into('>I',out,8,len(out)-16)
    out+=b'\0'*((-len(out))%64)
    struct.pack_into('>I',out,4,len(out))
    result=bytes(out)
    assert [(k,v) for k,v,x in texts(result)]==[(k,lookup[v]) for k,v,x in rows]
    return result
def sources():
    for p in sorted(SOURCE.rglob('*.stz')):
        if p.stem.endswith(('_EN','_US')):yield p
def export():
    unique={}
    for p in sources():
        data=unpack(p.read_bytes())
        others={}
        for lang in ('FR','GE','IT','SP'):
            a=p.with_name(p.stem[:-2]+lang+'.stz')
            if a.exists():
                others[lang]={k:v for block in unpack(a.read_bytes()) for m,pos,d in chunks(block) if m==b'TEXT' for k,v,x in texts(d)}
        for block in data:
            for m,pos,d in chunks(block):
                if m!=b'TEXT':continue
                for k,en,x in texts(d):
                    if en in unique:unique[en]['adet']+=1;continue
                    original=not en.strip() or not re.search('[A-Za-z]',en)
                    unique[en]={'hash':f'{k:08x}','dosya':str(p.relative_to(SOURCE)).replace(chr(92),'/'),'adet':1,'EN':en,
                       **{lang:others.get(lang,{}).get(k,'') for lang in ('FR','GE','IT','SP')},
                       'scope':'original' if original else 'TR','TR':en if original else ''}
    rows=list(unique.values());out=GAME/'ceviri';out.mkdir(exist_ok=True)
    print('unique',len(rows),'runtime',sum(r['adet'] for r in rows))
    p=out/'metin.csv';assert not p.exists()
    with p.open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(p.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
