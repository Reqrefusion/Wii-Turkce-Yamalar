"""RTZP08 bağımsız RFNT çözümleyici: ortak üretici kullanılmaz."""
from pathlib import Path
import csv,struct
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RTZP08/kaynak/DATA/files'
DST=ROOT/'yama/riivolution/RTZP08/files'
TR="çÇğĞıİöÖşŞüÜ"
def u16(b,p):return int.from_bytes(b[p:p+2],"big")
def u32(b,p):return int.from_bytes(b[p:p+4],"big")
def font(raw):
    assert raw[:4]==b"RFNT" and u32(raw,8)==len(raw)
    cmap={};p=u16(raw,12);blks={}
    for _ in range(u16(raw,14)):
        tag=raw[p:p+4];n=u32(raw,p+4);assert n>=8 and p+n<=len(raw)
        blks.setdefault(tag,[]).append(p)
        if tag==b"CMAP":
            lo,hi,method=u16(raw,p+8),u16(raw,p+10),u16(raw,p+12)
            if method==0:pairs=[(c,u16(raw,p+20)+c-lo) for c in range(lo,hi+1)]
            elif method==1:pairs=[(c,u16(raw,p+20+2*(c-lo))) for c in range(lo,hi+1)]
            else:
                assert method==2
                count=u16(raw,p+20);assert 22+4*count<=n
                pairs=[(u16(raw,p+22+4*i),u16(raw,p+24+4*i)) for i in range(count)]
                assert all(lo<=c<=hi for c,g in pairs)
            for c,g in pairs:
                if g!=65535:cmap.setdefault(c,g)
        p+=n
    assert p==len(raw)
    # Follow the actual linked CMAP chain, not just a magic scan.
    finf=blks[b"FINF"][0]
    chain=set();off=u32(raw,finf+24)-8
    while off>=0:
        assert off in blks[b"CMAP"] and off not in chain
        chain.add(off);nxt=u32(raw,off+16);off=nxt-8 if nxt else -1
    assert chain==set(blks[b"CMAP"])
    t=blks[b"TGLP"][0]
    cw,ch=raw[t+8:t+10];sheet_size=u32(raw,t+12)
    sheets,fmt,cols,rows,tw,th=struct.unpack_from(">6H",raw,t+16);ptr=u32(raw,t+28)
    widths={}
    for w in blks[b"CWDH"]:
        lo,hi=u16(raw,w+8),u16(raw,w+10)
        for g in range(lo,hi+1):widths[g]=raw[w+16+(g-lo)*3:w+19+(g-lo)*3]
    def glyph(g):
        sheet,rem=divmod(g,cols*rows);x0=1+(rem%cols)*(cw+1);y0=1+(rem//cols)*(ch+1)
        assert sheet<sheets and x0+cw<=tw and y0+ch<=th and g in widths
        val=[]
        for y in range(y0,y0+ch):
            for x in range(x0,x0+cw):
                base=ptr+sheet*sheet_size
                if fmt==0:
                    a=base+((y//8)*(tw//8)+x//8)*32+(y%8)*4+(x%8)//2
                    val.append((raw[a]>>4) if x%2==0 else raw[a]&15)
                elif fmt in (1,2):
                    a=base+((y//4)*(tw//8)+x//8)*32+(y%4)*8+x%8
                    val.append(raw[a])
                else:
                    assert fmt==3
                    a=base+((y//4)*(tw//4)+x//4)*32+(y%4)*8+(x%4)*2
                    val.extend(raw[a:a+2])
        return widths[g],bytes(val)
    return cmap,glyph

def check_fonts():
    path='Message/Font/UNBlew.brfnt'
    a,ag=font((SRC/path).read_bytes());b,bg=font((DST/path).read_bytes())
    slots=dict(zip('ğĞıİşŞ','åÅìÌñÑ'))
    assert a==b and (SRC/path).stat().st_size==(DST/path).stat().st_size
    for cp,gid in a.items():
        if chr(cp) not in slots.values():assert ag(gid)==bg(gid)
    from font_work import mask
    import os
    for ch,base in zip('ğĞıİşŞ','gGiIsS'):
        glyph=bg(b[ord(slots[ch])]);ref=ag(a[ord(base)])
        assert glyph[0]==ref[0] and glyph[1]!=ref[1] and len(set(glyph[1]))>1
        if ch in 'ğĞıİ' and os.environ.get('RTZP08_FONT_MODE')!='generated':
            assert glyph[1]==mask(ch)
    rows=list(csv.DictReader((ROOT/'ceviri/msbt/RTZP08.csv').open(encoding='utf-8-sig',newline='')))
    used={ord(c) for r in rows for c in (r['TR'] if r['TR'].strip() else r['EN']) if c not in '\r\n\t\u3000'}
    assert not used.intersection(map(ord,slots.values()))
    assert used<=set(b)|set(map(ord,slots))
    print('UNBlew.brfnt: 6 Türkçe hücre, diğer glifler ve dosya boyutu korundu')
if __name__=='__main__':check_fonts()
