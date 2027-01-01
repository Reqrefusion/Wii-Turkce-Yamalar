"""Editable HOME RFNT and SEQ IA4 new glyph cells; no source atlas/DOL copies."""
from pathlib import Path
import hashlib,io,json,struct,xml.etree.ElementTree as ET,argparse
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'varliklar/fontlar'
MANIFEST='glyph_plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
    buf=io.BytesIO();im.save(buf,'PNG',optimize=True);return buf.getvalue()
def read_png(data,size):
    with Image.open(io.BytesIO(data)) as im:
        assert im.format=='PNG' and im.mode=='L' and im.size==tuple(size)
        return im.copy()

def home_sources():
    import gorsel_yama_uret as G,gorsel_dogrula as D,home_menu as H
    rel='fpack/cmn/0000.fpk';old=(G.SOURCE/rel).read_bytes();new=bytearray(old)
    root=ET.parse(G.PATCH/'STKE08.xml')
    for node in root.findall('./patch/file'):
        a=node.attrib
        if a['disc']=='/'+rel:
            off=int(a['offset'],0);data=(G.PATCH/a['external']).read_bytes();assert len(data)==int(a['length'],0)
            if off+len(data)>len(new):assert a['resize']=='true';new.extend(bytes(off+len(data)-len(new)))
            new[off:off+len(data)]=data
    oldm=D.fpk(old)[5];newm=D.fpk(new)[5]
    oa=D.decode(oldm[4],oldm[3]);na=D.decode(newm[4],newm[3])
    oldt=D.u8(oa);newt=D.u8(na)
    names=[k for k in oldt if k.endswith('.brfnt')];assert len(names)==1
    name=names[0];assert name in newt
    return oldt[name][2],newt[name][2],sha(oa),name

def seq_sources():
    import seq_native_font as S,seq_native_dogrula as D,gorsel_yama_uret as G
    d=S.SOURCE.read_bytes();assert sha(d)==S.SOURCE_SHA
    root=ET.parse(G.PATCH/'STKE08.xml');nodes=root.findall('./patch/memory')
    D.verify(nodes)
    old=d[S.T:S.END];new=bytearray(old)
    for e in nodes:
        a=int(e.get('offset'),0)-S.VA;orig=bytes.fromhex(e.get('original'));val=bytes.fromhex(e.get('value'))
        assert old[a:a+len(orig)]==orig
        new[a:a+len(val)]=val
    return d,old,bytes(new),nodes

