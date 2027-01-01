"""Verify editable native I4/IA4 RFNT masks independently of the glyph writer."""
from pathlib import Path
import json,hashlib
from PIL import Image
from font_dogrula import RawFont, TARGETS
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'fonts'
PLAN=ROOT/'glyph_plan.json'
BASE={c:TARGETS[c] for c in map(chr,(0x11f,0x11e,0x131,0x130,0x15f,0x15e))}
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def layout(f):return {k:getattr(f,k) for k in ('cw','ch','base','maxcw','sheet_size','sheets','fmt','rows','cols','tw','th','ptr','first','last')}
def xy(f,g):
    sheet,slot=divmod(g,f.per);return [sheet,1+(slot%f.rows)*(f.cw+1),1+(slot//f.rows)*(f.ch+1)]
def positions(f,g):
    sheet,x0,y0=xy(f,g);base=f.ptr+sheet*f.sheet_size
    assert f.fmt in (0,2) and sheet<f.sheets and x0+f.cw<=f.tw and y0+f.ch<=f.th
    if f.fmt==0:return [2*(base+((y//8)*(f.tw//8)+x//8)*32+(y%8)*4+x%8//2)+x%2 for y in range(y0,y0+f.ch) for x in range(x0,x0+f.cw)]
    return [base+((y//4)*(f.tw//8)+x//8)*32+(y%4)*8+x%8 for y in range(y0,y0+f.ch) for x in range(x0,x0+f.cw)]
def masked(raw,gids):
    f=RawFont(raw);b=bytearray(raw);seen=set()
    for g in gids:
        p=positions(f,g);assert not seen.intersection(p);seen.update(p)
        for i in p:
            if f.fmt==0:b[i//2]&=0xf0 if i%2 else 0x0f
            else:b[i]=0
    return sha(b)
def png_native(name,e,l):
    root=(ROOT/Path(name).stem).resolve();p=(root/e['png']).resolve();assert p.parent==root and p.is_file()
    with Image.open(p) as im:
        assert im.mode==('L' if l['fmt']==0 else 'LA') and im.size==(l['cw'],l['ch'])
        if l['fmt']==0:return bytes((v+8)//17 for v in im.getdata())
        return bytes(((a+8)//17<<4)|((v+8)//17) for v,a in im.getdata())
def cmap_delta(a,b):return {'removed':{f'U+{c:04X}':a.cmap[c] for c in sorted(set(a.cmap)-set(b.cmap))},'added':{f'U+{c:04X}':b.cmap[c] for c in sorted(set(b.cmap)-set(a.cmap))},'remapped':{f'U+{c:04X}':[a.cmap[c],b.cmap[c]] for c in sorted(set(a.cmap)&set(b.cmap)) if a.cmap[c]!=b.cmap[c]}}
def verify(name,original,patched,plan=None):
    p=(load() if plan is None else plan)['fonts'][name];assert sha(original)==p['source_sha256'];a,b=RawFont(original),RawFont(patched);la,lb=layout(a),layout(b);assert la==p['source_layout'] and lb==p['patched_layout'] and a.fmt==b.fmt in (0,2)
    assert cmap_delta(a,b)==p['native_cmap_delta'];assert set(p['glyphs'])==set(BASE) and set(b.cmap)-set(a.cmap)=={ord(c) for c in BASE};gids=[]
    for ch,e in p['glyphs'].items():
        g=e['gid'];base=a.cmap[ord(BASE[ch])];gids.append(g);assert ord(ch)==e['codepoint'] and b.cmap[ord(ch)]==g and ord(BASE[ch])==e['source_base_codepoint'] and base==e['source_base_gid']
        assert list(a.metric(base))==e['source_base_metric'] and sha(a.pixels(base))==e['source_base_pixel_sha256']
        assert e['source_slot_exists']==(a.first<=g<=a.last)
        if e['source_slot_exists']:assert list(a.metric(g))==e['source_slot_metric'] and sha(a.pixels(g))==e['source_slot_pixel_sha256']
        pix=b.pixels(g);assert e['sheet_xy']==xy(b,g) and list(b.metric(g))==e['metric'] and pix==png_native(name,e,lb) and any(pix)
        if b.fmt==0:assert pix==bytes((patched[i//2]>>(0 if i%2 else 4))&15 for i in positions(b,g))
        else:assert pix==bytes(patched[i] for i in positions(b,g))
    assert len(set(gids))==6 and masked(patched,gids)==p['baseline_without_editable_pixels_sha256']
    assert {x.name for x in (ROOT/Path(name).stem).glob('*.png')}=={e['png'] for e in p['glyphs'].values()}
    print(name,'FONT ASSETS HATA 0: 6 editable native glyphs, noneditable bytes exact')
