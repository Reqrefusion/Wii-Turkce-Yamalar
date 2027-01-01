"""Editable native I4 masks; only the six added Turkish glyphs, never a source atlas."""
from pathlib import Path
import json, hashlib
from hashlib import sha256
BASE=Path(__file__).resolve().parents[1]/"varliklar/font"

def pgm(path,w,h):
    tokens=" ".join(line.split("#",1)[0] for line in path.read_text(encoding="ascii").splitlines()).split()
    assert tokens[:4]==["P2",str(w),str(h),"15"],path
    data=bytes(map(int,tokens[4:]))
    assert len(data)==w*h and max(data)<=15 and any(data),path
    return data

def load(raw,original,extended,start,aliases):
    plan=json.loads((BASE/"plan.json").read_text(encoding="utf-8"))
    assert plan["schema"]==1 and plan["source_sha256"]==sha256(raw).hexdigest()
    assert plan["geometry"]=={k:getattr(extended,k) for k in plan["geometry"]}
    records=plan["glyphs"]
    assert [(r["codepoint"],r["alias_codepoint"]) for r in records]==[(ord(c),ord(a)) for c,a in aliases.items()]
    for i,r in enumerate(records):
        c=chr(r["codepoint"]); gid=start+i; agid=original.cmap[r["alias_codepoint"]]
        assert ord(c) not in original.cmap and r["gid"]==gid and r["alias_gid"]==agid
        assert r["roi"]==list(extended.hucre(gid)) and r["alias_roi"]==list(extended.hucre(agid))
        assert r["mask"]==f"U+{ord(c):04X}.pgm"
        metrics=tuple(r["metrics"]); assert len(metrics)==3 and -128<=metrics[0]<=127 and 0<=metrics[1]<=extended.cw and 1<=metrics[2]<=255
        pix=pgm(BASE/r["mask"],extended.cw,extended.ch)
        yield c,gid,metrics,[[list(pix[y:y+extended.cw]) for y in range(0,len(pix),extended.cw)]]

def verify(source,patched):
    # Independent RFNT reader and per-pixel byte addresses, without the producer's Font class.
    from font_dogrula import RawFont
    src,out=RawFont(source),RawFont(patched)
    plan=json.loads((BASE/"plan.json").read_text(encoding="utf-8"))
    assert sha256(source).hexdigest()==plan["source_sha256"] and src.fmt==out.fmt==0
    def roi(gid):
        sheet,slot=divmod(gid,out.per)
        return [sheet,1+(slot%out.rows)*(out.cw+1),1+(slot//out.rows)*(out.ch+1)]
    touched=set(); expected_codes={}
    for r in plan["glyphs"]:
        cp,acp=r["codepoint"],r["alias_codepoint"]
        gid,agid=r["gid"],r["alias_gid"]
        assert cp not in src.cmap and src.cmap[acp]==agid and out.cmap[cp]==gid and out.cmap[acp]==agid
        assert r["roi"]==roi(gid) and r["alias_roi"]==roi(agid)
        pixels=pgm(BASE/r["mask"],out.cw,out.ch)
        assert out.pixels(gid)==out.pixels(agid)==pixels and out.metric(gid)==out.metric(agid)==tuple(r["metrics"])
        expected_codes[cp]=gid
        for g in [gid,agid]:
            sn,x0,y0=roi(g)
            for y in range(y0,y0+out.ch):
                for x in range(x0,x0+out.cw):
                    off=sn*out.sheet_size+((y//8)*(out.tw//8)+x//8)*32+(y%8)*4+(x%8)//2
                    touched.add((off,x%2))
    assert out.cmap==dict(src.cmap,**{})|expected_codes
    assert len(src.cmap)==575 and len(expected_codes)==6
    aliases={r["alias_codepoint"] for r in plan["glyphs"]}
    for cp,gid in src.cmap.items():
        if cp not in aliases: assert src.pixels(gid)==out.pixels(gid) and src.metric(gid)==out.metric(gid)
    # Entire original texture, including unmapped slots and padding: only the 12 exact native ROIs may differ.
    assert src.sheets==out.sheets and src.sheet_size==out.sheet_size and src.tw==out.tw and src.th==out.th
    old=source[src.ptr:src.ptr+src.sheets*src.sheet_size]; new=patched[out.ptr:out.ptr+out.sheets*out.sheet_size]
    for i,(a,b) in enumerate(zip(old,new)):
        if (a>>4)!=(b>>4): assert (i,0) in touched
        if (a&15)!=(b&15): assert (i,1) in touched
    print("VARLIK HATA 0 | 6 editable I4 glyph masks + 6 CP1252 copies; non-target source pixels preserved")
