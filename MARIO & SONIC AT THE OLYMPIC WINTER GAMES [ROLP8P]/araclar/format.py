# Native SEGA ONE archive and PRS, reference/data bin.
from pathlib import Path
import struct,csv,collections,re
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P/kaynak/DATA/files/message'
def prs(s):
    out=bytearray();p=0;bits=0;ctrl=0
    def bit():
        nonlocal p,bits,ctrl
        if not bits:ctrl=s[p];p+=1;bits=8
        v=ctrl&1;ctrl>>=1;bits-=1;return v
    while True:
        if bit():out.append(s[p]);p+=1;continue
        if bit():
            v=int.from_bytes(s[p:p+2],'little');p+=2
            if not v:break
            off=(v>>3)-8192;n=v&7
            if n:n+=2
            else:n=s[p]+1;p+=1
        else:n=2+2*bit()+bit();off=s[p]-256;p+=1
        assert -len(out)<=off<0
        for _ in range(n):out.append(out[off])
    assert p==len(s)
    return bytes(out)
def one(b):
    assert b[:13]==b'ThisIsOneFile' and struct.unpack_from('<I',b,52)[0]==2
    out=[]
    for i in (0xc0,0x198):
        comp,flag,raw,unknown,off=struct.unpack_from('<5I',b,i)
        assert flag==1 and off+comp<=len(b)
        q=prs(b[off:off+comp]);assert len(q)==raw
        out.append(q)
    return out
def records(ref,data):
    n=struct.unpack_from('<I',ref)[0];width=(len(ref)-4)//(n+1)
    assert len(ref)==4+(n+1)*width and width%4==0
    out=[]
    for j in range(n):
        vals=struct.unpack_from('<'+'I'*(width//4),ref,4+j*width)
        for k,ptr in enumerate(vals[1:],1):
            if not ptr:continue
            count,at=struct.unpack_from('<II',data,ptr)
            assert count==1 and at==ptr+20
            end=next(i for i in range(at,len(data),2) if data[i:i+2]==b'\0\0')
            txt=data[at:end].decode('utf-16le')
            out.append((vals[0],k,4+j*width+4*k,ptr,at,end,txt))
    return out
def sources():
    return sorted(SOURCE.rglob('*EN.one'))
def export():
    unique={};rt=0
    for p in sources():
        ref,data=one(p.read_bytes());rr=records(ref,data);alt={}
        for lang in ('GE','FR','IT','SP'):
            q=p.with_name(p.stem[:-2]+lang+'.one')
            if q.exists():
                try:alt[lang]={(key,k):v for key,k,_,_,_,_,v in records(*one(q.read_bytes()))}
                except Exception:alt[lang]={}
        for key,k,_,_,_,_,en in rr:
            rt+=1
            if en in unique:unique[en]['adet']+=1;continue
            original=not re.search(r'[A-Za-z]',re.sub(r'<[^>]*>','',en))
            unique[en]={'dosya':p.relative_to(SOURCE).as_posix(),'key':key,'slot':k,'adet':1,'EN':en,**{lang:alt.get(lang,{}).get((key,k),'') for lang in ('GE','FR','IT','SP')},'scope':'original' if original else 'TR','TR':en if original else ''}
    rows=list(unique.values());print('unique',len(rows),'runtime',rt)
    out=GAME/'ceviri';out.mkdir(exist_ok=True)
    p=out/'metin.csv';assert not p.exists()
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(p.name,len(rows),sum(r['scope']=='TR' for r in rows))
def compress(src):
    # Deterministic PRS long backward matches (13-bit distance, max 256 bytes).
    out=bytearray();bitpos=0;ctrl=0;latest={}
    def bit(v):
        nonlocal bitpos,ctrl
        if not bitpos:ctrl=len(out);out.append(0)
        out[ctrl]|=v<<bitpos
        bitpos=(bitpos+1)%8
    i=0;size=len(src)
    while i<size:
        key=src[i:i+3];j=latest.get(key,-1000000);n=0
        if i+3<=size and 0<i-j<8192:
            end=min(size-i,256);n=3
            while n<end and src[j+n]==src[i+n]:n+=1
        if n>=3:
            bit(0);bit(1);v=((8192+j-i)<<3)|(n-2 if n<=9 else 0)
            out+=struct.pack('<H',v)
            if n>9:out.append(n-1)
        else:
            bit(1);out.append(src[i]);n=1
        for at in range(i,i+n):latest[src[at:at+3]]=at
        i+=n
    bit(0);bit(1);out+=b'\0\0'
    result=bytes(out);assert prs(result)==src
    return result
def onepack(b,blocks):
    old=one(b);out=bytearray(b[:640])
    for i,raw,orig in zip((0xc0,0x198),blocks,old):
        comp,flag,size,unknown,off=struct.unpack_from('<5I',b,i)
        pdata=b[off:off+comp] if raw==orig else compress(raw)
        struct.pack_into('<5I',out,i,len(pdata),flag,len(raw),unknown,len(out))
        out+=pdata;out+=b'\0'*((-len(out))%32)
    assert one(out)==blocks
    return bytes(out)
def replace_text(ref,data,lookup):
    rows=records(ref,data);out=bytearray(data[:24]);refs=bytearray(ref)
    ordered=sorted(rows,key=lambda x:x[3]);assert len({x[3] for x in rows})==len(rows)
    for j,(key,k,ref_at,ptr,at,end,en) in enumerate(ordered):
        assert len(out)%8==0 and at==ptr+20
        newptr=len(out);struct.pack_into('<I',refs,ref_at,newptr)
        head=bytearray(data[ptr:at]);struct.pack_into('<I',head,4,newptr+20)
        out+=head+lookup[en].encode('utf-16le')+b'\0\0'
        nextptr=ordered[j+1][3] if j+1<len(ordered) else len(data)
        padding=data[end+2:nextptr];needed=(-len(out))%8
        # Original alignment padding sometimes includes stale bytes: retain as much
        # as possible, never interpret them as active text.
        assert len(padding)<8
        out+=padding[:needed]+b'\0'*max(0,needed-len(padding))
    final=[(x[0],x[1],x[-1]) for x in records(refs,out)]
    assert final==[(x[0],x[1],lookup[x[-1]]) for x in rows]
    return [bytes(refs),bytes(out)]

if __name__=='__main__':export()
