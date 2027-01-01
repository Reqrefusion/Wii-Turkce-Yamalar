"""Independent source-byte masks, native BRLYT pane/table and real font width checks."""
import csv,hashlib,struct,re
from pathlib import Path
from collections import defaultdict
from ui_dogrula import archive
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SMNP01/layout-audit/files'
def panes(raw):
    assert raw[:8]==bytes.fromhex('524c5954feff000a')
    length,header,count=struct.unpack_from('>IHH',raw,8)
    assert (length,header)==(len(raw),16)
    p=header;out={};fonts=[]
    for _ in range(count):
        ident=raw[p:p+4];n=int.from_bytes(raw[p+4:p+8],'big');assert n>=8 and p+n<=length
        if ident==b'fnl1':
            nf=int.from_bytes(raw[p+8:p+10],'big')
            for j in range(nf):
                z=p+12+int.from_bytes(raw[p+12+8*j:p+16+8*j],'big')
                assert p+12+nf*8<=z<p+n
                fonts.append(raw[z:raw.index(0,z,p+n)].decode('ascii'))
        if ident==b'txt1':
            name=raw[p+12:p+28].split(b'\0')[0].decode('ascii')
            c,s=struct.unpack_from('>HH',raw,p+76);off=int.from_bytes(raw[p+88:p+92],'big')
            assert off==116 and 2<=s<=c<=n-off and not s%2 and not c%2
            text=raw[p+off:p+off+s].decode('utf-16be');assert text.endswith('\0') and '\0' not in text[:-1]
            font=fonts[int.from_bytes(raw[p+82:p+84],'big')]
            assert name not in out
            out[name]=(p,n,c,s,off,text[:-1],font)
        p+=n
    assert p==length
    return out
def verify_locale_proofs(rows):
    from dogrula import bmg,u8,LANGS
    temp=SOURCE.parents[1]
    bmgrows={}
    for lang in LANGS:
        base=temp/('kaynak' if lang=='EngEU' else 'redaksiyon-source')/'files/EU'/lang/'Message/Message.arc'
        bmgrows[lang]=[x[1] for x in bmg(u8(base.read_bytes())[1])[2]]
    original={(r['arc'],r['member'],r['pane']):r for r in rows}
    proofs=list(csv.DictReader((ROOT/'ceviri/layout_locale_proofs.csv').open(encoding='utf-8',newline='')))
    assert len(proofs)==22
    seen=set();animations=0;types=set()
    for v in proofs:
        key=tuple(v[k] for k in ('arc','member','pane'));assert key not in seen;seen.add(key);r=original[key]
        idx=int(v['BMG'].rsplit('_',1)[1]);assert r['BMG']==v['BMG']
        assert all(v[l]==bmgrows[l][idx] for l in LANGS)
        actual=v[v['locale']]
        if v['match']=='exact':assert r['EN']==actual
        elif v['match']=='whitespace':assert re.sub(r'\s+','',r['EN'])==re.sub(r'\s+','',actual)
        elif v['match']=='mode_prefix':assert r['EN']=='Mode '+actual
        else:raise ValueError(v['match'])
        a=(SOURCE/r['arc']).read_bytes()
        # Source animation entries are 20-byte pane names followed by tag count,
        # pane/material type and tag-relative offsets. Whole-pane transforms,
        # color/visibility/material color only; no per-glyph or text mutation.
        for name,(_,o,z) in archive(a).items():
            if not name.endswith('.brlan'):continue
            data=a[o:o+z];assert data[:8]==b'RLAN\xfe\xff\x00\x0a'
            pattern=r['pane'].encode('ascii').ljust(20,b'\0')
            for match in re.finditer(re.escape(pattern),data):
                p=match.start();count=data[p+20];typ=data[p+21]
                assert 1<=count<=10 and typ in (0,1)
                for j in range(count):
                    offset=int.from_bytes(data[p+24+4*j:p+28+4*j],'big')
                    assert offset>=24+4*count and p+offset+4<=len(data)
                    tag=data[p+offset:p+offset+4];assert tag in (b'RLVC',b'RLPA',b'RLMC',b'RLVI')
                    types.add(tag)
                animations+=1
    print('Locale-source BMG evidence',len(proofs),'panes;',animations,'whole-pane animation entries',sorted(types))
