"""Independent byte-level RLGP64 native text, placeholder, font and FST verification."""
from pathlib import Path
import csv,re,struct,hashlib,collections,xml.etree.ElementTree as ET
G=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/RLGP64/kaynak/DATA'
SRC=S/'files/Stuff/Text'
Y=G/'yama/riivolution'
OUT=Y/'RLGP64/files/Stuff/Text'
LOCALES=('english','french','german','italian','spanish','danish','japanese','Polish','Russian')
BOM=b'\xef\xbb\xbf'
TOK=re.compile(r'~[^~\r\n]*~~|\[(?:%?[A-Za-z0-9_]+)\]|%(?:[-+0-9.]*[A-Za-z]|%)')
MARKUP=re.compile(r'~[^~\r\n]*~~')
KEY=re.compile(rb'([ \t]*)([0-9]+)([ \t]+)([^\r\n]*)')
NEW=(0x11f,0x11e,0x131,0x130,0x15f,0x15e)
OLD=tuple(range(0x531,0x537))
TARGETS=(137,170,156,124,153,27)
WIDTHS=(30,33,12,13,27,34)
def sha(b):return hashlib.sha256(b).hexdigest()
def spans(data):
    """Native numbered record spans; source newlines, gaps, comments remain byte-exact."""
    start=len(BOM) if data.startswith(BOM) else 0
    lines=[m for m in re.finditer(rb'[^\r\n]*(?:\r\n|\n|\r|$)',data[start:]) if m.end()>m.start()]
    def body(x):return x.group().rstrip(b'\r\n')
    i=0
    while i<len(lines):
        line=lines[i];b=body(line);m=KEY.fullmatch(b);i+=1
        if m is None:continue
        pre=m[1]+m[2]+m[3];value=m[4]
        if not value.strip():
            yield line.start()+start,line.end()+start,pre,m[2].decode('ascii'),None,b'',line.group()[len(b):]
            continue
        endline=line
        # Continuation only for a genuine opening quote followed by prose.
        if value.startswith(b'"'):
            while value.count(b'"')==1 and i<len(lines):
                nxt=lines[i];nb=body(nxt)
                if not nb.strip() or re.match(rb'[ \t]*(?:[0-9]+(?:[ \t]+|$)|;|//)',nb):break
                value+=endline.group()[len(body(endline)):]+nb;endline=nxt;i+=1
        if b'"' in value:
            delim=value.rfind(b'"');suffix=value[delim+1:]
            text=value[1:delim] if value.startswith(b'"') and delim!=0 else value
            if suffix.strip() and not suffix.lstrip().startswith((b';',b'//')):suffix=re.search(rb'[ \t]*$',suffix).group()
        else:
            suffix=re.search(rb'[ \t]*$',value).group();text=value[:len(value)-len(suffix)]
        yield line.start()+start,endline.end()+start,pre,m[2].decode('ascii'),text,suffix,endline.group()[len(body(endline)):]
def token(text):return TOK.findall(text)
def sanitized(text,codes):
    out=[];i=0
    for m in MARKUP.finditer(text):
        out.append(sanitize_plain(text[i:m.start()],codes));out.append(m.group());i=m.end()
    out.append(sanitize_plain(text[i:],codes));return ''.join(out)
def sanitize_plain(text,codes):
    out=[]
    for c in text:
        c={'"':"'",'\\':'/','–':'-','—':'-','−':'-'}.get(c,c)
        assert ord(c) in codes or c in '\r\n\t~',(c,ord(c))
        out.append(c)
    return ''.join(out)
