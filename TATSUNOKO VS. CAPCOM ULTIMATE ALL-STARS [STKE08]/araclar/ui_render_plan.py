"""Editable ordinary UI glyph/render crops; no original art, combat masks or archive copies."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,xml.etree.ElementTree as ET
from PIL import Image
import gorsel_yama_uret as G

ROOT=G.ROOT
ASSETS=ROOT/'varliklar/gorsel'
MANIFEST='ui_render_plan.json'

def selected(r):
    if r['EN']==r['TR'] or r['EN'] in ('BGM','MOVIES'):return False
    g,s=r['group'],r['style']
    return (g=='home' and s=='home_mask' or g=='main' and s=='title' or
            g=='play' and s in ('gold','normal','title','rank') or
            g=='gallery' and s in ('title','normal') or
            g=='stage' and s=='normal' and r['EN'] in ('OK','Back','Select') or
            g=='brres' and s in ('menu','menu_blur','menu_red','repeat_white','repeat_red'))

def rows():
    d=collections.defaultdict(lambda:collections.defaultdict(list))
    for r in G.csv_rows():
        if selected(r):
            for spec in r['targets'].split(';'):
                rel,i=spec.split('@');d[rel][int(i)].append(r)
    assert sum(len(v) for z in d.values() for v in z.values())==155
    return d

def target_key(rel,i,path):return rel+'@'+str(i)+'|'+path
def row_sig(r):return {k:r[k] for k in ('group','path','EN','TR','style')}

def chunks():
    root=ET.parse(G.PATCH/'STKE08.xml').getroot();d=collections.defaultdict(list)
    for e in root.findall('./patch/file'):
        a=e.attrib;rel=a['disc'].lstrip('/');p=(G.PATCH/a['external']).resolve()
        assert p.is_relative_to(G.PATCH.resolve())
        b=p.read_bytes();assert len(b)==int(a['length'],0)
        d[rel].append((int(a['offset'],0),b,a['resize']=='true'))
    return d

def native_targets(current=True):
    import gorsel_dogrula as D
    patches=chunks() if current else {}
    for rel,m in rows().items():
        original=(G.SOURCE/rel).read_bytes()
        if current:
            out=bytearray(original)
            for offset,b,resize in sorted(patches[rel]):
                if offset+len(b)>len(out):assert resize;out.extend(bytes(offset+len(b)-len(out)))
                out[offset:offset+len(b)]=b
            dst=D.fpk(out)
        for i,items in m.items():
            _,name,off,size,n=G.entry_for(original,i)
            raw,_=G.prs(original[off:off+size],n);assert len(raw)==n
            mod=D.decode(dst[i][4],dst[i][3]) if current else None
            is_u8=raw[:4]==bytes.fromhex('55aa382d')
            if is_u8:
                source={path:(o,sz) for j,path,o,sz in G.u8(raw)}
                patched=D.u8(mod) if current else {}
                for row in items:
                    path=row['path'];o,sz=source[path];q=raw[o:o+sz]
                    yield rel,i,row,q,q,o,sz,patched[path][2] if current else None
            else:
                source={'TEX0/'+t[0]:t for t in G.tex0_members(raw)}
                patched=D.tex0(mod) if current else {}
                for row in items:
                    path=row['path'];t=source[path];_,o,n,dat,sz,*_=t
                    q=G.fake_tpl(raw,t);ref=raw[o:o+n]
                    if current:
                        O,N,DAT,SZ=patched[path];assert (O,N,DAT,SZ)==(o,n,dat,sz)
                        target=G.fake_tpl(mod,t)
                    else:target=None
                    yield rel,i,row,q,ref,o+dat,sz,target

def sha(data):return hashlib.sha256(data).hexdigest()
def source_meta(q):
    w,h,fmt,off,size,tw,th,bs,palette,hdr=G.tpl_info(q)
    assert q[hdr+33]==q[hdr+34]==0
    return dict(size=[w,h],format=fmt,data_offset=off,data_size=size,tiles=[tw,th,bs],
                source_tpl_sha256=sha(q),native_metadata_sha256=sha(q[:off]+q[off+size:]),
                palette_count=len(palette),palette_rgba_sha256=sha(bytes(v for c in palette for v in c)))

def encode_crop(im,style):
    if style=='home_mask':
        assert im.mode=='RGBA' and im.getchannel('A').getextrema()==(255,255)
        src=im.convert('L');assert src.convert('RGBA').tobytes()==im.tobytes()
        mode='L';bbox=src.getbbox()
    else:src=im;mode='RGBA';bbox=src.getbbox(alpha_only=False)
    assert bbox
    crop=src.crop(bbox);buf=io.BytesIO();crop.save(buf,'PNG',optimize=True)
    asset=dict(mode=mode,canvas=list(im.size),roi=list(bbox),baseline_render_sha256=sha(im.tobytes()))
    # Ensure the saved crop is an exact editable representation, not a screenshot.
    assert decode_crop(buf.getvalue(),asset).tobytes()==im.tobytes()
    return asset,buf.getvalue()

def decode_crop(data,asset):
    x,y,X,Y=asset['roi'];w,h=asset['canvas'];mode=asset['mode']
    assert 0<=x<X<=w and 0<=y<Y<=h and mode in ('L','RGBA')
    with Image.open(io.BytesIO(data)) as crop:
        assert crop.format=='PNG' and crop.mode==mode and crop.size==(X-x,Y-y)
        canvas=Image.new(mode,(w,h));canvas.paste(crop,(x,y))
    return canvas.convert('RGBA')

def export(current=True):
    manifest={'version':1,'purpose':'ordinary existing UI render crops only; never original textures or combat/media artwork','assets':{},'targets':{}}
    blobs={}
    for rel,i,r,q,ref,o,sz,old in native_targets(current):
        spec=rel+'@'+str(i);source_sha=dict(x.split('=',1) for x in r['sha256'].split(';'))[spec]
        assert sha(ref)==source_sha
        im=G.render(q,r['TR'],r['style']);new=G.encode_tpl(q,im)
        assert len(new)==len(q) and new!=q
        if current:assert new==old,(spec,r['path'])
        a,png=encode_crop(im,r['style'])
        sig=row_sig(r)
        # Each logical label and actual source-dependent rendered variant has its own editable file.
        name=r['group']+'_'+sha(json.dumps([sig,a],ensure_ascii=False,sort_keys=True).encode('utf8')+png)[:16]+'.png'
        if name in blobs:assert blobs[name]==png and manifest['assets'][name]==a
        else:blobs[name]=png;manifest['assets'][name]=a
        key=target_key(rel,i,r['path']);assert key not in manifest['targets']
        manifest['targets'][key]={'row':sig,'source_sha256':source_sha,'native_member_offset':o,'native_member_size':sz,
                                  **source_meta(q),'mask':name,'baseline_encoded_tpl_sha256':sha(new)}
    assert len(manifest['targets'])==155
    blobs[MANIFEST]=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    return manifest,blobs

class Plan:
    def __init__(self,m,read):
        assert m['version']==1 and len(m['targets'])==155
        self.targets=m['targets'];self.assets=m['assets'];self.read=read
        expected={target_key(rel,i,r['path']) for rel,x in rows().items() for i,z in x.items() for r in z}
        assert set(self.targets)==expected and {e['mask'] for e in self.targets.values()}==set(self.assets)
        assert all(Path(name).name==name and name.endswith('.png') for name in self.assets)
    def render(self,q,r,rel,i,ref,o,sz):
        assert selected(r);key=target_key(rel,i,r['path']);e=self.targets[key]
        assert e['row']==row_sig(r) and e['source_sha256']==sha(ref)
        assert e['native_member_offset']==o and e['native_member_size']==sz
        assert all(e[k]==v for k,v in source_meta(q).items())
        a=self.assets[e['mask']]
        assert a['canvas']==e['size']
        return decode_crop(self.read(e['mask']),a)

def load(directory=ASSETS):
    m=json.loads((directory/MANIFEST).read_text(encoding='utf8'))
    assert {p.name for p in directory.glob('*.png')}==set(m['assets'])
    def read(name):p=(directory/name).resolve();assert p.parent==directory.resolve();return p.read_bytes()
    return Plan(m,read)

def check(plan=None,baseline=False):
    plan=plan or load();n=0
    for rel,i,r,q,ref,o,sz,old in native_targets(True):
        im=plan.render(q,r,rel,i,ref,o,sz);new=G.encode_tpl(q,im)
        assert new==old,(rel,i,r['path'])
        if baseline:
            e=plan.targets[target_key(rel,i,r['path'])]
            assert sha(new)==e['baseline_encoded_tpl_sha256'] and sha(im.tobytes())==plan.assets[e['mask']]['baseline_render_sha256']
        n+=1
    assert n==155
    print('EDITABLE UI RENDER HATA 0',n,'physical targets byte-identical')

def main():
    ap=argparse.ArgumentParser()
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--export',action='store_true')
    mode.add_argument('--check',action='store_true')
    ap.add_argument('--from-source',action='store_true',help='Export default render masks after translation table edits; do not compare old output')
    ap.add_argument('--overwrite',action='store_true')
    ap.add_argument('--baseline',action='store_true')
    a=ap.parse_args()
    if a.export:
        if (ASSETS/MANIFEST).exists() and not a.overwrite:raise SystemExit('Editable plan exists; --overwrite explicitly resets saved masks')
        m,b=export(current=not a.from_source)
        ASSETS.mkdir(parents=True,exist_ok=True)
        for name,data in b.items():(ASSETS/name).write_bytes(data)
    else:check(baseline=a.baseline)
if __name__=='__main__':main()
