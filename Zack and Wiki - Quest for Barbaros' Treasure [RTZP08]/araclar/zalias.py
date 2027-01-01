import brfnt_tr as gfx
SLOTS=dict(zip("ğĞıİşŞ","åÅìÌñÑ"))
def encode(texts):
    assert all(not set(s)&set(SLOTS.values()) for s in texts)
    return [s.translate(str.maketrans(SLOTS)) for s in texts]
def pack(raw,expanded):
    a=gfx.Font(raw);b=gfx.Font(expanded)
    for ch,slot in SLOTS.items():
        gid=a.gid(slot)
        assert [c for c,g in a.cmap.items() if g==gid]==[ord(slot)]
        glyph=gfx.turkce_glif_planes(a)[ch] if ch in "şŞ" else gfx.glyph_planes(b,b.gid(ch))
        gfx.write_planes(a,gid,glyph)
        a.metrik_yaz(gid,b.metrik(b.gid({'ş':'s','Ş':'S'}.get(ch,ch))))
    a.f[a.ptr:a.ptr+len(a.tex)]=a.tex
    assert len(a.f)==len(raw)
    return bytes(a.f)

