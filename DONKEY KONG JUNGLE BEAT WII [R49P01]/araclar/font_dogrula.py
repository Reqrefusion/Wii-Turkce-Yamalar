#!/usr/bin/env python3
"""Parse generated BRFNT directly; check the original glyphs and all Turkish additions."""
import argparse
import csv
import io
import re
import struct
from pathlib import Path
from hashlib import sha256
import yama_uret as g

TARGETS = dict(zip("çÇğĞıİöÖşŞüÜ","cCgGiIoOsSuU"))
NAMES = {"menufont48.brfnt","messagefont28.brfnt","messagefontsimple28.brfnt"}

def u16(b,p):return struct.unpack_from(">H",b,p)[0]
def u32(b,p):return struct.unpack_from(">I",b,p)[0]

def archive(b):
    d=g.yaz0_ac(b) if b[:4]==b"Yaz0" else b
    assert d[:4]==b"RARC"
    assert len(d)==u32(d,4)
    data=32+u32(d,12)
    count=u32(d,40)
    ent=32+u32(d,44)
    st=32+u32(d,52)
    files={}
    for p in range(ent,ent+20*count,20):
        if u16(d,p)==0xffff:continue
        name=st+u16(d,p+6)
        name=d[name:d.index(b"\0",name)].decode("ascii")
        pos=data+u32(d,p+8); size=u32(d,p+12)
        assert name not in files and pos+size<=len(d)
        files[name]=d[pos:pos+size]
    return files

