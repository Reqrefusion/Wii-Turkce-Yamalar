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

def u16(b,p):return struct.unpack_from(">H",b,p)[0]
def u32(b,p):return struct.unpack_from(">I",b,p)[0]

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
        assert seen==cmaps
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



def verify(source,patched):
    a,b=RawFont(source),RawFont(patched)
    assert (a.cw,a.ch,a.fmt,a.rows,a.cols,a.ptr,a.sheet_size,a.first)==(b.cw,b.ch,b.fmt,b.rows,b.cols,b.ptr,b.sheet_size,b.first)
    assert b.sheets>=a.sheets and b.last>=a.last
    for cp,gid in a.cmap.items():
        assert b.cmap[cp]==gid and a.metric(gid)==b.metric(gid) and a.pixels(gid)==b.pixels(gid),hex(cp)
    diff={}
    for c,base in TARGETS.items():
        gid=b.cmap[ord(c)];pix=b.pixels(gid)
        assert any(pix)
        if ord(c) not in a.cmap:
            sg=a.cmap[ord(base)]
            assert b.metric(gid)==a.metric(sg)
            src=a.pixels(sg)
            assert pix!=src
            diff[c]=sum(x!=y for x,y in zip(pix,src))
    assert len(diff)==6
    import os
    if os.environ.get("R9IP01_FONT_MODE")!="generated":
        from font_work import validate
        validate(source,patched)
    print("HATA 0 |",len(a.cmap),"özgün eşleme/metrik/piksel birebir |",len(diff),"yeni glif | ı/i piksel farkı",diff["ı"],"| 12 Türkçe harf")

if __name__=="__main__":
    src=g.KAYNAK/"DATA/files/pikmin12/EngEU/font/pikmin12.brfnt"
    raw=src.read_bytes()
    base=g.YAMA/"riivolution"/g.ID6/"files/pikmin12"
    outputs=[(base/d/"font/pikmin12.brfnt").read_bytes() for d in g.DILLER]
    assert len(set(outputs))==1
    verify(raw,outputs[0])
    print("5/5 dil fontu eşit")
