"""Independent native I4 verification for the two local Turkish font masks."""
from pathlib import Path
import struct,hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]/'varliklar'/'fonts'
PLAN=ROOT/'glyph_plan.json'
BASE={chr(0x11f):'g',chr(0x11e):'G',chr(0x131):'i',chr(0x130):'I',chr(0x15f):'s',chr(0x15e):'S'}
def u16(b,p):return struct.unpack_from('>H',b,p)[0]
def u32(b,p):return struct.unpack_from('>I',b,p)[0]
class Font:
    def __init__(self,b):
        self.b=b
        assert b[:4]==b'RFNT' and len(b)==u32(b,8)
        p=u16(b,12);blocks={}
        for _ in range(u16(b,14)):
            z=u32(b,p+4);assert z>=8 and p+z<=len(b)
            blocks[p]=(b[p:p+4],z);p+=z
        assert p==len(b)
        f=next(p for p,(tag,z) in blocks.items() if tag==b'FINF')
        c=next(p for p,(tag,z) in blocks.items() if tag==b'CWDH')
        t=next(p for p,(tag,z) in blocks.items() if tag==b'TGLP')
        self.cw,self.ch,self.baseline,self.maxcw=struct.unpack_from('>4B',b,t+8)
        self.sheet_size=u32(b,t+12)
        self.sheets,self.fmt,self.cols,self.rows,self.w,self.h,self.ptr=struct.unpack_from('>6HI',b,t+16)
        assert self.fmt in (0,2) and self.sheet_size==self.w*self.h//(2 if self.fmt==0 else 1)
        self.first,self.last=struct.unpack_from('>HH',b,c+8);self.metric_start=c+16
        assert self.last<self.sheets*self.cols*self.rows
        self.tex=b[self.ptr:self.ptr+self.sheets*self.sheet_size]
        assert len(self.tex)==self.sheets*self.sheet_size
        self.cmap={};seen=set();p=u32(b,f+24)-8
        while p>=0:
            assert p in blocks and blocks[p][0]==b'CMAP' and p not in seen
            seen.add(p);z=blocks[p][1]
            lo,hi,k=struct.unpack_from('>HHH',b,p+8)
            if k==0:pairs=[(i,u16(b,p+20)+i-lo) for i in range(lo,hi+1)]
            elif k==1:
                assert 20+2*(hi-lo+1)<=z
                pairs=[(i,u16(b,p+20+2*(i-lo))) for i in range(lo,hi+1)]
            elif k==2:
                n=u16(b,p+20);assert 22+4*n<=z
                pairs=[struct.unpack_from('>HH',b,p+22+4*i) for i in range(n)]
                assert pairs==sorted(pairs) and len({i for i,g in pairs})==n and all(lo<=i<=hi for i,g in pairs)
            else:raise ValueError(k)
            for i,g in pairs:
                if g==65535:continue
                assert self.first<=g<=self.last
                if i in self.cmap:assert self.cmap[i]==g
                self.cmap[i]=g
            nxt=u32(b,p+16);p=nxt-8 if nxt else -1
        assert seen=={p for p,(t,z) in blocks.items() if t==b'CMAP'}
    def metric(self,g):
        p=self.metric_start+3*(g-self.first);return self.b[p:p+3]
    def offsets(self,g):
        sheet,slot=divmod(g,self.cols*self.rows)
        x0=1+(slot%self.cols)*(self.cw+1);y0=1+(slot//self.cols)*(self.ch+1)
        assert sheet<self.sheets and x0+self.cw<=self.w and y0+self.ch<=self.h
        return [sheet*self.sheet_size+((y//4)*(self.w//8)+x//8)*32+(y%4)*8+x%8 for y in range(y0,y0+self.ch) for x in range(x0,x0+self.cw)]
    def nibble_offsets(self,g):
        assert self.fmt==0
        sheet,slot=divmod(g,self.cols*self.rows)
        x0=1+(slot%self.cols)*(self.cw+1);y0=1+(slot//self.cols)*(self.ch+1)
        assert sheet<self.sheets and x0+self.cw<=self.w and y0+self.ch<=self.h
        return [2*(sheet*self.sheet_size+((y//8)*(self.w//8)+x//8)*32+(y%8)*4+(x%8)//2)+x%2 for y in range(y0,y0+self.ch) for x in range(x0,x0+self.cw)]
    def pixels(self,g):
        if self.fmt==0:return bytes((self.tex[p//2]>>(0 if p%2 else 4))&15 for p in self.nibble_offsets(g))
        return bytes(self.tex[p] for p in self.offsets(g))

def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def layout(f):return {k:getattr(f,k) for k in ('cw','ch','baseline','maxcw','sheet_size','sheets','fmt','cols','rows','w','h','ptr','first','last')}
def xy(f,g):
    sheet,slot=divmod(g,f.cols*f.rows);return [sheet,1+(slot%f.cols)*(f.cw+1),1+(slot//f.cols)*(f.ch+1)]
def masked(raw,gids):
    f=Font(raw);assert f.fmt==0;b=bytearray(raw);seen=set()
    for g in gids:
        positions=f.nibble_offsets(g);assert not seen.intersection(positions);seen.update(positions)
        for p in positions:b[f.ptr+p//2]&=0xf0 if p%2 else 0x0f
    return sha(b)
def png_native(name,e,l):
    root=(ROOT/Path(name).stem).resolve();p=(root/e['png']).resolve();assert p.parent==root and p.is_file()
    with Image.open(p) as im:
        assert im.mode=='L' and im.size==(l['cw'],l['ch']);return bytes((v+8)//17 for v in im.getdata())
def cmap_delta(a,b):return {'removed':{f'U+{c:04X}':a.cmap[c] for c in sorted(set(a.cmap)-set(b.cmap))},'added':{f'U+{c:04X}':b.cmap[c] for c in sorted(set(b.cmap)-set(a.cmap))},'remapped':{f'U+{c:04X}':[a.cmap[c],b.cmap[c]] for c in sorted(set(a.cmap)&set(b.cmap)) if a.cmap[c]!=b.cmap[c]}}
def verify(name,original,patched,plan=None):
    p=(load() if plan is None else plan)['fonts'][name];assert sha(original)==p['source_sha256'];a,b=Font(original),Font(patched);la,lb=layout(a),layout(b);assert la==p['source_layout'] and lb==p['patched_layout'] and a.fmt==b.fmt==0
    assert cmap_delta(a,b)==p['native_cmap_delta'];assert set(p['glyphs'])==set(BASE) and set(b.cmap)-set(a.cmap)=={ord(c) for c in BASE};gids=[]
    for ch,e in p['glyphs'].items():
        g=e['gid'];base=a.cmap[ord(BASE[ch])];gids.append(g);assert ord(ch)==e['codepoint'] and b.cmap[ord(ch)]==g and ord(BASE[ch])==e['source_base_codepoint'] and base==e['source_base_gid']
        assert a.metric(base).hex()==e['source_base_metric_hex'] and sha(a.pixels(base))==e['source_base_pixel_sha256']
        assert e['source_slot_exists']==(a.first<=g<=a.last)
        if e['source_slot_exists']:assert a.metric(g).hex()==e['source_slot_metric_hex'] and sha(a.pixels(g))==e['source_slot_pixel_sha256']
        assert xy(b,g)==e['sheet_xy'] and b.metric(g).hex()==e['metric_hex'] and b.pixels(g)==png_native(name,e,lb) and any(b.pixels(g))
    assert len(set(gids))==6 and masked(patched,gids)==p['baseline_without_editable_pixels_sha256']
    assert {x.name for x in (ROOT/Path(name).stem).glob('*.png')}=={e['png'] for e in p['glyphs'].values()}
    print(name,'FONT ASSETS HATA 0: 6 editable native I4 glyphs, noneditable bytes exact')
