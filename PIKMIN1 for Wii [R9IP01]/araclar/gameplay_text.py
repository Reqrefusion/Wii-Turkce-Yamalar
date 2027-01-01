"""Pikmin 1 stream-layout BLO writer. Keep archive offsets and file sizes fixed."""
import csv,re,struct
from collections import defaultdict
from gameplay_inventory import G,S,ESC,archive,records
from gameplay_font_metrics import metric
PREFIX='pikmin1/EU/dataDir'
MAP=str.maketrans('çÇğĞıİöÖşŞüÜâîû','cCgGiIoOsSuUaiu')
PLURAL=re.compile(r'\x1bD(\d)\[([^\[\]]+)\]\[([^\[\]]+)\]')
def validate(r):
    src=r['EN'];tr=r['TR']
    assert tr and bytes.fromhex(r['source_hex'])==src.encode('latin1')
    # SH commands kern individual English letters and do not apply in Turkish.
    assert [x for x in ESC.findall(src) if not x.startswith('\x1bSH[')]==ESC.findall(tr)
    assert ESC.sub('',tr).find('\x1b')<0
    assert '[' not in PLURAL.sub('',ESC.sub(lambda m:'' if '[' in m[0] else m[0],tr))
    assert ']' not in PLURAL.sub('',ESC.sub(lambda m:'' if '[' in m[0] else m[0],tr))
    assert PLURAL.findall(tr) or '\x1bD' not in tr
    assert PLURAL.sub('',tr).count('\x1bD')==0
    assert [(k,ESC.findall(x),ESC.findall(y)) for k,x,y in PLURAL.findall(src)]==[(k,ESC.findall(x),ESC.findall(y)) for k,x,y in PLURAL.findall(tr)]
    tr=tr.translate(MAP)
    assert all(c in '\x1b\n' or ' '<=c<='~' for c in tr)
    return tr

def width(s,fx,gap):
    m=PLURAL.search(s)
    if m:return max(width(s[:m.start()]+x+s[m.end():],fx,gap) for x in m.groups()[1:])
    if '\x1bFX[32]' in s:fx=max(fx,32)
    s=ESC.sub(lambda m:'88' if m[0].startswith('\x1bd') else 'WW' if m[0][1].islower() else '',s)
    upper=0
    for rows in (36,42):
        lo=hi=pen=0
        for c in s:
            adv,draw,bearing=metric(c,rows)
            scale=max(1,fx/24)
            lo=min(lo,pen-bearing*scale)
            hi=max(hi,pen+max(draw-bearing,adv)*scale)
            pen+=max(0,adv*scale+max(-2,gap))
        upper=max(upper,hi-lo)
    return upper

def layout(r,a,pos,font):
    w,h=struct.unpack_from('>HH',a,pos-24-len(font))
    gap,step,fx,fy=struct.unpack_from('>hhHH',a,pos-8)
    if r['id'] in TIGHT:gap=0
    tr=validate(r)
    if r['id'] in JOURNAL:tr=tr.replace('\n',' ')
    # Protect plural branches and the embedded font-size command sequence.
    tr=PLURAL.sub(lambda m:m[0].replace(' ','\t'),tr)
    tr=re.sub(r'\x1bCD\[5\].*?\x1bCU\[5\]',lambda m:m[0].replace(' ','\t'),tr)
    lines=[]
    for paragraph in tr.split('\n'):
        line=''
        for word in paragraph.split(' '):
            word=word.replace('\t',' ')
            trial=(line+' '+word if line else word)
            if line and width(trial,fx,gap)>w:
                lines.append(line);line=word
            else:line=trial
        lines.append(line)
    raw='\n'.join(lines)
    assert raw.replace('\n',' ')==tr.replace('\t',' ').replace('\n',' ')
    assert max(width(x,fx,gap) for x in lines)<=w and fy+max(0,step)*(len(lines)-1)+(10 if '\x1bFY' in raw else 0)<=h,(r['id'],w,h,len(lines),raw)
    return raw.encode('ascii')

TIGHT={'0011','0160','0161'}
JOURNAL={'0255','0296','0308','0309','0315','0316','0326','0350','0353'}
def groups():
    by=defaultdict(dict)
    with (G/'ceviri/gameplay_blo.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if r['status']!='verified_blo_tr':continue
            for ref in r['refs'].split('|'):
                name,o,font,loc=ref.split(':')
                assert re.fullmatch(r'eng_blo/[\w.]+\.blo',name) and int(o,16) not in by[name]
                by[name][int(o,16)]=(r,font,loc)
    assert sum(map(len,by.values()))==173, 'Incomplete extended scope'
    assert JOURNAL<={r['id'] for group in by.values() for r,_,_ in group.values()}
    return by

def extend(target,legacy):
    root=target/'files'/PREFIX
    arc=root/'archives/blo__eng.arc';data=bytearray(arc.read_bytes())
    index=archive('eng');by=groups()
    for name,edits in by.items():
        out=root/'screen'/name
        a=(S/'screen'/name).read_bytes()
        b=out.read_bytes() if name in legacy else a
        native={o:(ft,v) for o,ft,v in records(a)}
        if name in index:
            offset,orig=index[name]
            assert a==orig and data[offset:offset+len(a)]==b
        for pos,(r,font,loc) in sorted(edits.items(),reverse=True):
            assert loc==(f'arc@{offset+pos:x}' if name in index else 'loose-only')
            old=bytes.fromhex(r['source_hex'])
            assert native[pos]==(font,old)
            end=(pos+5+len(old))&~3
            assert a[pos:end]==b[pos:end] and not any(a[pos+2+len(old):end])
            assert int.from_bytes(a[end:end+2],'big') in (0,1,2,16,17,18,19)
            raw=layout(r,a,pos,font)
            if r['id'] in TIGHT:b=b[:pos-8]+bytes(2)+b[pos-6:]
            b=b[:pos]+struct.pack('>H',len(raw))+raw+bytes(-(pos+2+len(raw))%4)+b[end:]
        assert b.rstrip(b'\0').endswith(b'\x02') and len(b.rstrip(b'\0'))+6<=len(a),(name,len(a),len(b.rstrip(b'\0')))
        b=b.rstrip(b'\0').ljust(len(a),b'\0')
        out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b)
        if name in index:data[offset:offset+len(a)]=b
    arc.write_bytes(data)
    print('Extended BLO',len(by),'files',sum(map(len,by.values())),'panes')



