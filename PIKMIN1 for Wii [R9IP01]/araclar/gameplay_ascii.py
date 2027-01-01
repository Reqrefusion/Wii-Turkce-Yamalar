"""Bounded Japanese-engine UI text overlays: only true ASCII Turkish, same native pane footprint."""
import struct,csv,hashlib,collections
from gameplay_inventory import G,S,archive,records
from gameplay_font_metrics import width_bound
PREFIX='pikmin1/EU/dataDir/'
def make(target):
    with (G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='') as f:rows={r['id']:r for r in csv.DictReader(f)}
    with (G/'ceviri/gameplay_ascii_scope.csv').open(encoding='utf-8-sig',newline='') as f:scope=list(csv.DictReader(f))
    grouped=collections.defaultdict(list)
    for t in scope:
        r=rows[t['id']];assert t['ref'] in r['refs'].split('|')
        name,off,font,loc=t['ref'].split(':');assert loc.startswith('arc@')
        grouped[name].append((r,int(off,16),font,int(loc[4:],16),t['source_sha256']))
    source=archive('eng');raw_arc=(S/'archives/blo__eng.arc').read_bytes();dst=bytearray(raw_arc)
    total=0
    for name,items in grouped.items():
        a=(S/'screen'/name).read_bytes();ao,orig=source[name];assert a==orig
        b=bytearray(a);native={p:(f,v) for p,f,v in records(a)}
        seen=set()
        for r,off,font,arcpos,h in items:
            assert hashlib.sha256(a).hexdigest()==h and ao+off==arcpos and off not in seen;seen.add(off)
            old=bytes.fromhex(r['source_hex']);new=r['TR'].encode('ascii')
            assert old==r['EN'].encode('ascii') and native[off]==(font,old)
            assert all(c==10 or 32<=c<127 for c in old+new) and new!=old and new
            assert old.count(b"\n")==new.count(b"\n")
            end=(off+2+len(old)+3)&~3;assert end==(off+2+len(new)+3)&~3
            assert not any(a[off+2+len(old):end])
            assert int.from_bytes(a[end:end+2],'big') in (0,1,2,0x10,0x11,0x12,0x13)
            q=off-36-len(font);w,h=struct.unpack_from('>HH',a,q+12)
            gap,spacing,fx,fy=struct.unpack_from('>hhHH',a,off-8)
            lines=new.decode('ascii').split('\n')
            assert fy+max(0,spacing)*(len(lines)-1)<=h
            assert all(len(line)*fx+max(0,gap)*max(0,len(line)-1)<=w or width_bound(line,fx,gap)<=w for line in lines)
            struct.pack_into('>H',b,off,len(new))
            b[off+2:end]=new.ljust(end-off-2,b'\0')
            total+=1
        assert len(a)==len(b);dst[ao:ao+len(b)]=b
        out=target/'files'/PREFIX/'screen'/name;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b)
    out=target/'files'/PREFIX/'archives/blo__eng.arc'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(dst)
    from gameplay_text import extend
    extend(target,grouped)
    print('Gameplay native ASCII',total,'panes;',len(grouped),'loose + 1 unchanged-size archive')
