"""Independent source and patched native pane footprint / archive / actual FST comparison."""
import csv,struct,hashlib,collections,re
from pathlib import Path
G=Path(__file__).resolve().parents[1]
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/R9IP01'
S=TEMP/'kaynak/DATA/files/pikmin1/EU/dataDir'
PREFIX='pikmin1/EU/dataDir/'
Y=G/'yama/riivolution/R9IP01/files'/PREFIX
def u32(b,i):return int.from_bytes(b[i:i+4],'big')
def glyph_bounds(text,fx,gap):
    a=(S/'bigFont.bti').read_bytes();assert hashlib.sha256(a).hexdigest()=='f5a72c9ca35853217ba96d7cb4e5104af8574b0598a9ec8a19864edcf01260d6'
    d=(S.parents[3]/'sys/main.dol').read_bytes();assert hashlib.sha256(d).hexdigest()=='277b920c85b5266c6f607a80543696a1d09d9f702e730acd04d889f61eaa3dcd'
    assert a[0]==2 and struct.unpack_from('>HH',a,2)==(504,1008)
    widest=0
    for cellh in (24,28):
        pen=0;ext=[0]
        for c in text:
            gid=ord(c)-32;X=gid%21*24;Y=gid//21*cellh
            def pix(i,j):
                xx=X+i;yy=Y+j
                return a[32+32*(63*(yy//4)+xx//8)+8*(yy%4)+xx%8]>>4
            cols=[i for i in range(24) if any(pix(i,j) for j in range(cellh-1))]
            marker=[pix(i,cellh-1) for i in range(24)]
            z=next((i for i,v in enumerate(marker) if not v),-1)
            r=next((i for i in range(z+1,24) if marker[i]),24) if z>=0 else 24
            left=cols[0] if cols else 24;right=cols[-1]+1 if cols else 0
            bearing=z-left;advance=r-z;draw=max(0,right-left)
            ext.extend((pen-bearing,pen-bearing+draw,pen+advance));pen+=advance
        widest=max(widest,(max(ext)-min(ext))*max(1,fx/24)+max(0,gap)*max(0,len(text)-1))
    return widest


def undo_extended(ar,ap,index,rows):
    from gameplay_inventory import records
    from gameplay_text import layout,JOURNAL
    by=collections.defaultdict(dict)
    for r in rows.values():
        if r['status']=='verified_blo_tr':
            for ref in r['refs'].split('|'):
                name,p,font,loc=ref.split(':')
                assert int(p,16) not in by[name]
                by[name][int(p,16)]=(font,r,loc)
    reverted={};restored=bytearray(ap);journals=set();count=0
    for name,edits in by.items():
        a=(S/'screen'/name).read_bytes()
        b=(Y/'screen'/name).read_bytes()
        assert len(a)==len(b)
        if name in index:
            offset,size=index[name]
            assert ar[offset:offset+size]==a and ap[offset:offset+size]==b
        buf=bytearray(b)
        for (p,f,old),(q,g,new) in reversed(list(zip(records(a),records(b),strict=True))):
            assert f==g
            if p not in edits:continue
            font,r,loc=edits.pop(p)
            assert f==font and old.hex()==r['source_hex']
            assert loc==(f'arc@{offset+p:x}' if name in index else 'loose-only')
            assert new==layout(r,a,p,font) and old!=new
            assert new.decode('ascii').replace('\n',' ')==r['TR'].translate(str.maketrans('çÇğĞıİöÖşŞüÜâîû','cCgGiIoOsSuUaiu')).replace('\n',' ')
            end=(q+2+len(new)+3)&-4
            assert not any(b[q+2+len(new):end])
            if r['id'] in ('0011','0160','0161'):
                assert b[q-8:q-6]==bytes(2)
                buf[q-8:q-6]=a[p-8:p-6]
            buf[q:end]=a[p:(p+2+len(old)+3)&-4]
            if r['id'] in JOURNAL:
                assert name in index
                journals.add(r['id'])
            count+=1
        assert not edits and len(buf.rstrip(b'\0'))<=len(a)
        reverted[name]=bytes(buf.rstrip(b'\0')).ljust(len(a),b'\0')
        if name in index:restored[offset:offset+size]=reverted[name]
    assert journals==JOURNAL and len(journals)==9
    print('Extended BLO verified:',count,'panes,',len(journals),'journals in both locations')
    return bytes(restored),reverted

def verify_ascii():
    scope=list(csv.DictReader((G/'ceviri/gameplay_ascii_scope.csv').open(encoding='utf-8-sig',newline='')))
    rows={r['id']:r for r in csv.DictReader((G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline=''))}
    ar=(S/'archives/blo__eng.arc').read_bytes();ap=(Y/'archives/blo__eng.arc').read_bytes()
    d=(S/'archives/blo__eng.dir').read_bytes()
    assert len(ar)==len(ap) and u32(d,0)==len(d)
    index={};p=8;last=0
    for _ in range(u32(d,4)):
        off,n,k=struct.unpack_from('>III',d,p);name=d[p+12:p+12+k].rstrip(b'\0').decode('latin1');p+=12+k
        assert off==last and n>0 and name not in index;index[name]=(off,n);last=off+n
    assert p==len(d) and last==len(ar)
    by=collections.defaultdict(list)
    for q in scope:
        r=rows[q['id']];assert q['ref'] in r['refs'].split('|')
        n,off,f,loc=q['ref'].split(':');by[n].append((q,r,int(off,16),f,int(loc[4:],16)))
    ap,undo=undo_extended(ar,ap,index,rows)
    for name in undo.keys()-by.keys():
        assert undo[name]==(S/'screen'/name).read_bytes()
    restore=bytearray(ap);paths=[Y/'archives/blo__eng.arc'];total=0;ids=set()
    for name,recs in by.items():
        a=(S/'screen'/name).read_bytes();dst=Y/'screen'/name;b=undo.get(name,dst.read_bytes());paths.append(dst)
        off,size=index[name];assert len(a)==len(b)==size and ar[off:off+size]==a and ap[off:off+size]==b
        repaired=bytearray(b);seen=set()
        for q,r,pos,font,arcpos in recs:
            ids.add(r['id']);assert pos not in seen;seen.add(pos)
            assert hashlib.sha256(a).hexdigest()==q['source_sha256'] and off+pos==arcpos
            f=font.encode('ascii');o=pos-18-len(f);k=o-18
            assert a[k:k+2]==b[k:k+2]==bytes.fromhex('0013') and a[o:o+len(f)]==f
            n=int.from_bytes(a[pos:pos+2],'big');m=int.from_bytes(b[pos:pos+2],'big')
            old=a[pos+2:pos+2+n];new=b[pos+2:pos+2+m]
            assert old.hex()==r['source_hex'] and old.decode('ascii')==r['EN'] and new.decode('ascii')==r['TR'] and old!=new
            assert all(c==10 or 32<=c<127 for c in old+new)
            assert old.count(b"\n")==new.count(b"\n")
            end=(pos+2+n+3)&-4;assert end==(pos+2+m+3)&-4
            assert a[pos+2+n:end]==bytes(end-pos-2-n) and b[pos+2+m:end]==bytes(end-pos-2-m)
            assert a[end:end+2]==b[end:end+2] and int.from_bytes(a[end:end+2],'big') in (0,1,2,0x10,0x11,0x12,0x13)
            w,h=struct.unpack_from('>HH',a,k+12);gap,spacing,fx,fy=struct.unpack_from('>hhHH',a,pos-8)
            lines=new.decode('ascii').split('\n')
            assert fy+max(0,spacing)*(len(lines)-1)<=h
            assert all(len(line)*fx+max(0,len(line)-1)*max(0,gap)<=w or glyph_bounds(line,fx,gap)<=w for line in lines)
            repaired[pos:end]=a[pos:end];total+=1
        assert bytes(repaired)==a
        restore[off:off+size]=a
    assert bytes(restore)==ar
    print('Gameplay ASCII HATA 0 |',len(ids),'labels',total,'loose +',total,'archive physical; exact non-text source bytes and same native boundaries')
    return paths+[Y/'screen'/name for name in sorted(undo.keys()-by.keys())]
def real_fst():
    raw=(TEMP/'fst-audit/DATA/sys/fst.bin').read_bytes();n=u32(raw,8);names=12*n;stack=[('',n)];out=set()
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        p=i*12;off=names+int.from_bytes(raw[p+1:p+4],'big')
        name=raw[off:raw.index(0,off)].decode('latin1');path=stack[-1][0]+'/'+name
        if raw[p]:stack.append((path,u32(raw,p+8)))
        else:out.add(path)
    return out
