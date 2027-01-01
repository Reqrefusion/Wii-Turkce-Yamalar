"""Persistent source-proven Turkish IA4 masks for the ten locale/font resources."""
from pathlib import Path
import csv,re,json,sys
from PIL import Image
from dogrula import Font,TARGETS,FONTNAMES
import font_assets_dogrula as V
GAME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(GAME.parent/'araclar'))
import brfnt_tr as BT

def apply(lang,name,source,generated,plan=None):
    plan=V.load() if plan is None else plan;entry=plan['fonts'][lang+'/'+name];assert V.sha(source)==entry['source_sha256'] and V.sha(generated)==entry['baseline_generated_sha256'],'source/shared algorithm changed; review glyph plan'
    f=BT.Font(generated);assert V.layout(Font(generated))==entry['patched_layout'] and f.fmt==2
    for ch,g in entry['glyphs'].items():
        gid=g['gid'];assert f.cmap[ord(ch)]==gid and list(f.metrik(gid))==g['metric'] and list(f.hucre(gid))==g['sheet_xy']
        raw=V.png_native(lang,name,g,entry['patched_layout']);hi=[[raw[y*f.cw+x]>>4 for x in range(f.cw)] for y in range(f.ch)];lo=[[raw[y*f.cw+x]&15 for x in range(f.cw)] for y in range(f.ch)]
        BT.write_planes(f,gid,[hi,lo])
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc);V.verify(lang,name,source,out,plan);return out

def bootstrap():
    import yama_uret as Y
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    rows=list(csv.DictReader((Y.CEVIRI/'SMNP01.csv').open(encoding='utf-8-sig',newline='')));used=set(''.join(re.sub(r'\[\[\d+\]\]','',r['TR']+r['EN']) for r in rows))-set('\r\n\t')
    plan={'pixel_convention':'Native IA4 upper nibble alpha, lower nibble luminance; LA PNG 8-bit levels quantized to nearest 4-bit','fonts':{}};images={};payloads={};count=0
    for lang in Y.LANGS:
        for name in FONTNAMES:
            source=((Y.K if lang=='EngEU' else Y.LOCALE/lang)/'Font'/name).read_bytes();previous=(Y.YAMA/'riivolution/SMNP01/files/EU'/lang/'Font'/name).read_bytes();old=BT.Font(source);gen,report=BT.font_isle(source,used|{chr(c) for c in old.cmap});assert gen==previous,(lang,name,'shared algorithm does not reproduce previous native font')
            a,b=Font(source),Font(gen);assert a.fmt==b.fmt==2;new=BT.Font(gen);glyphs={};key=lang+'/'+name;entry={'source_sha256':V.sha(source),'baseline_generated_sha256':V.sha(gen),'source_layout':V.layout(a),'patched_layout':V.layout(b),'cmap_changes':report['cmap_degisen'],'glyphs':glyphs};plan['fonts'][key]=entry
            for ch,g in report['glifler'].items():
                basecode=ord(TARGETS[ch]);base=a.cmap[basecode];pix=b.pixels(g);assert b.cmap[ord(ch)]==g;path=f'U{ord(ch):04X}.png';im=Image.new('LA',(b.cw,b.ch));im.putdata([((v&15)*17,(v>>4)*17) for v in pix]);images[V.ROOT/lang/Path(name).stem/path]=im
                e={'codepoint':ord(ch),'gid':g,'sheet_xy':V.xy(b,g),'metric_hex':b.metric(g).hex(),'metric':list(new.metrik(g)),'source_base_codepoint':basecode,'source_base_gid':base,'source_base_metric_hex':a.metric(base).hex(),'source_base_pixel_sha256':V.sha(a.pixels(base)),'source_slot_exists':a.first<=g<=a.last,'baseline_pixel_sha256':V.sha(pix),'png':path}
                if e['source_slot_exists']:e.update(source_slot_metric_hex=a.metric(g).hex(),source_slot_pixel_sha256=V.sha(a.pixels(g)))
                glyphs[ch]=e;count+=1
            entry['baseline_without_editable_pixels_sha256']=V.masked(gen,[e['gid'] for e in glyphs.values()]);payloads[key]=(source,gen)
    assert count==114 and len(plan['fonts'])==10
    # All source and previous generated fonts checked before writing any editable input.
    for path,im in images.items():path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
    V.PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for key,(a,b) in payloads.items():lang,name=key.split('/');assert apply(lang,name,a,b,plan)==b
    print('source verified and editable',count,'IA4 masks across',len(payloads),'fonts; exact prior native font')
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);ap.parse_args();bootstrap()
