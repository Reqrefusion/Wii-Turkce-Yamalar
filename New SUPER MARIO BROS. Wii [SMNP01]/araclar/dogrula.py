#!/usr/bin/env python3
"""Independent native U8, BMG, RFNT and FST verifier."""
import csv,re,struct,argparse
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parent.parent
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/SMNP01'
LANGS=('EngEU','FraEU','GerEU','ItaEU','SpaEU')
FONTNAMES=('mj2d00_MessageFont_32_I4.brfnt','mj2d01_marioFont_64_IA4.brfnt')
TARGETS=dict(zip('çÇğĞıİöÖşŞüÜ','cCgGiIoOsSuU'))
TOK=re.compile(r'\[\[(\d+)\]\]')
def u16(b,p):return int.from_bytes(b[p:p+2],'big')
def u32(b,p):return int.from_bytes(b[p:p+4],'big')

def u8(b,strict=True):
    assert b[:4]==b'U\xaa8-'
    root=u32(b,4); assert u32(b,root+8)==2
    start=u32(b,root+16);size=u32(b,root+20)
    assert start==u32(b,12) and start%32==0 and start+size<=len(b)
    if strict:assert root+u32(b,8)<=start
    assert b[root+12]==0 and b[root+25:root+37].split(b'\0')[0]==b'wii_mj2d.bmg'
    header=bytearray(b[:start]);header[root+20:root+24]=bytes(4)
    return bytes(header),b[start:start+size]
def bmg(b,strict=True):
    assert b[:8]==b'MESGbmg1' and len(b)==u32(b,8) and b[32:36]==b'INF1'
    n=u16(b,40);assert n==495 and u16(b,42)==8
    dat=32+u32(b,36);assert b[dat:dat+4]==b'DAT1'
    start=dat+8;end=dat+u32(b,dat+4);assert b[end:end+4]==b'MID1'
    if strict:assert end%32==0
    assert end+u32(b,end+4)==len(b)
    header=bytearray(b[:dat]);header[8:12]=bytes(4)
    rows=[]
    for i in range(n):
        pos=48+i*8;off=u32(b,pos);header[pos:pos+4]=bytes(4)
        assert off%2==0 and start+off<end
        a=start+off;p=a;parts=[];esc=[];lit=bytearray()
        while True:
            assert p+2<=end
            word=u16(b,p)
            if word==0:break
            if word==26:
                parts.append(lit.decode('utf-16-be'));lit.clear()
                z=b[p+2];assert z>=4 and z%2==0 and p+z<=end
                parts.append(f'[[{len(esc)}]]');esc.append(b[p:p+z]);p+=z
            else:lit.extend(b[p:p+2]);p+=2
        parts.append(lit.decode('utf-16-be'))
        rows.append((off,''.join(parts),tuple(esc),b[a:p+2]))
    return bytes(header),b[end:],rows
def encode(s,esc):
    assert sorted(map(int,TOK.findall(s)))==list(range(len(esc))) and '\0' not in s and '\x1a' not in s
    out=bytearray();p=0
    for m in TOK.finditer(s):
        out.extend(s[p:m.start()].encode('utf-16-be'));out.extend(esc[int(m.group(1))]);p=m.end()
    out.extend(s[p:].encode('utf-16-be'));out.extend(bytes(2));return bytes(out)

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

def font_check(source,patched,needed):
    a=Font(source);b=Font(patched)
    for field in ('cw','ch','baseline','maxcw','sheet_size','fmt','cols','rows','w','h','first','ptr'):
        assert getattr(a,field)==getattr(b,field),field
    assert a.sheets<=b.sheets and a.last<=b.last
    assert set(a.cmap)<=set(b.cmap)
    assert all(b.cmap[c]==g for c,g in a.cmap.items())
    assert all(a.metric(g)==b.metric(g) and a.pixels(g)==b.pixels(g) for g in set(a.cmap.values()))
    assert all(a.metric(g)==b.metric(g) for g in range(a.first,a.last+1))
    assert all(ord(c) in b.cmap for c in TARGETS)
    new=set(b.cmap)-set(a.cmap);assert new==set(map(ord,TARGETS))-set(a.cmap)
    donors=set(b.cmap[c] for c in new);assert not donors&set(a.cmap.values())
    allowed=set()
    for c in new:
        gid=b.cmap[c];base=a.cmap[ord(TARGETS[chr(c)])]
        pix=b.pixels(gid);orig=a.pixels(base)
        assert b.metric(gid)==a.metric(base) and any(pix) and pix!=orig,(chr(c),gid)
        assert any(x>>4 for x in pix) and any(x&15 for x in pix)
        allowed.update(b.offsets(gid))
    assert all(x==y or p in allowed for p,(x,y) in enumerate(zip(a.tex,b.tex)))
    # Required text characters are all covered by primary MessageFont; other
    # font is not required to represent the entire message system.
    assert all(ord(c) in b.cmap for c in needed)
    return len(a.cmap),len(new)

