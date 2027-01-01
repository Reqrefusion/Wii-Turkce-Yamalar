"""SEGA Superstars Tennis PAC and native TEXT chunk codec."""
from pathlib import Path
import struct,mmap,csv,collections,re
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RT5P8P/kaynak/files/RESOURCE.PAC'
TARGETS=set(int(x,16) for x in """
059b1de1 00323060 c554719c bfeb841b 006eaf6d 0a4712b4
01095b67 5a303ede 7db4f3a3 56ef238a 43985fed 5b89d7bc
64ccbae5 bdf39e5c f4ba66d9 0cabdea8 267aa80d abe9ab4c
0b07c2e9 642ea660 2e99a9af 7544ca86 a72ae51f b1034866
d41cf0a4 0f6b67a1 8f1f2a35 a710a204 3e5ad611 48333958
602cef95 781e6764 80749d39 d99b80b0 48de6849 536dfaf0
44b222b9 8b5d4390 e5665dc5 eff5f06c 6924eaf1 aec15780 87b73328 eaa0712f
e0f7fc05 30de2034 f6c63205 4fed157c 9a26f4a3 f34dd81a
66bce799 70954ae0 50a80438 5ee00a55 dfe76123 7ecdc708
""".split())

# Dynamic minigame scene templates: confirmed 16 physical locale groups, PAL EN and US EN.
FONT_ONLY=set(int(x,16) for x in """
fe22ef82 e0e7738f 05ccef65 a4b3554a 5199511a 345dd527 594350fd f829b6e2
94079c27 76cc2034 9bb19c0a 3a9801ef 11ff4217 f4c3c624 19a941fa b88fa7df
74bc2f4b 5780b358 7c662f2e 1b4c9513 61746b5f 4438ef6c 691e6b42 0804d127
6345721e 4609f62b 6aef7201 09d5d7e6 2badd3bb 0e7257c8 3357d39e d23e3983
""".split())
def entries(b):
    a,c,head,n=struct.unpack_from('>4I',b)
    assert (a,c,head,n)==(0,0,73728,4526)
    rec={}
    for i in range(n):
        h,o,s,z=struct.unpack_from('>4I',b,16+i*16)
        assert h not in rec and s==z and o+s<=len(b)
        rec[h]=(o,s,z,16+i*16)
    assert list(rec)==sorted(rec)
    return head,rec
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
def scan(b,rec):
    groups=collections.defaultdict(list)
    for h,(o,s,z,i) in rec.items():
        if not s or b[o:o+4] not in (b'PTEX',b'TEXT',b'RELO',b'INFO'):continue
        for mag,pos,d in chunks(b[o:o+s]):
            if mag==b'TEXT':
                a=texts(d);groups[tuple(k for k,v,x in a)].append((h,o,pos,a))
    return groups
def export():
    out=GAME/'ceviri';out.mkdir(exist_ok=True)
    with SOURCE.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        _,rec=entries(b);g=scan(b,rec);seen=set();unique={}
        for keys,items in g.items():
            items=sorted(items,key=lambda a:a[1])
            for h,o,pos,a in items:
                if h not in TARGETS|{0x0bc4f552}:continue
                seen.add(h)
                # Same-scene rows in local language variants, original tuple-index preserved.
                for i,(key,en,x) in enumerate(a):
                    if en in unique:unique[en]['adet']+=1;continue
                    alt=[]
                    for hh,oo,pp,aa in items:
                        v=aa[i][1]
                        if hh not in TARGETS|{0x0bc4f552} and v!=en and v!='Empty' and v not in alt:alt.append(v)
                    orig=not en.strip() or not re.search(r'[A-Za-z]',en)
                    unique[en]={'hash':f'{key:08x}','dosya':f'{h:08x}','adet':1,'EN':en,
                       **{f'ALT{j+1}':alt[j] if j<len(alt) else '' for j in range(4)},'scope':'original' if orig else 'TR','TR':en if orig else ''}
        assert seen==TARGETS|{0x0bc4f552},(seen^(TARGETS|{0x0bc4f552}))
        rows=list(unique.values())
        print('rows',len(rows),'runtime',sum(r['adet'] for r in rows),'pending',sum(r['scope']=='TR' for r in rows),'files',len(seen))
        file=out/'metin.csv';assert not file.exists()
        with file.open('x',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
        print(file.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