def verify_font():
    a=(SRC/'STARWARS_FONT_NGC.FNT').read_bytes();b=(OUT/'STARWARS_FONT_NGC.FNT').read_bytes()
    assert len(a)==len(b)==265760 and a[0x40bc0:]==b[0x40bc0:]
    original=[struct.unpack_from('>HH',a,0x8ac+4*i) for i in range(179)]
    mapping=[struct.unpack_from('>HH',b,0x8ac+4*i) for i in range(179)]
    expect=list(original);restored=bytearray(b)
    for old,new,g,w in zip(OLD,NEW,TARGETS,WIDTHS):
        p=next(i for i,(c,_) in enumerate(original) if c==old)
        expect[p]=(new,g)
        restored[0x8ac+4*p:0x8ac+4*p+4]=a[0x8ac+4*p:0x8ac+4*p+4]
        off=0x60+12*g;X,Y,W=struct.unpack_from('>3f',a,off);nx,ny,nw=struct.unpack_from('>3f',b,off)
        assert (X,Y)==(nx,ny) and nw==w and 0<w<=W and X+W<=512 and Y+48<=512
        restored[off:off+12]=a[off:off+12]
        changed=0;visible=0
        for y in range(int(Y),int(Y)+48):
            for x in range(int(X),int(X+W)):
                o=0xbc0+32*(y//4*64+x//8)+8*(y%4)+x%8
                changed+=a[o]!=b[o];restored[o]=a[o]
                if x<X+nw:visible+=b[o]!=3
                else:assert b[o]==3
        assert changed and visible>30
    assert mapping==expect and bytes(restored)==a
    codes={c for c,g in mapping if c}
    assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=codes
    # Every nonvictim glyph remains same metric; all exterior atlas and original palette/header exact.
    print('FONT HATA 0: 6 remapped cells; 177 glyph records, 179 charmap entries, all other native pixels/metrics/palette exact')
    import native_glyphs as E
    E.check()
    return codes
def read_rows():
    with (G/'ceviri/metin_tr.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    mapping={r['KEY']:r for r in rows};assert len(rows)==len(mapping)==1427
    for r in rows:assert token(r['EN'])==token(r['TR']),r['KEY']
    with (G/'ceviri/locale_overrides.csv').open(encoding='utf-8-sig',newline='') as f:ov=list(csv.DictReader(f))
    overrides={(r['locale'],r['KEY']):r['TR'] for r in ov}
    assert len(overrides)==len(ov) and all(lang in LOCALES and key in mapping for lang,key in overrides)
    return mapping,overrides
def verify_text(codes):
    rows,overrides=read_rows()
    en=(SRC/'english.txt').read_bytes();enrows=list(spans(en))
    assert len(enrows)==len(rows) and set(x[3] for x in enrows)==set(rows)
    assert all(x[4] is not None and x[4].decode('utf8')==rows[x[3]]['EN'] for x in enrows)
    tr={k:r['TR'] for k,r in rows.items() if r['TR']};tr.setdefault('574',"Sith'in İntikamı")
    total=0;used=set();changed=0;untranslated=0
    for name in LOCALES:
        old=(SRC/(name+'.txt')).read_bytes();actual=(OUT/(name+'.txt')).read_bytes()
        cursor=0;out=bytearray();count=0;skipped=0;replaced=0
        for a,z,p,key,text,suffix,end in spans(old):
            out+=old[cursor:a];cursor=z
            if text is None or key not in tr:
                out+=old[a:z];skipped+=1;continue
            val=overrides.get((name,key),tr[key]);source=text.decode('utf8')
            assert token(source)==token(val),(name,key,token(source),token(val))
            if (name,key) in overrides:used.add((name,key));assert token(source)!=token(tr[key])
            else:assert token(source)==token(tr[key])
            value=sanitized(val,codes).encode('utf8')
            new=p+b'"'+value+b'"'+suffix+end
            out+=new;count+=new!=old[a:z];replaced+=1
        out+=old[cursor:]
        assert bytes(out)==actual,('native bytes differ from source/CSV',name)
        assert [x[3] for x in spans(old)]==[x[3] for x in spans(actual)]
        assert old.startswith(BOM)==actual.startswith(BOM)
        print('TEXT HATA 0',name,replaced,'source records',count,'changed',skipped,'untouched',len(actual),'bytes')
        changed+=count;total+=replaced;untranslated+=skipped
    assert used==set(overrides)
    print('TEXT HATA 0:',len(rows),'EN unique;',total,'physical targeted records;',changed,'changed;',untranslated,'untouched records;',len(used),'locale token overrides')
def verify_fst():
    fst=S/'sys/fst.bin';fst=fst if fst.is_file() else S.parent.parent/'fst-check/DATA/sys/fst.bin';b=fst.read_bytes();n=struct.unpack_from('>I',b,8)[0];base=12*n;stack=[(n,'')];paths={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        v,o,z=struct.unpack_from('>III',b,12*i);start=base+(v&0xffffff);name=b[start:b.index(0,start)].decode('utf8');p=stack[-1][1]+'/'+name
        if v>>24:stack.append((z,p))
        else:paths[p]=z
    root=ET.parse(Y/'RLGP64.xml').getroot();id=root.find('id');assert id.get('game')=='RLGP' and id.get('developer') in (None,'64')
    expected={f'/Stuff/Text/{name}.txt' for name in LOCALES}|{'/Stuff/Text/STARWARS_FONT_NGC.FNT'}
    nodes=root.findall('./patch/file');assert len(nodes)==10 and {x.get('disc') for x in nodes}==expected
    assert {x.relative_to(Y/'RLGP64/files').as_posix() for x in (Y/'RLGP64/files').rglob('*') if x.is_file()}=={p[1:] for p in expected}
    total=0
    for node in nodes:
        p=node.get('disc');assert p in paths and node.get('external')=='RLGP64/files'+p
        assert paths[p]==(S/'files'/p[1:]).stat().st_size
        total+=(Y/node.get('external')).stat().st_size
    print('HATA 0 RLGP64:',len(nodes),'FST targets',total,'bytes')
    for p in sorted(OUT.iterdir()):print(p.name,p.stat().st_size,sha(p.read_bytes()))
if __name__=='__main__':
    verify_text(verify_font());verify_fst()
