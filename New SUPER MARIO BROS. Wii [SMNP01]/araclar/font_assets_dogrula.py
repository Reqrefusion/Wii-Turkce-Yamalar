"""Independent native IA4 verification for game-local editable Turkish glyph masks."""
from pathlib import Path
import hashlib,json
from PIL import Image
from dogrula import Font
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'fonts'
PLAN=ROOT/'glyph_plan.json'

def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def layout(f):return {k:getattr(f,k) for k in ('cw','ch','baseline','maxcw','sheet_size','sheets','fmt','cols','rows','w','h','ptr','first','last')}
def xy(f,g):
    sheet,slot=divmod(g,f.cols*f.rows);return [sheet,1+(slot%f.cols)*(f.cw+1),1+(slot//f.cols)*(f.ch+1)]
def masked(raw,gids):
    f=Font(raw);assert f.fmt==2;b=bytearray(raw);seen=set()
    for g in gids:
        at=[f.ptr+x for x in f.offsets(g)];assert not seen.intersection(at);seen.update(at)
        for pos in at:b[pos]=0
    return sha(b)

def png_native(lang,name,entry,l):
    folder=(ROOT/lang/Path(name).stem).resolve();p=(folder/entry['png']).resolve();assert p.parent==folder and p.is_file()
    with Image.open(p) as im:
        assert im.mode=='LA' and im.size==(l['cw'],l['ch'])
        return bytes(((a+8)//17<<4)|((v+8)//17) for v,a in im.getdata())

def verify(lang,name,source,patched,plan=None):
    pl=(load() if plan is None else plan)['fonts'][lang+'/'+name];assert sha(source)==pl['source_sha256'];a,b=Font(source),Font(patched);la,lb=layout(a),layout(b);assert la==pl['source_layout'] and lb==pl['patched_layout'];assert a.fmt==b.fmt==2
    codes=set(b.cmap)-set(a.cmap);assert codes=={ord(c) for c in pl['glyphs']};gids=[]
    for char,e in pl['glyphs'].items():
        assert ord(char)==e['codepoint'] and b.cmap[ord(char)]==e['gid'];g=e['gid'];gids.append(g);assert xy(b,g)==e['sheet_xy']
        base=a.cmap[e['source_base_codepoint']];assert base==e['source_base_gid'] and a.metric(base).hex()==e['source_base_metric_hex'] and sha(a.pixels(base))==e['source_base_pixel_sha256']
        if a.first<=g<=a.last:
            assert e['source_slot_exists'] and a.metric(g).hex()==e['source_slot_metric_hex'] and sha(a.pixels(g))==e['source_slot_pixel_sha256']
        else:assert not e['source_slot_exists']
        pix=b.pixels(g);assert b.metric(g).hex()==e['metric_hex'] and pix==png_native(lang,name,e,lb) and any(pix)
    assert len(set(gids))==len(gids) and masked(patched,gids)==pl['baseline_without_editable_pixels_sha256']
    folder=ROOT/lang/Path(name).stem;assert {p.name for p in folder.glob('*.png')}=={e['png'] for e in pl['glyphs'].values()}
    return len(gids)
