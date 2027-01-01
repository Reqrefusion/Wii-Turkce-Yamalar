"""Game-local editable BFN masks, using original generated font structure and native writer."""
from pathlib import Path
import json
from PIL import Image
from dogrula import parse_font
import font_assets_dogrula as V

def bootstrap():
    import yama_uret as Y
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    plan={'pixel_convention':'I4 gray PNG, 0..255 quantized to 0..15; BFN MAP1 uses custom game charcode (not Unicode)','fonts':{}};images={};payloads={}
    for lang in ('EU','US'):
        rel='font/papermarioset_'+lang+'.bfn';a=(Y.K/rel).read_bytes();prev=(Y.YAMA/'riivolution/R8PP01/files'/rel).read_bytes();b=Y.font_isle(a);assert b==prev,'source algorithm does not reproduce previous native font'
        am,aw,ac,ar=parse_font(a);bm,bw,bc,br=parse_font(b);glyphs={};l=V.layout(b);p={'source_sha256':V.sha(a),'baseline_generated_sha256':V.sha(b),'source_layout':V.layout(a),'patched_layout':l,'glyphs':glyphs};plan['fonts'][lang]=p
        for ch,code in Y.TRMAP.items():
            gid=bm[code];donor=am[ord(Y.KAYNAK[ch])];pix=bc[gid];xy,pp=V.positions(l,gid);assert bytes((b[i] if n else b[i]>>4)&15 for i,n in pp)==pix
            path=f'U{ord(ch):04X}.png';im=Image.new('L',(24,24));im.putdata([v*17 for v in pix]);images[V.ROOT/lang/path]=im
            glyphs[ch]={'unicode':ord(ch),'native_charcode':code,'gid':gid,'sheet_xy':xy,'metric_hex':bw[gid].hex(),'source_base_charcode':ord(Y.KAYNAK[ch]),'source_base_gid':donor,'source_base_metric_hex':aw[donor].hex(),'source_base_pixel_sha256':V.sha(ac[donor]),'baseline_pixel_sha256':V.sha(pix),'png':path}
        p['baseline_without_editable_pixels_sha256']=V.masked(b,[g['gid'] for g in glyphs.values()]);payloads[lang]=(a,b)
    for p,im in images.items():p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
    V.PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    for l,(a,b) in payloads.items():assert apply(l,a,b)==b
    print('12 verified editable I4 glyph masks, source-generated BFN output exact')

def apply(lang,source,generated):
    import yama_uret as Y
    plan=V.load();p=plan['fonts'][lang];assert V.sha(source)==p['source_sha256'] and V.sha(generated)==p['baseline_generated_sha256'],'source/base generator changed; review glyph plan'
    out=bytearray(generated);l=V.layout(generated);assert l==p['patched_layout'];off=l['section_offset']+32
    for ch,g in p['glyphs'].items():
        pix=V.png_native(lang,g);gid=g['gid'];page,slot=divmod(gid-l['start'],168);pos=off+page*65536;sheet=bytearray(out[pos:pos+65536]);m=[list(pix[24*y:24*y+24]) for y in range(24)]
        Y.pix_yaz(sheet,slot,m);out[pos:pos+65536]=sheet
    result=bytes(out);V.verify(lang,source,result,plan);return result
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);ap.parse_args();bootstrap()
