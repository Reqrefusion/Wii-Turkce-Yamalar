"""Independent native BFN I4 editable-cell verification (no font generator import)."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
from dogrula import parse_font,T,BASE
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'papermarioset_bfn'
PLAN=ROOT/'glyph_plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))

def layout(data):
    p=32;sections=[]
    while p<len(data):
        tag,n=struct.unpack_from('>4sI',data,p);assert n>=8 and p+n<=len(data)
        if tag==b'GLY1':
            start,end,cw,ch,sz,fmt,cols,rows,w,h=struct.unpack_from('>HHHHIHHHHH',data,p+8)
            assert cw==ch==24 and fmt==0 and cols==21 and rows==8 and w==512 and h==256 and sz==65536
            assert n==32+((end-start+1+167)//168)*sz
            sections.append(dict(section_offset=p,start=start,end=end,cw=cw,ch=ch,size=sz,fmt=fmt,cols=cols,rows=rows,w=w,h=h))
        p+=n
    assert p==len(data) and len(sections)==1
    return sections[0]

def positions(l,gid):
    assert l['start']<=gid<=l['end'];page,slot=divmod(gid-l['start'],l['cols']*l['rows']);x0=slot%l['cols']*l['cw'];y0=slot//l['cols']*l['ch'];base=l['section_offset']+32+page*l['size']
    p=[(base+((y//8)*(l['w']//8)+x//8)*32+(y%8)*4+x%8//2,x%2) for y in range(y0,y0+l['ch']) for x in range(x0,x0+l['cw'])]
    return [page,x0,y0],p

def masked(data,gids):
    l=layout(data);b=bytearray(data);seen=set()
    for g in gids:
        _,p=positions(l,g);assert not seen.intersection(p);seen.update(p)
        for i,n in p:b[i]&=0xf0 if n else 0x0f
    return sha(b)

def png_native(lang,e):
    root=(ROOT/lang).resolve();p=(root/e['png']).resolve();assert p.parent==root and p.is_file()
    with Image.open(p) as im:
        assert im.mode=='L' and im.size==(24,24)
        return bytes((v+8)//17 for v in im.getdata())

def verify(lang,original,patched,plan=None):
    plan=load() if plan is None else plan;e=plan['fonts'][lang];assert sha(original)==e['source_sha256'];l=layout(patched);assert l==e['patched_layout'] and layout(original)==e['source_layout']
    a,w,c,rg=parse_font(original);an,wn,cn,rgn=parse_font(patched);gids=[]
    assert set(e['glyphs'])==set(T)
    for ch,g in e['glyphs'].items():
        code=g['native_charcode'];gid=g['gid'];assert ord(ch)==g['unicode'] and code==T[ch] and code not in a and an[code]==gid;gids.append(gid)
        donor=a[ord(BASE[ch])];assert ord(BASE[ch])==g['source_base_charcode'] and donor==g['source_base_gid'] and w[donor].hex()==g['source_base_metric_hex'] and sha(c[donor])==g['source_base_pixel_sha256']
        pxy,pp=positions(l,gid);assert pxy==g['sheet_xy'] and wn[gid].hex()==g['metric_hex'];pix=bytes((patched[p]>>0 if n else patched[p]>>4)&15 for p,n in pp)
        assert pix==cn[gid]==png_native(lang,g) and any(pix)
    assert masked(patched,gids)==e['baseline_without_editable_pixels_sha256'] and len(set(gids))==6
    assert (ROOT/lang).is_dir() and {p.name for p in (ROOT/lang).glob('*.png')}=={g['png'] for g in e['glyphs'].values()}
    print(lang,'BFN ASSETS HATA 0: 6 local I4 masks, all non-editable native bytes exact')