class RawFont:
    def __init__(self,b):
        self.b=b
        assert b[:4]==b"RFNT" and u32(b,8)==len(b)
        count=u16(b,14); p=u16(b,12)
        self.blocks={}
        for _ in range(count):
            size=u32(b,p+4)
            assert size>=8 and p+size<=len(b)
            self.blocks[p]=(b[p:p+4],size)
            p+=size
        assert p==len(b)
        cmaps={p for p,(tag,size) in self.blocks.items() if tag==b"CMAP"}
        t=next(p for p,(tag,size) in self.blocks.items() if tag==b"TGLP")
        c=next(p for p,(tag,size) in self.blocks.items() if tag==b"CWDH")
        finf=next(p for p,(tag,size) in self.blocks.items() if tag==b"FINF")
        assert tuple(u32(b,finf+k)-8 for k in (16,20,24))[:2]==(t,c)
        self.cwdh=c
        self.first,self.last=struct.unpack_from(">HH",b,c+8)
        self.cw,self.ch,self.base,self.maxcw=struct.unpack_from(">4B",b,t+8)
        self.sheet_size=u32(b,t+12)
        self.sheets,self.fmt,self.rows,self.cols,self.tw,self.th,self.ptr=struct.unpack_from(">6HI",b,t+16)
        self.per=self.rows*self.cols
        assert self.last<self.per*self.sheets
        self.cmap={}; seen=set()
        off=u32(b,finf+24)-8
        while off>=0:
            assert off in cmaps and off not in seen
            seen.add(off); size=self.blocks[off][1]
            lo,hi,kind=struct.unpack_from(">HHH",b,off+8)
            if kind==0:
                start=u16(b,off+20)
                pairs=[(code,start+code-lo) for code in range(lo,hi+1)]
            elif kind==1:
                assert 20+2*(hi-lo+1)<=size
                pairs=[(code,u16(b,off+20+2*(code-lo))) for code in range(lo,hi+1)]
            elif kind==2:
                n=u16(b,off+20)
                assert 22+4*n<=size
                pairs=[struct.unpack_from(">HH",b,off+22+4*i) for i in range(n)]
                assert pairs==sorted(pairs) and len({code for code,gid in pairs})==n
                assert all(lo<=code<=hi for code,gid in pairs)
            else:
                raise ValueError(kind)
            for code,gid in pairs:
                if gid==0xffff:continue
                assert self.first<=gid<=self.last
                if code in self.cmap:assert self.cmap[code]==gid
                self.cmap[code]=gid
            nxt=u32(b,off+16)
            off=nxt-8 if nxt else -1
        assert seen==cmaps and nxt==0
    def metric(self,gid):
        return struct.unpack_from(">bBB",self.b,self.cwdh+16+3*(gid-self.first))
    def pixels(self,gid):
        sheet,slot=divmod(gid,self.per)
        # TGLP's first horizontal cell dimension is the count named rows by NW4R.
        x0=1+(slot%self.rows)*(self.cw+1)
        y0=1+(slot//self.rows)*(self.ch+1)
        assert x0+self.cw<=self.tw and y0+self.ch<=self.th
        out=[]
        for y in range(y0,y0+self.ch):
            for x in range(x0,x0+self.cw):
                off=self.ptr+sheet*self.sheet_size
                if self.fmt==0:
                    off+=((y//8)*(self.tw//8)+x//8)*32+(y%8)*4+(x%8)//2
                    out.append((self.b[off]>>(4 if x%2==0 else 0))&15)
                elif self.fmt==2:
                    off+=((y//4)*(self.tw//8)+x//8)*32+(y%4)*8+x%8
                    out.append(self.b[off])
                else:raise ValueError(self.fmt)
        return bytes(out)

def verify(source, patched, used):
    before,after=archive(source),archive(patched)
    assert before.keys()==after.keys() and NAMES<=before.keys()
    generated=0
    for name in sorted(before):
        if name not in NAMES:
            assert before[name]==after[name]
            continue
        a,b=RawFont(before[name]),RawFont(after[name])
        from font_varliklari import verify as verify_assets
        assert verify_assets(before[name],after[name],name)>0
        assert (a.cw,a.ch,a.fmt,a.rows,a.cols,a.ptr,a.sheet_size,a.first)==(b.cw,b.ch,b.fmt,b.rows,b.cols,b.ptr,b.sheet_size,b.first)
        assert b.sheets>=a.sheets and b.last>=a.last
        protected={chr(code) for code in a.cmap}
        assert all(b.cmap.get(code)==gid for code,gid in a.cmap.items())
        for c in protected:
            if ord(c) not in a.cmap:continue
            gid=a.cmap[ord(c)]
            assert b.cmap[ord(c)]==gid and a.metric(gid)==b.metric(gid) and a.pixels(gid)==b.pixels(gid),(name,c)
        for c,base in TARGETS.items():
            gid=b.cmap[ord(c)]; pixels=b.pixels(gid)
            assert any(pixels),(name,c,"blank")
            if ord(c) not in a.cmap:
                generated+=1
                basegid=a.cmap[ord(base)]
                # Native editable CWDH metrics are checked against the asset plan above.
                src_pixels=a.pixels(basegid)
                assert pixels!=src_pixels,(name,c,"same as base")
                if b.fmt==2:
                    assert any(x>>4 for x in pixels) and any(x&15 for x in pixels)
                    assert bytes(x>>4 for x in pixels)!=bytes(x>>4 for x in src_pixels)
                    assert bytes(x&15 for x in pixels)!=bytes(x&15 for x in src_pixels)
        print(name, len(a.cmap), "->",len(b.cmap), "CMAP; tüm 12 Türkçe harf, metrik ve pikseller OK")
    print("HATA 0 |",generated,"yeni glif | 3 font | diğer RARC girdileri özgün")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,default=g.KAYNAK)
    ap.add_argument("--output",type=Path,default=g.FILES)
    args=ap.parse_args()
    rows=list(csv.DictReader(io.StringIO(g.CSV.read_text(encoding="utf-8-sig"),newline="")))
    used=set().union(*(set(re.sub(r"\[\[\d+\]\]","",r["TR"])) for r in rows))-set("\n\r")
    for d in g.DILLER:
        print(d)
        verify((args.source/d/"LayoutData/Font.arc").read_bytes(),(args.output/d/"LayoutData/Font.arc").read_bytes(),used)
