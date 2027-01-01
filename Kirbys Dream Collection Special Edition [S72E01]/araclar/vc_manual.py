"""S72E01 English HTML manuals: source-bound ordinary text only."""
from pathlib import Path
import csv, hashlib, html, re, struct, subprocess
GAME=Path(__file__).resolve().parents[1]
REPO=GAME.parent
REL=Path('files/vc/GB_kby1/GB_kby1_eManual.arc')
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/vc_text_audit2'
WBFS=Path(r'E:\wbfs\Kirbys Dream Collection Special Edition [S72E01]\S72E01.wbfs')
CSV=GAME/'ceviri/vc_manual/gb1.csv'
SHA='6a8b8ec8717a1e47d84ee5e5a8f306779f04c985eaac6f670406aa1dc7e2469d'
MANUALS={
 'gb1': ('GB_kby1','GB_kby1_eManual.arc',SHA,3136,113,88,10,63),
 'fc': ('FC_yume','emanual.arc','43389434fb936e412620cf620893ff040467db2d90393b82c221a074b1e2fe85',2848,100,74,11,63),
 'gb2': ('GB_kby2','GB_kby2_eManual.arc','764363a120ae95a6ea1c446f335d3e04c3bb57d40a33ecc085979f4d7b808422',3360,121,92,12,84),
 'snes_dl3': ('SF_kby3','LZH8emanual.arc','f3db92153e2b60d39feccee963700900d282441530da6204441c2bf1b6ac4aa2',3552,129,96,14,99),
 'snes_ss': ('SF_sdx','LZH8emanual.arc','ebe3eae55b232001c5b832017f720490eec439707d5177a4b9eae0578a53e9ef',3584,130,99,13,106),
 'n64': ('64_k64','html.arc','aebf7e1cc19a39aabdf8a7bdc9f1b2bd2129add8eb2cd3fdeacc6f5cfc015c2b',3456,126,97,12,79),
}
def config(key):
    dirname,name,sha,data,count,members,pages,nodes=MANUALS[key]
    return Path('files/vc')/dirname/name,GAME/f'ceviri/vc_manual/{key}.csv',sha,data,count,members,pages,nodes
def source(key='gb1'):
    rel,_,sha,*_=config(key)
    p=SOURCE/rel
    if not p.is_file():
        SOURCE.mkdir(parents=True,exist_ok=True)
        subprocess.run([str(REPO/'araclar/wit/wit.exe'),'extract',str(WBFS),'--dest',str(SOURCE),'--overwrite','--files','+/'+rel.as_posix()],check=True)
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==sha
    return b
def files(raw,key='gb1'):
    _,_,_,expected_data,expected_count,members,_,_=config(key)
    assert raw[:4]==bytes.fromhex('55aa382d')
    root,hs,data=struct.unpack_from('>III',raw,4)
    count=struct.unpack_from('>I',raw,root+8)[0]
    names=root+count*12
    assert root==32 and data==expected_data and count==expected_count
    out=[]; stack=[]
    for i in range(1,count):
        while stack and i>=stack[-1][0]:stack.pop()
        ty,p,n=struct.unpack_from('>III',raw,root+12*i)
        k=names+(ty&0xffffff);name=raw[k:raw.index(0,k)].decode('ascii')
        if ty>>24:
            assert ty>>24==1 and i<n<=count
            stack.append((n,name));continue
        path='/'.join([x[1] for x in stack]+[name])
        assert p%32==0 and p>=data and p+n<=len(raw)
        out.append((p,n,i,path))
    assert len(out)==members and len({x[3] for x in out})==members
    out.sort()
    assert out[0][0]==data and out[-1][0]+out[-1][1]==len(raw)
    for (p,n,i,path),(q,*_) in zip(out,out[1:]):
        assert q==(p+n+31)&~31 and not any(raw[p+n:q])
    return root,data,out
def parts(raw):
    return re.split(rb'(<[^>]*>)',raw)
def to_entities(text):
    assert text and all(c not in text for c in '<>\r\n\t')
    # The native document is Shift_JIS and already decodes numeric character references.
    return html.escape(text,quote=False).encode('ascii','xmlcharrefreplace')
def prepare(key='gb1'):
    _,csv_path,sha,_,_,_,_,expected_nodes=config(key)
    original=source(key)
    from lzh8_manual_codec import decode,encode
    raw=decode(original) if key.startswith('snes_') else original
    root,data,entries=files(raw,key)
    with csv_path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    by={}
    for r in rows:
        node=(r['path'],int(r['node']))
        assert node not in by and r['SHA256']==sha
        by[node]=r
    out=bytearray(raw[:data]); seen=set(); changed=0
    for p,n,i,path in entries:
        old=raw[p:p+n]
        chunks=parts(old) if path.endswith('.html') else []
        for j in range(0,len(chunks),2):
            node=(path,j//2)
            if node not in by:continue
            r=by[node]; t=chunks[j]; core=t.strip()
            assert core.decode('ascii')==r['EN'] and re.search(rb'[A-Za-z]{2,}',core)
            a=len(t)-len(t.lstrip()); z=len(t)-len(t.rstrip())
            new=to_entities(r['TR'])
            chunks[j]=t[:a]+new+(t[len(t)-z:] if z else b'')
            seen.add(node); changed+=1
        new=b''.join(chunks) if chunks else old
        pad=(-len(out))%32;out+=b'\0'*pad
        struct.pack_into('>II',out,root+12*i+4,len(out),len(new))
        out+=new
    assert seen==set(by) and changed==len(rows)==expected_nodes and len(out)>0
    return encode(bytes(out),original) if key.startswith('snes_') else bytes(out)
def build(yama_root):
    for key in MANUALS:
        rel,*_=config(key)
        output=Path(yama_root)/'riivolution/S72E01'/rel
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_bytes(prepare(key))
        print('VC MANUAL:',key,output.stat().st_size,'B')
