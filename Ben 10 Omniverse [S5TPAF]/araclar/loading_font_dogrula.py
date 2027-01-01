"""Validate the native legal/loading font separately from the GAM copy."""
import struct,hashlib
from loc_codec import ROOT,unpack,chunks
from font_tr import TURKISH,ALIASES,ADDED,crop
REL='files/LoadingScreens/0000000100000001.ls'
def check(out_root,original_gam,new_gam):
    source=(ROOT/REL).read_bytes()
    assert hashlib.sha256(source).hexdigest()=='14f80552150cec7989df94193e7e7f64bdbdfc9149956526d68ad8e01605f3d2'
    patched=(out_root/REL).read_bytes()
    before=unpack(source);after=unpack(patched);assert len(before)==len(after)==805480
    assert before[0x2138:0x2149]==original_gam[0x7980:0x7991]
    assert before[0x2149:0x42149]==original_gam[0x7991:0x47991]
    assert before[0x421d4:0x421d8+196*13]==original_gam[0x47a1c:0x47a20+196*13]
    assert after[0x2149:0x42149]==new_gam[0x7991:0x47991]
    assert after[0x421d4:0x421d8+196*13]==new_gam[0x47a1c:0x47a20+196*13]
    alpha=0x22149;plane=0x20000;glyph=0x421d8;count=196;wire=13
    assert before[:alpha]==after[:alpha] and before[alpha+plane:glyph]==after[alpha+plane:glyph] and before[glyph+count*wire:]==after[glyph+count*wire:]
    def tab(d):
        assert struct.unpack_from('>I',d,glyph-4)[0]==count
        rr=[struct.unpack_from('>3H7B',d,glyph+i*wire) for i in range(count)]
        assert all(a[0]<b[0] for a,b in zip(rr,rr[1:]))
        return {r[0]:r for r in rr}
    a,b=tab(before),tab(after);assert set(b)==(set(a)-set(ALIASES))|ADDED
    for k,r in a.items():
        if k not in ALIASES:assert b[k]==r
        assert crop(before[alpha:alpha+plane],r)==crop(after[alpha:alpha+plane],r)
    for k in TURKISH:assert k in b and any(any(row) for row in crop(after[alpha:alpha+plane],b[k]))
    changed_chunks=0
    for (v,raw,flag),(w,raw2,flag2) in zip(chunks(source),chunks(patched)):
        if v==w:assert (raw,flag)==(raw2,flag2)
        else:changed_chunks+=1
    ndiff=sum(x!=y for x,y in zip(before,after))
    assert changed_chunks>0 and ndiff>0
    print('LOADING FONT HATA 0; 196 mappings, 12 Turkish glyphs; native changed bytes',ndiff,'changed chunks',changed_chunks)
    return REL
