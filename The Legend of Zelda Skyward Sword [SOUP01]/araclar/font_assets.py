"""Persistent editable I4 masks, used by the native RFNT font producer."""
from pathlib import Path
import csv,re,json,sys
from PIL import Image
import font_assets_dogrula as V
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'araclar'))
import brfnt_tr as B

def apply(name,source,generated,plan=None):
    plan=V.load() if plan is None else plan;p=plan['fonts'][name];assert V.sha(source)==p['source_sha256'] and V.sha(generated)==p['baseline_generated_sha256'],'source/base generator changed; review glyph plan'
    f=B.Font(generated);assert f.fmt==0 and V.layout(V.Font(generated))==p['patched_layout']
    for ch,e in p['glyphs'].items():
        g=e['gid'];assert f.cmap[ord(ch)]==g and list(f.metrik(g))==e['metric'] and list(f.hucre(g))==e['sheet_xy'];pix=V.png_native(name,e,p['patched_layout']);B.write_planes(f,g,[[list(pix[y*f.cw:(y+1)*f.cw]) for y in range(f.ch)]])
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc);V.verify(name,source,out,plan);return out

def bootstrap():
    import yama_uret as Y
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    rows=list(csv.DictReader(Y.CSV.open(encoding='utf-8-sig',newline='')));tag=re.compile(r'\u27e6MSBT:[0-9A-F]+\u27e7');used=set()
    for r in rows:used.update(tag.sub('',r['TR'] if r['TR'].strip() else r['EN']).replace('\\n','').replace('\\r',''))
    used.update(chr(c) for c in range(32,127))
    plan={'pixel_convention':'Native I4 grayscale PNG, 0..255 quantizes to 0..15','fonts':{}};images={};payloads={}
    for name in Y.FONTLAR:
        source=(Y.K/'Font/en_GB'/name).read_bytes();previous=(Y.YAMA/'riivolution/SOUP01/files/EU/Font/en_GB'/name).read_bytes();gen,report=B.font_isle(source,used);assert gen==previous
        old,new=V.Font(source),V.Font(gen);f=B.Font(gen);assert old.fmt==new.fmt==0;glyphs={};p=dict(source_sha256=V.sha(source),baseline_generated_sha256=V.sha(gen),source_layout=V.layout(old),patched_layout=V.layout(new),native_cmap_delta=V.cmap_delta(old,new),generator_cmap_changes=report['cmap_degisen'],glyphs=glyphs);plan['fonts'][name]=p
        for ch,g in report['glifler'].items():
            basecode=ord(V.BASE[ch]);base=old.cmap[basecode];pix=new.pixels(g);path=f'U{ord(ch):04X}.png';im=Image.new('L',(new.cw,new.ch));im.putdata([v*17 for v in pix]);images[V.ROOT/Path(name).stem/path]=im
            e=dict(codepoint=ord(ch),gid=g,sheet_xy=V.xy(new,g),metric_hex=new.metric(g).hex(),metric=list(f.metrik(g)),source_base_codepoint=basecode,source_base_gid=base,source_base_metric_hex=old.metric(base).hex(),source_base_pixel_sha256=V.sha(old.pixels(base)),source_slot_exists=old.first<=g<=old.last,baseline_pixel_sha256=V.sha(pix),png=path)
            if e['source_slot_exists']:e.update(source_slot_metric_hex=old.metric(g).hex(),source_slot_pixel_sha256=V.sha(old.pixels(g)))
            glyphs[ch]=e
        assert set(glyphs)==set(V.BASE);p['baseline_without_editable_pixels_sha256']=V.masked(gen,[e['gid'] for e in glyphs.values()]);payloads[name]=(source,gen)
    assert len(images)==12
    for path,im in images.items():path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
    V.PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for name,(a,b) in payloads.items():assert apply(name,a,b,plan)==b
    print('12 local I4 glyph masks reproduce both prior RFNT fonts byte-exact')
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);ap.parse_args();bootstrap()
