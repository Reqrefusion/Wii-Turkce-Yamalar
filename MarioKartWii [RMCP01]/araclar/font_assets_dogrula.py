"""Independent native IA4 editable glyph verifier. No shared BRFNT encoder imported."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
from font_dogrula import font,u16,u32
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'kart_kanji_font'
PLAN=ROOT/'glyph_plan.json'

def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))

def layout(raw):
    assert raw[:4]==b'RFNT' and u32(raw,8)==len(raw)
    pos=u16(raw,12);t=None
    for _ in range(u16(raw,14)):
        n=u32(raw,pos+4);assert n>=8 and pos+n<=len(raw)
        if raw[pos:pos+4]==b'TGLP':assert t is None;t=pos
        pos+=n
    assert pos==len(raw) and t is not None
    cw,ch=raw[t+8:t+10];size=u32(raw,t+12);sheets,fmt,cols,rows,tw,th=struct.unpack_from('>6H',raw,t+16);ptr=u32(raw,t+28)
    assert fmt==2 and ptr+size*sheets<=len(raw) and tw%8==0
    return dict(cw=cw,ch=ch,size=size,sheets=sheets,fmt=fmt,cols=cols,rows=rows,tw=tw,th=th,ptr=ptr)

def positions(l,gid):
    s,rem=divmod(gid,l['cols']*l['rows']);x0=1+(rem%l['cols'])*(l['cw']+1);y0=1+(rem//l['cols'])*(l['ch']+1)
    assert s<l['sheets'] and x0+l['cw']<=l['tw'] and y0+l['ch']<=l['th']
    p=[l['ptr']+s*l['size']+((y//4)*(l['tw']//8)+x//8)*32+(y%4)*8+x%8 for y in range(y0,y0+l['ch']) for x in range(x0,x0+l['cw'])]
    return (s,x0,y0),p

def mask_digest(raw,gids):
    l=layout(raw);b=bytearray(raw);seen=set()
    for gid in gids:
        _,p=positions(l,gid);assert not seen.intersection(p);seen.update(p)
        for i in p:b[i]=0
    return sha(b)

def png_native(entry,l):
    p=(ROOT/entry['png']).resolve();assert p.parent==ROOT.resolve() and p.is_file()
    with Image.open(p) as im:
        assert im.mode=='LA' and im.size==(l['cw'],l['ch'])
        # IA4 native: upper nibble alpha, lower nibble luminance. Quantize independently.
        return bytes(((a+8)//17<<4)|((v+8)//17) for v,a in im.getdata())

def verify(source,patched):
    m=load();assert sha(source)==m['original_font_sha256'];l=layout(patched);assert l==m['texture_layout'] and len(source)==len(patched)
    srcmap,srcglyph=font(source);dstmap,dstglyph=font(patched);gids=[];codes=set()
    assert set(m['glyphs'])==set('ğĞıİşŞ')
    for ch,e in m['glyphs'].items():
        code=ord(ch);gid=e['gid'];assert code not in srcmap and code==e['codepoint'] and dstmap[code]==gid;codes.add(code);gids.append(gid)
        assert sorted(c for c,g in srcmap.items() if g==gid)==e['source_slot_codepoints']
        sm,sp=srcglyph(gid);assert sm.hex()==e['source_slot_metric_hex'] and sha(sp)==e['source_slot_pixel_sha256']
        metric,pix=dstglyph(gid);assert metric.hex()==e['metric_hex'] and len(pix)==l['cw']*l['ch'];xy,pp=positions(l,gid);assert list(xy)==e['sheet_xy']
        assert bytes(patched[i] for i in pp)==pix and pix==png_native(e,l) and any(pix)
    assert len(set(gids))==len(gids)==6 and mask_digest(patched,gids)==m['baseline_without_editable_pixels_sha256'],'non-editable font bytes changed'
    assert {p.name for p in ROOT.glob('*.png')}=={e['png'] for e in m['glyphs'].values()}
    print('FONT ASSETS HATA 0: 6 editable IA4 masks, stable CMAP/metrics, all other font bytes exact')
