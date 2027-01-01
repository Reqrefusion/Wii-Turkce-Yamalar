"""Store only six Turkish IA4 glyph masks; apply them to the source-generated stable RFNT."""
from pathlib import Path
import json,sys
from PIL import Image
from font_dogrula import font
import font_assets_dogrula as V

# Shared helper is read-only, unchanged; the game-local mask assets are the editable input.
GAME=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(GAME.parent/'araclar'))
import brfnt_tr as BT

def bootstrap(source,generated,previous,report):
    assert generated==previous,'source algorithm must reproduce previous native font byte-for-byte'
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    original=BT.Font(source);final=BT.Font(generated);om,og=font(source);nm,ng=font(generated);l=V.layout(generated);assert final.fmt==2 and set(report['glifler'])==set('ğĞıİşŞ')
    plan={'font_member':'kart_kanji_font.brfnt','original_font_sha256':V.sha(source),'baseline_generated_font_sha256':V.sha(generated),'texture_layout':l,'cmap_changes':report['cmap_degisen'],'glyphs':{},'pixel_convention':'LA PNG, alpha upper nibble, luminance lower nibble; quantize to nearest 4-bit levels'}
    imgs={}
    for ch,gid in report['glifler'].items():
        metric,pix=ng(gid);source_metric,source_pix=og(gid);xy,pp=V.positions(l,gid);assert bytes(generated[i] for i in pp)==pix
        path=f'U{ord(ch):04X}.png';im=Image.new('LA',(l['cw'],l['ch']));im.putdata([((v&15)*17,(v>>4)*17) for v in pix]);imgs[path]=im
        plan['glyphs'][ch]={'codepoint':ord(ch),'gid':gid,'sheet_xy':list(xy),'metric_hex':metric.hex(),'metric':list(final.metrik(gid)),'source_slot_codepoints':sorted(c for c,g in om.items() if g==gid),'source_slot_metric_hex':source_metric.hex(),'source_slot_pixel_sha256':V.sha(source_pix),'baseline_pixel_sha256':V.sha(pix),'png':path}
    plan['baseline_without_editable_pixels_sha256']=V.mask_digest(generated,[e['gid'] for e in plan['glyphs'].values()])
    V.ROOT.mkdir(parents=True,exist_ok=True)
    for p,img in imgs.items():img.save(V.ROOT/p)
    V.PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    # Prove exported masks (not original atlas) recreate the existing generated font.
    assert apply(source,generated)==generated

def apply(source,generated):
    m=V.load();assert V.sha(source)==m['original_font_sha256'] and V.sha(generated)==m['baseline_generated_font_sha256'],'source or shared algorithm changed; review glyph plan'
    f=BT.Font(generated);l=V.layout(generated);assert l==m['texture_layout'] and f.fmt==2
    for ch,e in m['glyphs'].items():
        gid=e['gid'];assert f.cmap[ord(ch)]==gid and list(f.metrik(gid))==e['metric'];assert list(f.hucre(gid))==e['sheet_xy']
        raw=V.png_native(e,l);hi=[[raw[y*f.cw+x]>>4 for x in range(f.cw)] for y in range(f.ch)];lo=[[raw[y*f.cw+x]&15 for x in range(f.cw)] for y in range(f.ch)]
        BT.write_planes(f,gid,[hi,lo])
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc);V.verify(source,out);return out

def main():
    import argparse,yama_uret as Y
    from font_dogrula import members
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);args=ap.parse_args()
    src=Y.KAYNAK/'DATA/files/Scene/UI';a=members(Y.yaz0_ac((src/'Font.szs').read_bytes()))['kart_kanji_font.brfnt'];b=members(Y.yaz0_ac((Y.FILES/'Scene/UI/Font.szs').read_bytes()))['kart_kanji_font.brfnt'];tr=Y.csv_map(Y.CSV);used={c for t in tr.values() for c in Y.TOKD.sub('',t) if c not in '\r\n'}
    gen,report=BT.font_isle(a,used);bootstrap(a,gen,b,report)
if __name__=='__main__':main()
