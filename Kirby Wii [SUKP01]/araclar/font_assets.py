"""Game-local persistent source-proven I4 and IA4 masks."""
from pathlib import Path
import json,sys
from PIL import Image
import font_assets_dogrula as V
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'araclar'))
import brfnt_tr as B

def apply(name,source,generated,plan=None):
    plan=V.load() if plan is None else plan;p=plan['fonts'][name];assert V.sha(source)==p['source_sha256'] and V.sha(generated)==p['baseline_generated_sha256'],'source/base generator changed; review plan'
    f=B.Font(generated);assert f.fmt in (0,2) and V.layout(V.RawFont(generated))==p['patched_layout']
    for ch,e in p['glyphs'].items():
        g=e['gid'];assert f.cmap[ord(ch)]==g and list(f.metrik(g))==e['metric'] and list(f.hucre(g))==e['sheet_xy'];pix=V.png_native(name,e,p['patched_layout'])
        if f.fmt==0:planes=[[list(pix[y*f.cw:(y+1)*f.cw]) for y in range(f.ch)]]
        else:planes=[[[pix[y*f.cw+x]>>4 for x in range(f.cw)] for y in range(f.ch)],[[pix[y*f.cw+x]&15 for x in range(f.cw)] for y in range(f.ch)]]
        B.write_planes(f,g,planes)
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc);V.verify(name,source,out,plan);return out

def bootstrap():
    import yama_uret as Y
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    used=Y.kullanilan_karakterler();plan={'pixel_convention':'I4 grayscale L or IA4 luminance/alpha LA PNG; 8-bit channels quantize to nearest 4-bit native nibble','fonts':{}};images={};payloads={}
    for name in Y.FONTLAR:
        source=(Y.KAYNAK/'DATA'/Y.DISC_FONT/name).read_bytes();previous=(Y.YAMA/'riivolution'/Y.ID6/Y.DISC_FONT/name).read_bytes();gen,report=B.font_isle(source,used);assert gen==previous
        old,new=V.RawFont(source),V.RawFont(gen);f=B.Font(gen);assert old.fmt==new.fmt in (0,2);glyphs={};p=dict(source_sha256=V.sha(source),baseline_generated_sha256=V.sha(gen),source_layout=V.layout(old),patched_layout=V.layout(new),native_cmap_delta=V.cmap_delta(old,new),generator_cmap_changes=report['cmap_degisen'],glyphs=glyphs);plan['fonts'][name]=p
        for ch,g in report['glifler'].items():
            code=ord(V.BASE[ch]);base=old.cmap[code];pix=new.pixels(g);path=f'U{ord(ch):04X}.png';im=Image.new('L' if new.fmt==0 else 'LA',(new.cw,new.ch));im.putdata([v*17 for v in pix] if new.fmt==0 else [((v&15)*17,(v>>4)*17) for v in pix]);images[V.ROOT/Path(name).stem/path]=im
            e=dict(codepoint=ord(ch),gid=g,sheet_xy=V.xy(new,g),metric=list(new.metric(g)),source_base_codepoint=code,source_base_gid=base,source_base_metric=list(old.metric(base)),source_base_pixel_sha256=V.sha(old.pixels(base)),source_slot_exists=old.first<=g<=old.last,baseline_pixel_sha256=V.sha(pix),png=path)
            if e['source_slot_exists']:e.update(source_slot_metric=list(old.metric(g)),source_slot_pixel_sha256=V.sha(old.pixels(g)))
            glyphs[ch]=e
        assert set(glyphs)==set(V.BASE);p['baseline_without_editable_pixels_sha256']=V.masked(gen,[e['gid'] for e in glyphs.values()]);payloads[name]=(source,gen)
    assert len(images)==54 and len(payloads)==9
    for path,im in images.items():path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
    V.PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for name,(a,b) in payloads.items():assert apply(name,a,b,plan)==b
    print('54 editable source-proven glyph masks reproduce 9 native fonts byte-exact')
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);ap.parse_args();bootstrap()
