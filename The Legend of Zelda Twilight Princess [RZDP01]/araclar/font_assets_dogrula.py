"""Independent native BFN I4 cell verification (no generator dependency)."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'bfn'
PLAN=ROOT/'glyph_plan.json'
FONTS={'fontres.arc':'rodan_b_24_22.bfn','rubyres.arc':'reishotai_24_22.bfn'}
BASE={0xa1:'g',0xa2:'G',0xa3:'i',0xa5:'I',0xa6:'s',0xa7:'S'}
UNICODE={0xa1:0x11f,0xa2:0x11e,0xa3:0x131,0xa5:0x130,0xa6:0x15f,0xa7:0x15e}
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def layout(b):
    assert b[:8]==b'FONTbfn1' and int.from_bytes(b[8:12],'big')==len(b)
    p=32;sections={}
    while p<len(b):
        tag,n=struct.unpack_from('>4sI',b,p);assert n>=8 and p+n<=len(b) and tag not in sections
        sections[tag]=(p,n);p+=n
    assert p==len(b) and set(sections)=={b'INF1',b'GLY1',b'MAP1',b'WID1'}
    g,gn=sections[b'GLY1'];start,end,cw,ch,size,fmt,cols,rows,w,h=struct.unpack_from('>HHHHIHHHHH',b,g+8)
    assert (start,end,cw,ch,size,fmt,cols,rows,w,h)==(0,224,24,24,8192,0,5,5,128,128)
    assert gn==32+((end-start+1+cols*rows-1)//(cols*rows))*size
    m,mn=sections[b'MAP1'];method,low,high,count=struct.unpack_from('>HHHH',b,m+8);assert (method,low,high,count)==(0,32,255,0)
    q,qn=sections[b'WID1'];lo,hi=struct.unpack_from('>HH',b,q+8);assert (lo,hi)==(0,224) and qn>=12+2*(hi-lo+1)
    return dict(gly=g,gly_size=gn,start=start,end=end,cw=cw,ch=ch,size=size,fmt=fmt,cols=cols,rows=rows,w=w,h=h,map=m,map_size=mn,map_method=method,map_start=low,map_end=high,map_count=count,wid=q,wid_size=qn,wid_start=lo,wid_end=hi)
def positions(l,gid):
    assert l['start']<=gid<=l['end'];page,slot=divmod(gid-l['start'],l['cols']*l['rows']);x0=slot%l['cols']*l['cw'];y0=slot//l['cols']*l['ch'];base=l['gly']+32+page*l['size']
    return [page,x0,y0],[(base+((y//8)*(l['w']//8)+x//8)*32+(y%8)*4+x%8//2,x%2) for y in range(y0,y0+l['ch']) for x in range(x0,x0+l['cw'])]
def native(b,l,gid):return bytes((b[i] if n else b[i]>>4)&15 for i,n in positions(l,gid)[1])
def width(b,l,gid):
    o=l['wid']+12+2*(gid-l['wid_start']);return b[o:o+2].hex()
def masked(b,gids):
    l=layout(b);r=bytearray(b);seen=set()
    for g in gids:
        _,p=positions(l,g);assert not seen.intersection(p);seen.update(p)
        for i,n in p:r[i]&=0xf0 if n else 0x0f
    return sha(r)
def png_native(arc,e):
    root=(ROOT/arc).resolve();p=(root/e['png']).resolve();assert p.parent==root and p.is_file()
    with Image.open(p) as im:
        assert im.mode=='L' and im.size==(24,24)
        return bytes((v+8)//17 for v in im.getdata())
def verify(arc,original,patched,plan=None):
    p=(load() if plan is None else plan)['fonts'][arc];assert sha(original)==p['source_sha256'];l=layout(patched);assert l==layout(original)==p['native_layout'];assert p['member']==FONTS[arc]
    assert set(p['glyphs'])=={str(c) for c in BASE};gids=[]
    for k,e in p['glyphs'].items():
        c=int(k);gid=c-l['map_start'];donor=ord(BASE[c])-l['map_start'];gids.append(gid)
        assert e['unicode']==UNICODE[c] and e['native_charcode']==c and e['gid']==gid and e['source_base_charcode']==ord(BASE[c]) and e['source_base_gid']==donor
        assert e['source_base_metric_hex']==width(original,l,donor)==width(patched,l,gid)==e['metric_hex']
        assert e['source_base_pixel_sha256']==sha(native(original,l,donor)) and e['source_slot_pixel_sha256']==sha(native(original,l,gid)) and e['source_slot_metric_hex']==width(original,l,gid)
        assert e['sheet_xy']==positions(l,gid)[0] and native(patched,l,gid)==png_native(arc,e) and any(native(patched,l,gid))
    assert masked(patched,gids)==p['baseline_without_editable_pixels_sha256'] and len(set(gids))==6
    assert {x.name for x in (ROOT/arc).glob('*.png')}=={e['png'] for e in p['glyphs'].values()}
    print(arc,'BFN ASSETS HATA 0: 6 editable I4 glyphs, noneditable native bytes exact')