def export():
    import home_menu as H,seq_native_font as S
    f,F,arc_sha,name=home_sources()
    _,cmap,metrics,info=H.parse_font(f)
    _,newmap,newmetrics,newinfo=H.parse_font(F)
    required={ord(c) for x in H.home_rows(ROOT) for c in x['TR'] if c not in '\r\n'}|set(map(ord,'çÇğĞıİöÖşŞüÜ'))
    missing=sorted(required-set(cmap))
    assert len(missing)==13 and len(metrics)==108 and len(newmetrics)==121
    cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=newinfo
    im=Image.new('L',(cw*len(missing),ch))
    records=[]
    for i,c in enumerate(missing):
        gid=newmap[c];assert gid==len(metrics)+i
        sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1)
        g=Image.new('L',(cw,ch));px=g.load()
        for y in range(ch):
            for x in range(cw):
                xx=x0+x;yy=y0+y;off=ptr+sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
                v=F[off]>>(4 if xx%2==0 else 0)&15;px[x,y]=v*17
        assert g.getbbox();im.paste(g,(i*cw,0))
        records.append(dict(codepoint=c,glyph_id=gid,metric=list(newmetrics[gid]),sheet=sh,
                            native_rect=[x0,y0,x0+cw,y0+ch],png_rect=[i*cw,0,(i+1)*cw,ch]))
    d,old,new,nodes=seq_sources();atlas=S.decode(new[S.A-S.T:])
    seq=Image.new('L',(42,14));sr=[]
    for j,c in enumerate('COU'):
        x,y,z,w=(225,2+16*j,239,16+16*j)
        g=atlas.crop((x,y,z,w));assert any(v>>4 for v in g.getdata()) and all(v&15==15 for v in g.getdata())
        seq.paste(g,(14*j,0))
        sr.append(dict(codepoint=128+j,donor=c,donor_native_rect=list(struct.unpack_from('>4h',d,S.T+8*(ord(c)-32))),
                       native_rect=[x,y,z,w],png_rect=[14*j,0,14*j+14,14]))
    manifest={'version':1,'home':{'source_font_sha256':sha(f),'source_archive_sha256':arc_sha,'source_member':name,
                   'baseline_font_sha256':sha(F),'source_info':list(info),'source_count':len(metrics),
                   'required':sorted(required),'records':records,'png':'home_rfnt_glyphs.png','size':list(im.size)},
                 'seq':{'source_dol_sha256':sha(d),'source_guard_sha256':sha(old),'baseline_guard_sha256':sha(new),
                   'guard_start_offset':S.T,'atlas_offset':S.A,'native_size':[S.W,S.H],'records':sr,
                   'png':'seq_ia4_glyphs.png','size':list(seq.size)}}
    return manifest,{MANIFEST:(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8'),
                     manifest['home']['png']:png(im),manifest['seq']['png']:png(seq)}

class Plan:
    def __init__(self,m,read):
        assert m['version']==1
        self.m=m;self.read=read
    def home(self,f,required,missing,info,metrics):
        q=self.m['home'];assert q['source_font_sha256']==sha(f)
        # Text-only edits may add/remove ordinary characters already present in the source font.
        from home_menu import parse_font
        _,source_cmap,_,_=parse_font(f)
        assert (set(q['required']) ^ set(required)) <= set(source_cmap)
        assert q['source_info']==list(info) and q['source_count']==len(metrics)
        assert [r['codepoint'] for r in q['records']]==missing
        im=read_png(self.read(q['png']),q['size'])
        cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=info
        assert im.size==(cw*len(missing),ch)
        out={}
        for i,r in enumerate(q['records']):
            code=r['codepoint'];gid=len(metrics)+i;assert r['glyph_id']==gid
            sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1)
            assert r['sheet']==sh and r['native_rect']==[x0,y0,x0+cw,y0+ch]
            assert r['png_rect']==[i*cw,0,(i+1)*cw,ch]
            g=im.crop(tuple(r['png_rect']));assert g.getbbox() and all(v%17==0 for v in g.getdata())
            left,width,advance=r['metric'];assert -128<=left<=127 and 0<width<=cw and 0<advance<=255
            out[code]=(left,width,advance,g)
        return out
    def seq(self,d,r):
        import seq_native_font as S
        q=self.m['seq'];assert sha(d)==q['source_dol_sha256'] and sha(d[S.T:S.END])==q['source_guard_sha256']
        assert q['guard_start_offset']==S.T and q['atlas_offset']==S.A and q['native_size']==[S.W,S.H]
        im=read_png(self.read(q['png']),q['size']);assert im.size==(42,14)
        out=[]
        for j,(c,e) in enumerate(zip('COU',q['records'])):
            assert e['codepoint']==128+j and e['donor']==c and e['donor_native_rect']==list(r[ord(c)-32])
            assert e['native_rect']==[225,2+16*j,239,16+16*j] and e['png_rect']==[14*j,0,14*j+14,14]
            g=im.crop(tuple(e['png_rect']));assert all(v&15==15 for v in g.getdata()) and any(v>>4 for v in g.getdata())
            out.append(g)
        assert len(out)==3
        return out

def load(directory=ASSETS):
    m=json.loads((directory/MANIFEST).read_text(encoding='utf8'))
    def read(name):p=(directory/name).resolve();assert p.parent==directory.resolve();return p.read_bytes()
    return Plan(m,read)

def check(plan=None,baseline=False):
    import home_menu as H,seq_native_font as S
    plan=plan or load()
    f,F,arc,name=home_sources()
    required={ord(c) for x in H.home_rows(ROOT) for c in x['TR'] if c not in '\r\n'}|set(map(ord,'çÇğĞıİöÖşŞüÜ'))
    p=H.expand_font(f,required,plan=plan)
    assert p==F and plan.m['home']['source_member']==name and plan.m['home']['source_archive_sha256']==arc
    d,old,new,nodes=seq_sources();a,b=S.build(plan=plan);assert a==old and b==new
    patch=ET.Element('patch');S.add_memory(patch,plan=plan)
    assert [e.attrib for e in patch]==[e.attrib for e in nodes]
    if baseline:assert sha(p)==plan.m['home']['baseline_font_sha256'] and sha(b)==plan.m['seq']['baseline_guard_sha256']
    print('EDITABLE FONT PLAN HATA 0: HOME 13 glyph, SEQ 3 glyph, 114 RAM ranges all exact')

def main():
    ap=argparse.ArgumentParser()
    mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--export',action='store_true');mode.add_argument('--check',action='store_true')
    ap.add_argument('--baseline',action='store_true');ap.add_argument('--overwrite',action='store_true')
    args=ap.parse_args()
    if args.export:
        if (ASSETS/MANIFEST).exists() and not args.overwrite:raise SystemExit('Editable font inputs exist; --overwrite explicitly replaces them')
        m,b=export();p=Plan(m,lambda name:b[name]);check(p,baseline=True)
        ASSETS.mkdir(parents=True,exist_ok=True)
        for name,data in b.items():(ASSETS/name).write_bytes(data)
    else:check(baseline=args.baseline)
if __name__=='__main__':main()
