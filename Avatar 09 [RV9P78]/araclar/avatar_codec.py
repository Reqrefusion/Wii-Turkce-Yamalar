"""THQ/Blitz pack + native UTF-8 STR archive. Local source only."""
from pathlib import Path
import struct as s,zlib
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RV9P78/source/DATA/files'
def align(n,a=2048):return (n+a-1)//a*a
def pak(d):
    magic,ver,base,hs,ts,n=s.unpack_from('>4s5I',d)
    assert magic==b'pack' and ver==2 and base==2048 and ts==24*n
    rows=[]
    for i in range(n):
        at=base+24*i;off,raw,c,k,tm,codec=s.unpack_from('>5I4s',d,at)
        ss=base+ts+k;name=d[ss:d.index(0,ss)].decode('ascii')
        assert off%2048==0 and off+c<=len(d)
        rows.append((name,at,off,raw,c,codec))
    return rows
def data(d,row):
    name,at,off,raw,c,codec=row
    b=d[off:off+c]
    if codec==b'zlib':b=zlib.decompress(b)
    else:assert raw==c,(name,codec)
    assert len(b)==raw,(name,len(b),raw)
    return b
def strtab(b):
    assert b[:4]==b'bats';table,count=s.unpack_from('<II',b,4);at=12+12*count
    tag,n=s.unpack_from('<4sI',b,at);assert tag==b'srts'
    base=at+8;payload=b[base:base+n];end=align(base+n,4);assert b[end:end+4]==b'sdns'
    rows=[]
    for j in range(count):
        key,off,flags=s.unpack_from('<III',b,12+12*j)
        e=payload.index(0,off);en=payload[off:e].decode('utf8')
        rows.append((key,off,flags,en,12+12*j))
    assert sorted(r[1] for r in rows)==[i for i in range(len(payload)) if i==0 or payload[i-1]==0]
    return rows,at,end
def textpatch(b,lookup):
    rows,at,end=strtab(b);head=bytearray(b[:at+8]);payload=bytearray()
    for key,off,flags,en,r in sorted(rows,key=lambda x:x[1]):
        s.pack_into('<I',head,r+4,len(payload));payload+=lookup[en].encode('utf8')+b'\0'
    s.pack_into('<I',head,at+4,len(payload));out=head+payload;out+=bytes(align(len(out),4)-len(out));out+=b[end:]
    new,_,_=strtab(out)
    assert [(x[0],x[2],x[3]) for x in new]==[(x[0],x[2],lookup[x[3]]) for x in rows]
    return bytes(out)
