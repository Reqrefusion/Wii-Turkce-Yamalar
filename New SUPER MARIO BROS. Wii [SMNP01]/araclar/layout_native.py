"""Source-bound, in-place native BRLYT default text patch. No layouts or animation resizing."""
import csv,struct,hashlib
from collections import defaultdict
from pathlib import Path
from ui_native import u8_entries
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SMNP01/layout-audit/files'
def build_layout(out):
    groups=defaultdict(list)
    with (ROOT/'ceviri/layout_defaults.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f): groups[r['arc']].append(r)
    total=0
    for path,rows in groups.items():
        original=(SOURCE/path).read_bytes()
        assert all(hashlib.sha256(original).hexdigest()==r['sha256'] for r in rows)
        data=bytearray(original);members=u8_entries(original)
        for member in {r['member'] for r in rows}:
            _,start,length=members[member]
            b=original[start:start+length]
            assert b[:8]==b'RLYT\xfe\xff\x00\x0a' and struct.unpack_from('>I',b,8)[0]==len(b)
            tags={r['pane']:r for r in rows if r['member']==member}
            pos=16
            while pos<len(b):
                tag,size=struct.unpack_from('>4sI',b,pos)
                assert size>=8 and pos+size<=len(b)
                if tag==b'txt1':
                    pane=b[pos+12:pos+28].split(b'\0')[0].decode('ascii')
                    if pane in tags:
                        r=tags.pop(pane);cap,used=struct.unpack_from('>HH',b,pos+76);off=struct.unpack_from('>I',b,pos+88)[0]
                        assert off==116 and used<=cap<=size-off
                        old=b[pos+off:pos+off+used]
                        assert old==(r['EN']+'\0').encode('utf-16be') and not any(b[pos+off+used:pos+size])
                        new=(r['TR']+'\0').encode('utf-16be')
                        assert '\0' not in r['TR'] and len(new)<=size-off and r['TR'].count('\n')==r['EN'].count('\n')
                        struct.pack_into('>HH',data,start+pos+76,max(cap,len(new)),len(new))
                        data[start+pos+off:start+pos+size]=new.ljust(size-off,b'\0')
                        total+=1
                pos+=size
            assert not tags
        target=out/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    print('BRLYT native defaults',total,'panes',len(groups),'FST')