def validate_layout(patch):
    from dogrula import Font,LANGS
    with (ROOT/'ceviri/layout_defaults.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    with (ROOT/'ceviri/msbt/SMNP01.csv').open(encoding='utf-8-sig',newline='') as f:bmg={r['anahtar']:r for r in csv.DictReader(f)}
    verify_locale_proofs(rows)
    verify_animated_text(rows,patch)
    by=defaultdict(list)
    for r in rows:
        assert r['BMG'] in bmg and r['EN'].count('\n')==r['TR'].count('\n')
        by[r['arc']].append(r)
    total=0
    for path,recs in by.items():
        a=(SOURCE/path).read_bytes();b=(patch/path).read_bytes()
        assert len(a)==len(b) and all(hashlib.sha256(a).hexdigest()==r['sha256'] for r in recs)
        entries=archive(a);assert entries==archive(b)
        expected=bytearray(b)
        for member in {r['member'] for r in recs}:
            _,o,z=entries[member]
            x,y=a[o:o+z],b[o:o+z]
            old,new=panes(x),panes(y);assert old.keys()==new.keys()
            seen=set()
            for r in [r for r in recs if r['member']==member]:
                pane=r['pane'];assert pane not in seen;seen.add(pane)
                p,n,c,s,off,t,font=old[pane]
                q,m,d,v,off2,tr,font2=new[pane]
                assert (p,n,off,font)==(q,m,off2,font2) and t==r['EN'] and tr==r['TR']
                assert v==len((tr+'\0').encode('utf-16be')) and d==max(c,v) and not any(y[p+off+v:p+n])
                assert not any(x[p+off+s:p+n])
                # Real CWDH advances, FINF nominal width and unchanged pane spacing/width.
                sx=struct.unpack_from('>f',x,p+100)[0];space=struct.unpack_from('>f',x,p+108)[0];width=struct.unpack_from('>f',x,p+68)[0]
                for lang in LANGS:
                    raw=(patch/'EU'/lang/'Font'/font).read_bytes();ft=Font(raw)
                    assert raw[45] in (32,64)
                    for line in tr.split('\n'):
                        w=sum(ft.metric(ft.cmap[ord(ch)])[2] for ch in line)*sx/raw[45]+max(0,len(line)-1)*space
                        assert w<=width+0.001,(path,pane,lang,w,width)
                expected[o+p+76:o+p+80]=a[o+p+76:o+p+80]
                expected[o+p+off:o+p+n]=a[o+p+off:o+p+n]
                total+=1
            assert all(old[k]==new[k] for k in old.keys()-seen)
        assert bytes(expected)==a,path
    print('BRLYT source default panes',total,'FST',len(by),'all non-text bytes exact, all five locale font widths fit')
    return set(by)


def verify_animated_text(rows,patch):
    from dogrula import bmg,u8,LANGS
    temp=SOURCE.parents[1]
    bmgrows={}
    for lang in LANGS:
        base=temp/('kaynak' if lang=='EngEU' else 'redaksiyon-source')/'files/EU'/lang/'Message/Message.arc'
        bmgrows[lang]=[x[1] for x in bmg(u8(base.read_bytes())[1])[2]]
    proof=list(csv.DictReader((ROOT/'ceviri/layout_animated_proofs.csv').open(encoding='utf-8',newline='')))
    assert len(proof)==2
    total=changed=animation_count=0
    def parent_groups(raw):
        out={};stk=[];last=None;p=16
        while p<len(raw):
            tag,size=struct.unpack_from('>4sI',raw,p);assert size>=8 and p+size<=len(raw)
            if tag in (b'pan1',b'txt1',b'pic1',b'bnd1',b'wnd1'):
                last=raw[p+12:p+28].split(b'\0')[0].decode('ascii')
                if tag==b'pan1' and re.fullmatch(r'N_tex_\d\d',last):
                    out[last]=(struct.unpack_from('>f',raw,p+36)[0],[])
                if tag==b'txt1':
                    assert stk[-1] in out
                    out[stk[-1]][1].append(last)
            elif tag==b'pas1':stk.append(last)
            elif tag==b'pae1':stk.pop()
            p+=size
        assert not stk and p==len(raw)
        return out
    for r in proof:
        path=r['arc'];member=r['member'];idx=int(r['BMG'].rsplit('_',1)[1])
        assert all(r[l]==bmgrows[l][idx] for l in LANGS)
        en_words=r['EngEU'].split(' ');tr_words=r['TR'].split(' ')
        assert list(map(len,en_words))==list(map(len,tr_words)) and en_words[-1].endswith('!') and tr_words[-1].endswith('!')
        a=(SOURCE/path).read_bytes();b=(patch/path).read_bytes()
        assert hashlib.sha256(a).hexdigest()==r['sha256'];ae=archive(a);be=archive(b);assert ae==be
        _,o,z=ae[member];x=a[o:o+z];y=b[o:o+z]
        old,new=panes(x),panes(y);g=parent_groups(x);assert g==parent_groups(y)
        order=sorted(g.values());chars1=''.join(en_words);chars2=''.join(tr_words);assert len(order)==len(chars1)==len(chars2)
        coords=[p for p,n in order];gaps=[y-x for x,y in zip(coords,coords[1:])]
        assert gaps[len(en_words[0])-1]==max(gaps) and len(en_words)==len(tr_words)==2
        planned={(q['pane'],q['EN'],q['TR']) for q in rows if q['arc']==path}
        actual=set()
        for (_,names),c,d in zip(order,chars1,chars2):
            assert len(names)==int(r['layers'])
            for name in names:
                assert old[name][5]==c and new[name][5]==d
                assert old[name][2:5]==new[name][2:5] and old[name][6]==new[name][6]
                actual.add((name,c,d));total+=1;changed+=c!=d
        assert planned==actual and len(actual)==len(old)==len(new)
        # The game-over shadow copies inherit the animated parent transform;
        # the foreground has the same numeric suffix as its parent.
        foreground={name.replace("N_tex_","T_tex_") for name in g}
        expected=set(g)|foreground
        assert foreground<=set(old)
        for name,(_,children) in g.items():
            front=name.replace("N_tex_","T_tex_"); assert front in children
            for shadow in set(children)-{front}:
                p1=old[front][0];p2=old[shadow][0]
                x1,y1=struct.unpack_from(">ff",x,p1+36);x2,y2=struct.unpack_from(">ff",x,p2+36)
                assert abs((x2-x1)-5.0)<0.001 and abs((y2-y1)+5.0)<0.001
        for n,(_,s,l) in ae.items():
            if not n.endswith('.brlan'):continue
            q=a[s:s+l];assert q==b[s:s+l] and q[:8]==b'RLAN\xfe\xff\x00\x0a'
            targets=[]
            for m in re.finditer(rb'[NT]_tex_[0-9][0-9]\x00{12}',q):
                k=m.start();name=q[k:k+20].split(b'\0')[0].decode();count=q[k+20]
                assert 1<=count<=10 and q[k+21] in (0,1)
                for j in range(count):
                    o2=int.from_bytes(q[k+24+4*j:k+28+4*j],'big')
                    assert o2>=24+4*count and k+o2+4<=len(q)
                    assert q[k+o2:k+o2+4] in (b'RLVC',b'RLPA')
                targets.append(name)
            assert len(targets)==len(expected) and set(targets)==expected
            animation_count+=len(targets)
    assert total==30 and changed==27 and animation_count==126
    print('Animated EN text proof:',len(proof),'native labels,',total,'panes,',changed,'changed,',animation_count,'unchanged animation targets; source BMG and word gaps exact')
