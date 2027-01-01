import csv,struct
from pathlib import Path
REL='_Res/Language/English.txt'
def make(root):
    src=Path.home()/'AppData/Local/Temp/opencode/wii/R2KP54/char_audit/files'/REL
    data=src.read_bytes();n=struct.unpack_from('>H',data)[0]
    v=data[2:].decode('utf-16-be').split('\0')
    assert n==2353 and len(v)==4*n+2
    with (root/'ceviri/menu.csv').open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    lookup={r['EN']:r['TR'] for r in rows}
    assert len(lookup)==len(rows) and set(lookup)<=set(v[2::4])
    for i in range(0,n*4,4):
        assert v[i].startswith('#') and not v[i+3]
        orig=v[i+2]
        if orig not in lookup:continue
        tr=lookup[orig]
        assert tr and '\0' not in tr and len(tr)<=max(len(orig),int(v[i+1])),(orig,tr)
        v[i+2]=tr.translate(str.maketrans('ğĞıİşŞ','gGiIsS'))
    return data[:2]+'\0'.join(v).encode('utf-16-be')
