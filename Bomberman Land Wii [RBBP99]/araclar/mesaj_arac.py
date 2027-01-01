"""Bomberman özel glif-kodlu mesajları. DIG ve iç wrapper keşfi, yerel dil karşılaştırması."""
from pathlib import Path
import struct,csv,collections,hashlib
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBBP99/digscan/DATA/files'
def entries(p):
    d=p.read_bytes();out={}
    for i in range(struct.unpack_from('>I',d)[0]*128):
        a,s,c,z=struct.unpack_from('>4I',d,i*16)
        if not a:continue
        for j in range(c):
            t,l,o,z=struct.unpack_from('>4I',d,a*2048+j*16)
            if o+l>s*2048:raise ValueError('DIG entry bounds')
            out[i,j]=d[a*2048+o:a*2048+o+l]
    return out
def children(b):
    if len(b)<12:return None
    n=struct.unpack_from('>I',b)[0]
    if not 1<=n<=512 or 4+8*n>len(b):return None
    items=[struct.unpack_from('>II',b,i*8+4) for i in range(n)]
    if not all(off>=4+8*n and off+ln<=len(b) and (i==0 or off>=items[i-1][0]+items[i-1][1]) for i,(off,ln) in enumerate(items)):return None
    return [b[o:o+l] for o,l in items]
def walk(b,path=(),depth=0):
    yield path,b
    if depth>6:return
    items=children(b)
    if items:
        for i,x in enumerate(items):yield from walk(x,path+(i,),depth+1)
def msg(b):
    if len(b)<8:return None
    n=struct.unpack_from('>I',b)[0]
    if not 1<=n<=20000 or 4+4*n>len(b):return None
    offs=struct.unpack_from('>'+str(n)+'I',b,4)
    if offs[0]!=4+4*n or any(o%2 for o in offs) or any(y<x for x,y in zip(offs,offs[1:])) or offs[-1]>=len(b):return None
    ends=offs[1:]+(len(b),)
    if all(y>=x+2 and b[y-2:y]==b'\x80\x00' for x,y in zip(offs,ends)):
        return [struct.unpack('>'+str((y-x)//2)+'H',b[x:y]) for x,y in zip(offs,ends)]
def font(b):
    if len(b)<24 or b[:4]!=bytes.fromhex('00010000'):return None
    n,w,h,cw,ch=struct.unpack_from('>5H',b,4)
    if not(1<=n<=4000 and 16+8*n<=len(b) and 2<=cw<=64 and cw<=w<=4096 and ch<=h<=4096):return None
    vals=[struct.unpack_from('>4H',b,16+i*8) for i in range(n)]
    if [x[0] for x in vals]!=list(range(n)):return None
    return {i:ch for i,ch,w,x in vals}
def archive(name):
    alln={loc+path:buf for loc,b in entries(SOURCE/name).items() for path,buf in walk(b)}
    fonts={k:v for k,b in alln.items() if (v:=font(b))}
    msgs={k:v for k,b in alln.items() if (v:=msg(b))}
    candidates={}
    for k,rows in msgs.items():
        if len(k)>2 and k[:-1]+(1,) in fonts:candidates[k]=k[:-1]+(1,)
        else:
            options=[p for p in fonts if p[:2]==k[:2]]
            if options:
                options.sort(key=lambda p:sum(a==b for a,b in zip(p,k)),reverse=True);candidates[k]=options[0]
    return alln,fonts,msgs,candidates
def decoded(row,mp):
    s=[]
    for v in row:
        ch=mp.get(v)
        if ch is None or 0xd800<=ch<=0xdfff or ch<32 or ch==127:
            s.append(f'[[{v:04X}]]')
        elif ch==0xfffd:s.append(f'[[{v:04X}]]')
        else:s.append(chr(ch))
    return ''.join(s)
def analyze():
    packs=[archive('cddata'+(str(i) if i else '')+'.dig') for i in range(3)]
    # Raw table copies use exactly the same glyph streams as a table packaged with its own font.
    known=collections.defaultdict(list)
    for i,(alln,fonts,msgs,maps) in enumerate(packs):
        for k,fp in maps.items():known[alln[k]].append((i,fp))
    for i,(alln,fonts,msgs,maps) in enumerate(packs):
        print('ARCHIVE',i,'fonts',len(fonts),'tables',len(msgs))
        for k,rows in msgs.items():
            if k in maps:continue
            if alln[k] in known:
                j,fp=known[alln[k]][0];print('COPY',k,'map',j,fp,len(rows),'sample',decoded(rows[0],packs[j][1][fp])[:80])
            else:
                print('UNMATCHED',k,len(rows),'max',max(v for row in rows for v in row if v<0x8000),'first',rows[:1])
        for k,fp in maps.items():
            mp=fonts[fp];bad=sum(v<0x8000 and v not in mp for row in msgs[k] for v in row)
            if bad:print('BAD',k,fp,bad)
if __name__=='__main__':analyze()
