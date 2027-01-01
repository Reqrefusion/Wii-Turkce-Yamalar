"""Independent RFNT/U8 font-content verifier; no BRFNT helper used."""
from __future__ import annotations
import struct
TR="çÇğĞıİöÖşŞüÜ"
def u16(b,p):return int.from_bytes(b[p:p+2],"big")
def u32(b,p):return int.from_bytes(b[p:p+4],"big")
def members(raw):
    assert raw[:4]==b"U\xaa8-"
    root=u32(raw,4);n=u32(raw,root+8);sb=root+12*n
    result={}
    for i in range(n):
        p=root+12*i
        if raw[p]!=0:continue
        nameoff=int.from_bytes(raw[p+1:p+4],"big")
        name=raw[sb+nameoff:raw.index(0,sb+nameoff)].decode("latin1")
        off,size=u32(raw,p+4),u32(raw,p+8)
        assert off+size<=len(raw) and name not in result
        result[name]=raw[off:off+size]
    return result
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
def verify(original,patched,used):
    om,og=font(original);pm,pg=font(patched)
    protected=(set(map(ord,used))|set(range(32,127))|set(map(ord,TR)))&om.keys()
    assert all(pm.get(c)==om[c] for c in protected),'original protected CMAP changed'
    assert all(og(om[c])==pg(pm[c]) for c in protected),'protected metric/pixel changed'
    for ch in TR:
        assert ord(ch) in pm,('missing',ch)
        g=pm[ord(ch)];m,pix=pg(g);assert m[1] and any(pix),('empty',ch)
        if ord(ch) not in om:
            base={"ğ":"g","Ğ":"G","ı":"i","İ":"I","ş":"s","Ş":"S","ç":"c","Ç":"C","ö":"o","Ö":"O","ü":"u","Ü":"U"}[ch]
            oldm,oldpx=og(om[ord(base)])
            assert m==oldm and pix!=oldpx,('bad metric or duplicate base',ch)
    print('12/12 TR; protected cmap, metric and raw pixel',len(protected),'original cmap',len(om),'patched',len(pm))
def verify_archive(original,patched,name,used):
    a,b=members(original),members(patched)
    assert a.keys()==b.keys()
    assert all(a[k]==b[k] for k in a if k!=name),'other archive member changed'
    verify(a[name],b[name],used)
    from font_varliklari import verify as verify_asset,plans,sha
    assert sha(original)==plans()[name]["source_u8_sha256"] and verify_asset(a[name],b[name],name)==6

def main():
    import csv,yama_uret as g
    from pathlib import Path
    source=Path.home()/"AppData/Local/Temp/opencode/wii/SUPP01/kaynak/DATA/files/system/window/text_box.arc.lz"
    rows=list(csv.DictReader(g.CSV.open(encoding="utf-8-sig",newline="")))
    used=set(ch for r in rows for ch in r["TR"])-{"\n","\r","\t"}
    orig=g.lz77.ac(source.read_bytes())
    patch=g.lz77.ac((g.RI_KLASOR/"files/system/window/text_box.arc.lz").read_bytes())
    verify_archive(orig,patch,"wbf1.brfnt",used)
    print("HATA0")
if __name__=="__main__":main()
