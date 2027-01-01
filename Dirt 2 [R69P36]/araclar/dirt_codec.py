"""DiRT 2 native UI chunk / text table reader."""
from pathlib import Path
import struct as s
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\R69P36\source\DATA\files\UI')
ROOT=Path(__file__).resolve().parent.parent
def chunks(d):
    pos=0;out=[]
    while pos<len(d):
        tag,size,n,magic=s.unpack_from('>4sIII',d,pos);assert magic==0x44332211 and size%64==0 and n<=size-16 and pos+size<=len(d)
        out.append((tag,d[pos+16:pos+16+n],d[pos+16+n:pos+size]));pos+=size
    return out
def texts(b):
    n=s.unpack_from('>I',b,8)[0];rows=[]
    for i in range(n):
        k,o=s.unpack_from('>II',b,12+i*8)
        assert 12+n*8<=o<len(b)
        end=b.index(0,o);t=b[o:end].decode('utf-8')
        rows.append((k,o,t))
    # Some source tables contain duplicate hashes; preserve physical order.
    return rows
def parse(p):
    return {k:t for tag,b,padding in chunks(p.read_bytes()) if tag==b'TEXT' for k,o,t in texts(b)}

