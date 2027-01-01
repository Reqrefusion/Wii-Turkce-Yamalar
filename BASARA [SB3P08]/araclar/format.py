# Capcom MT Framework Wii ARC (big-endian) and glyph-ID encoded message tables.
from pathlib import Path
import struct,zlib,hashlib,csv,collections,re
GAME=Path(__file__).resolve().parents[1]
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/SB3P08'
SOURCE=BASE/'kaynak/files/nativeWii';EXTRA=BASE/'extra/files/nativeWii'
MSGT=0x10c460e6
FOLDER='rom/eng'
def fontmap():
    a=(SOURCE/'msg/ascii/eng/ascii.asc').read_bytes();assert a[:4]==b'\0CSA'
    mp={g:chr(i) for i,g in enumerate(struct.unpack_from('>128H',a,8)) if g!=65535}
    mp.update({i:chr(c) for i,c in enumerate((x for x in range(0xa0,0x100) if chr(x) not in '°±¼½¾×÷'),95)})
    assert len(mp)==184
    return mp
GLYPHS=fontmap()
OUTPUT_GLYPHS=dict(GLYPHS)
for i,c in enumerate('ĞİŞğış&',186):OUTPUT_GLYPHS[i]=c
ARGS={0xfc16:1,0xfc17:3,0xfed2:2,0xfc0e:2,0xfc0f:1,0xfc12:0,0xfffa:1,0xfffb:1,0xff92:1,0xff91:0,0xfc11:0,0xfffd:0,0xffff:0,0xfffe:0}
BREAK={0xfc16,0xfc17,0xfed2,0xfc0e,0xfc0f,0xfc12,0xfffa,0xfffd,0xffff}
def arc(b):
    assert b[:6]==b'\0CRA\0\7'
    n=struct.unpack_from('>H',b,6)[0];out=[]
    for i in range(n):
        a=8+80*i;name=b[a:a+64].split(b'\0')[0].decode('ascii');typ,c,s,o=struct.unpack_from('>4I',b,a+64)
        assert o+c<=len(b)
        out.append((name,typ,c,s,o,a))
    return out
def item(b,entry):
    name,typ,c,s,o,a=entry
    d=zlib.decompress(b[o:o+c]);assert len(d)==s>>3
    return d
def messages(d):
    assert d[:8]==b'\0GSM'+bytes(4)
    pool,n=struct.unpack_from('>II',d,8);base=16+8*n;assert base+2*pool<=len(d)
    rows=[]
    for i in range(n):
        o,l=struct.unpack_from('>II',d,16+i*8)
        if l==0 or o+l>pool:rows.append((o,l,None));continue
        q=struct.unpack_from('>'+'H'*l,d,base+2*o)
        rows.append((o,l,q))
    return pool,base,rows
def segments(q):
    # Structural commands and their argument words never enter editable text.
    # Inline control words remain explicit [[XXXX]] placeholders.
    out=[];buf=[];k=0;start=0
    def flush(end):
        nonlocal buf
        if buf:
            t=''.join(buf)
            if re.search('[A-Za-z]',re.sub(r'\[\[[0-9a-f]{4}\]\]','',t)):out.append((start,end,t))
            buf=[]
    while k<len(q):
        v=q[k]
        if v in ARGS:
            z=q[k:k+1+ARGS[v]];assert len(z)==1+ARGS[v]
            if v in BREAK:flush(k)
            elif v==0xfffe:
                if not buf:start=k
                buf.append('\n')
            else:
                if not buf:start=k
                buf.append(''.join(f'[[{x:04x}]]' for x in z))
            k+=len(z)
        else:
            if not buf:start=k
            buf.append(GLYPHS.get(v,f'[[{v:04x}]]'));k+=1
    flush(k)
    return out
def sources():
    paths={}
    for root in (SOURCE,EXTRA):
        for p in (root/FOLDER).rglob('*.arc'):
            path=p.relative_to(root).as_posix();assert path not in paths;paths[path]=p
    priority={'init.arc':0,'title.arc':1,'title_id.arc':2,'save.arc':3,'retry.arc':4,'result.arc':5,'result_id.arc':6}
    def rank(k):
        rel=k[len(FOLDER)+1:]
        if rel in priority:return priority[rel],rel
        if rel.startswith(('pause/','panel/','gallery/','result/','tenka/')):return 10,rel
        if rel=='basara.arc':return 20,rel
        if rel.startswith('demo/'):return 21,rel
        return 30,rel
    return [(k,paths[k]) for k in sorted(paths,key=rank)]
def export():
    uniq={};cache={};files=0;rt=0
    for path,p in sources():
        b=p.read_bytes()
        if b[:4]!=b'\0CRA':continue
        for e in arc(b):
            if e[1]!=MSGT:continue
            d=item(b,e);h=hashlib.sha256(d).hexdigest();files+=1
            if h not in cache:
                rr=[]
                for j,(_,_,q) in enumerate(messages(d)[2]):
                    if q is None:continue
                    for st,end,text in segments(q):rr.append((j,st,text))
                cache[h]=rr
            for j,st,text in cache[h]:
                rt+=1
                if text in uniq:uniq[text]['adet']+=1;continue
                uniq[text]={'dosya':path,'entry':e[0],'row':j,'word':st,'adet':1,'EN':text,'TR':''}
    rows=list(uniq.values());print('unique',len(rows),'runtime',rt,'MSG assets',files,'archives',len(sources()),flush=True)
    out=GAME/'ceviri';out.mkdir(exist_ok=True)
    p=out/'metin.csv';assert not p.exists()
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(p.name,len(rows),flush=True)
if __name__=='__main__':export()
