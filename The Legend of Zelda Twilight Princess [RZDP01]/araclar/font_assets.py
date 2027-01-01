"""Editable Turkish BFN font masks for the two existing native Fonteu members."""
import json
from PIL import Image
import font_assets_dogrula as V

def extract(path,member):
    import yama_uret as Y
    b=path.read_bytes();b=Y.yaz0_ac(b) if b[:4]==b'Yaz0' else b
    return next(e['data'] for e in Y.rarc_ayir(b)[2] if e['name']==member)
def bootstrap():
    import yama_uret as Y
    assert not V.PLAN.exists(),'editable assets already exist; do not overwrite'
    plan={'pixel_convention':'I4 gray PNG, 0..255 quantizes to 0..15. Native linear MAP1 code slots already exist, reused for Turkish.','fonts':{}};images={};payloads={}
    for arc,member in V.FONTS.items():
        original=extract(Y.KAYNAK/'Fonteu'/arc,member);previous=extract(Y.FILES/'res'/'Fonteu'/arc,member);b=Y.bfn_turkce(original);assert b==previous
        l=V.layout(b);assert V.layout(original)==l;gs={};p=dict(member=member,source_sha256=V.sha(original),baseline_generated_sha256=V.sha(b),native_layout=l,glyphs=gs);plan['fonts'][arc]=p
        for c,base in V.BASE.items():
            gid=c-l['map_start'];donor=ord(base)-l['map_start'];pix=V.native(b,l,gid);name=f'U{V.UNICODE[c]:04X}.png';im=Image.new('L',(24,24));im.putdata([v*17 for v in pix]);images[V.ROOT/arc/name]=im
            gs[str(c)]=dict(unicode=V.UNICODE[c],native_charcode=c,gid=gid,sheet_xy=V.positions(l,gid)[0],metric_hex=V.width(b,l,gid),source_base_charcode=ord(base),source_base_gid=donor,source_base_metric_hex=V.width(original,l,donor),source_base_pixel_sha256=V.sha(V.native(original,l,donor)),source_slot_metric_hex=V.width(original,l,gid),source_slot_pixel_sha256=V.sha(V.native(original,l,gid)),baseline_pixel_sha256=V.sha(pix),png=name)
        p['baseline_without_editable_pixels_sha256']=V.masked(b,[g['gid'] for g in gs.values()]);payloads[arc]=(original,b)
    for p,im in images.items():p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
    V.PLAN.write_text(json.dumps(plan,indent=2)+'\n',encoding='utf8')
    for arc,(a,b) in payloads.items():assert apply(arc,a,b)==b
    print('12 editable glyph masks reproduce original native BFN patches byte-exact')
def apply(arc,original,generated):
    import yama_uret as Y
    plan=V.load();p=plan['fonts'][arc];assert V.sha(original)==p['source_sha256'] and V.sha(generated)==p['baseline_generated_sha256'],'source/base generator changed; review plan'
    f=Y.BFN(generated)
    for e in p['glyphs'].values():
        pix=V.png_native(arc,e);f.yaz(e['gid'],[list(pix[24*y:24*y+24]) for y in range(24)])
    b=bytes(f.b);V.verify(arc,original,b,plan);return b
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true',required=True);ap.parse_args();bootstrap()