def fst(raw):
    n=u32(raw,8);names=12*n;stack=[('',n)];out=set()
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        p=i*12;off=names+int.from_bytes(raw[p+1:p+4],'big')
        name=raw[off:raw.index(0,off)].decode('latin1');path=stack[-1][0]+'/'+name
        if raw[p]:stack.append((path,u32(raw,p+8)))
        else:out.add(path)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--eng',type=Path,default=TEMP/'kaynak/files/EU/EngEU')
    ap.add_argument('--locales',type=Path,default=TEMP/'redaksiyon-source/files/EU')
    ap.add_argument('--fst',type=Path,default=TEMP/'redaksiyon-source/sys/fst.bin')
    a=ap.parse_args();patch=ROOT/'yama/riivolution/SMNP01/files'
    with (ROOT/'ceviri/msbt/SMNP01.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    with (ROOT/'ceviri/msbt/locale_overrides.csv').open(encoding='utf-8-sig',newline='') as f:overrides={(x['LANG'],x['anahtar']):x for x in csv.DictReader(f)}
    _,source_en=u8((a.eng/'Message/Message.arc').read_bytes());_,_,er=bmg(source_en)
    assert len(rows)==len(er)==495
    for i,(r,(_,text,_,_)) in enumerate(zip(rows,er)):
        assert r['anahtar']==f'mj2d_{i}' and r['EN']==text and bool(r['TR'])==bool(text) and r['TR'].count('\n')==text.count('\n')
    needed=set(''.join(TOK.sub('',x['TR']) for x in rows))-set('\r\n\t')
    paths=set();applied=set();fonts=total=physical=editable=0
    import font_assets_dogrula
    font_plan=font_assets_dogrula.load()
    for l in LANGS:
        source=a.eng if l=='EngEU' else a.locales/l
        dst=patch/'EU'/l
        om,ob=u8((source/'Message/Message.arc').read_bytes())
        pm,pb=u8((dst/'Message/Message.arc').read_bytes());assert om==pm
        sm,st,sr=bmg(ob);tm,tt,tr=bmg(pb);assert sm==tm and st==tt
        for i,(r,old,new) in enumerate(zip(rows,sr,tr)):
            assert r[{'EngEU':'EN','FraEU':'FR','GerEU':'DE','ItaEU':'IT','SpaEU':'ES'}[l]]==old[1],(l,i)
            text=r['TR'];key=(l,r['anahtar'])
            if old[2]!=er[i][2]:
                assert key in overrides and overrides[key]['SOURCE']==old[1]
                text=overrides[key]['TR'];applied.add(key)
            assert encode(text,old[2])==new[3] and (old[0]==0)==(new[0]==0)
            physical+=1
        paths.add(f'EU/{l}/Message/Message.arc')
        for name in FONTNAMES:
            rel=f'Font/{name}'
            o=(source/rel).read_bytes();q=(dst/rel).read_bytes()
            p,n=font_check(o,q,needed if name==FONTNAMES[0] else set(TARGETS));editable+=font_assets_dogrula.verify(l,name,o,q,font_plan)
            print(l,name,p,'original glyph mappings exact',n,'new')
            fonts+=p;total+=n;paths.add(f'EU/{l}/{rel}')
    assert editable==total==114 and len(font_plan['fonts'])==10
    print('FONT ASSETS HATA 0',editable,'editable IA4 masks; stable CMAP/metrics and all non-editable bytes exact')
    assert applied==set(overrides)
    from ui_dogrula import validate_ui
    paths|=validate_ui(patch)
    from layout_dogrula import validate_layout
    paths|=validate_layout(patch)
    tree=ET.parse(ROOT/'yama/riivolution/SMNP01.xml').getroot()
    assert tree.find('id').attrib['game']=='SMNP'
    nodes=tree.findall('.//file')
    assert {x.attrib['disc'] for x in nodes}=={'/'+x for x in paths}
    assert all(x.attrib['external']=='SMNP01/files'+x.attrib['disc'] for x in nodes)
    assert {p.relative_to(patch).as_posix() for p in patch.rglob('*') if p.is_file()}==paths
    assert {'/'+x for x in paths}<=fst(a.fst.read_bytes())
    print('HATA 0 |',physical,'BMG,',len(applied),'locale overrides,',fonts,'old map/metrics/pixels,',total,'new glyphs |',len(paths),'FST',sum((patch/x).stat().st_size for x in paths),'B')
if __name__=='__main__':main()
