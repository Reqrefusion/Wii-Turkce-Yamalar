"""Independent manual archive structure / source-text and unchanged-asset audit."""
import csv,hashlib,html,re,struct
from pathlib import Path
from vc_manual import source,config,MANUALS
def unpack(b,members):
    assert b[:4]==b'\x55\xaa\x38\x2d'
    root,hs,base=struct.unpack_from('>III',b,4);count=struct.unpack_from('>I',b,root+8)[0]
    names=root+count*12; d={}; stack=[]; normalized=bytearray(b[:base]); spans=[]
    for i in range(1,count):
        while stack and stack[-1][0]<=i:stack.pop()
        off=root+i*12; typ,p,size=struct.unpack_from('>III',b,off);nm=names+(typ&0xffffff)
        name=b[nm:b.index(b'\0',nm)].decode('ascii')
        if typ>>24:
            assert typ>>24==1;stack.append((size,name));continue
        k='/'.join([s[1]for s in stack]+[name]);assert k not in d and p%32==0 and base<=p<=p+size<=len(b)
        d[k]=b[p:p+size];spans.append((p,p+size,k));normalized[off+4:off+12]=bytes(8)
    assert len(d)==members and len(spans)==members
    spans.sort()
    assert spans[0][0]==base and spans[-1][1]==len(b)
    for a,z,k in spans:
        assert a<=z
    for (_,z,_),(a,_,_) in zip(spans,spans[1:]):
        assert 0<=a-z<32 and not any(b[z:a])
    return bytes(normalized),d,[k for _,_,k in spans]
def verify_one(out_root,key):
    rel,csv_path,sha,_,_,members,expected_pages,expected_nodes=config(key)
    a=source(key);b=(out_root/rel).read_bytes();assert hashlib.sha256(a).hexdigest()==sha
    compressed_size=len(b)
    if key.startswith('snes_'):
        from lzh8_manual_dogrula import unpack_lzh8
        a,ac=unpack_lzh8(a);b,bc=unpack_lzh8(b);assert ac==bc
    ah,old,order=unpack(a,members);bh,new,order2=unpack(b,members)
    assert ah==bh and old.keys()==new.keys() and order==order2
    with csv_path.open(encoding='utf-8-sig',newline='') as f:
        table={(r['path'],int(r['node'])):(r['EN'],r['TR']) for r in csv.DictReader(f)}
    processed=set(); pages=0
    for k in old:
        if old[k]==new[k]:continue
        assert k.endswith('.html');pages+=1
        x=re.split(rb'(<[^>]*>)',old[k]);y=re.split(rb'(<[^>]*>)',new[k]);assert len(x)==len(y) and x[1::2]==y[1::2]
        for j,(u,v) in enumerate(zip(x[::2],y[::2])):
            node=(k,j)
            if node not in table:
                assert u==v;continue
            en,tr=table[node]
            assert u.strip().decode('ascii')==en
            assert html.unescape(v.strip().decode('ascii'))==tr
            assert len(u)-len(u.lstrip())==len(v)-len(v.lstrip()) and len(u)-len(u.rstrip())==len(v)-len(v.rstrip())
            processed.add(node)
    assert processed==set(table) and pages==expected_pages and len(processed)==expected_nodes
    print(f'VC MANUAL {key} HATA 0 | {pages} English HTML pages, {len(processed)} native text nodes, {members-pages} exact other members, exact tags/order/header except data offsets and lengths, {compressed_size} B')
    return 1

def verify(out_root):
    return sum(verify_one(out_root,key) for key in MANUALS)
