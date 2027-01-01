"""Editable native RM2E69 font plan: indexed 4-bit PNG strips and SHA-bound JSON records."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,io,json
import numpy as np
from PIL import Image,ImageDraw
import gfn_native as N

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RM2E69/kaynak2/DATA/files'
OUT=ROOT/'yama/riivolution/RM2E69/files'
ASSETS=ROOT/'varliklar/fontlar'
MANIFEST='gfn_plan.json'

def sha(b):return hashlib.sha256(b).hexdigest()

def png_bytes(strip):
    assert strip.ndim==2 and strip.dtype==np.uint8 and strip.max()<=15
    im=Image.fromarray(strip,'P')
    # Grayscale is a viewing palette only. Native palette is kept from the source GFN.
    im.putpalette([v for j in range(256) for v in [min(255,j*17)]*3])
    out=io.BytesIO();im.save(out,'PNG',bits=4,optimize=True)
    return out.getvalue()

def load_strip(data,w,h):
    with Image.open(io.BytesIO(data)) as im:
        assert im.format=='PNG' and im.mode=='P' and im.size==(w,h)
        p=np.asarray(im,dtype=np.uint8).copy()
    assert p.ndim==2 and p.shape==(h,w) and p.max()<=15
    return p

def export(source=SOURCE,out=OUT,from_source=False):
    from gfn_dogrula import verify_pair
    result={'version':1,'pixel_encoding':'4-bit native CI4 indices; PNG palette for viewing only','groups':{}}
    groups=result['groups'];files={}
    for p in sorted(source.rglob('*.gfn')):
        rel=p.relative_to(source).as_posix();a=p.read_bytes();s=sha(a)
        b=N.patch(a)[0] if from_source else (out/rel).read_bytes()
        kind,added,_,_=verify_pair(a,b)
        if s in groups:
            e=groups[s];assert e['baseline_output_sha256']==sha(b);e['paths'].append(rel)
            continue
        n,g,k,i,w,h,R,st=N.parse(a);nn,G,K,I,W,H,Q,ST=N.parse(b)
        assert st==ST and w==W
        e={'paths':[rel],'kind':kind,'stride':st,'source_size':[w,h],'output_size':[W,H],
           'source_count':n,'output_count':nn,'source_atlas_sha256':sha(a[i+48:i+48+w*h//2]),
           'source_palette_tail_sha256':sha(a[i+48+w*h//2:]),
           'baseline_output_sha256':sha(b),'added':{}}
        for c,d in N.TARGET.items():
            code=ord(c)
            if code in Q and code not in R:
                r=Q[code];e['added'][c]={'donor':d,'donor_record_hex':R[ord(d)].hex(),
                   'record_hex':r.hex(),'roi':list(N.rect(r))}
        assert len(e['added'])==added
        if added:
            name=s[:16]+'_strip.png';assert name not in files
            pixels=N.to_pixels(b[I+48:I+48+W*H//2],W,H)
            e['strip']=name;files[name]=png_bytes(pixels[h:])
        else:e['strip']=None;assert a==b
        groups[s]=e
    assert len(groups)==25 and len(files)==19 and sum(len(e['paths']) for e in groups.values())==44
    assert sum(len(e['added']) for e in groups.values())==113
    assert sum(len(e['paths'])*len(e['added']) for e in groups.values())==221
    files[MANIFEST]=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    return result,files

def render(a,s,e,stripdata=None):
    assert sha(a)==s
    n,g,k,i,w,h,R,st=N.parse(a);assert e['stride']==st and e['source_size']==[w,h] and e['source_count']==n
    assert sha(a[i+48:i+48+w*h//2])==e['source_atlas_sha256'] and sha(a[i+48+w*h//2:])==e['source_palette_tail_sha256']
    assert (e['kind']=='icon')==(st==12)
    missing=set() if st==12 else {c for c in N.TARGET if ord(c) not in R}
    extras=e['added'];assert set(extras)==missing and e['output_count']==n+len(missing)
    W,H=e['output_size'];assert W==w
    if not extras:
        assert H==h and e['strip'] is None and stripdata is None
        return a
    assert H>h and (H-h)%8==0 and stripdata is not None
    strip=load_strip(stripdata,W,H-h)
    records={};used=np.zeros(strip.shape,dtype=bool)
    for c,r in extras.items():
        d=r['donor'];assert d==N.TARGET[c] and R[ord(d)].hex()==r['donor_record_hex']
        record=bytes.fromhex(r['record_hex']);assert len(record)==16 and int.from_bytes(record[:2],'big')==ord(c)
        gw,gh,x,y=N.rect(record);assert list((gw,gh,x,y))==r['roi']
        assert gw>0 and gh>0 and y>=h and x+gw<=W and y+gh<=H
        q=used[y-h:y-h+gh,x:x+gw];assert not q.any();q[:]=True
        assert strip[y-h:y-h+gh,x:x+gw].any()
        records[ord(c)]=record
    assert not strip[~used].any()
    return N.assemble(a,records,strip)

class Plan:
    def __init__(self,manifest,read):
        assert manifest['version']==1
        self.groups=manifest['groups'];self.read=read;self.by_path={}
        for s,e in self.groups.items():
            assert len(s)==64
            for p in e['paths']:
                q=Path(p);assert not q.is_absolute() and '..' not in q.parts and p not in self.by_path
                self.by_path[p]=(s,e)
            name=e['strip']
            if name is not None:assert name==s[:16]+'_strip.png'
        assert len(self.groups)==25 and len(self.by_path)==44
    def rebuild(self,path,source_bytes):
        s,e=self.by_path[Path(path).as_posix()]
        stripdata=self.read(e['strip']) if e['strip'] is not None else None
        return render(source_bytes,s,e,stripdata)

def load(directory=ASSETS):
    manifest=json.loads((directory/MANIFEST).read_text(encoding='utf8'))
    def read(name):
        p=(directory/name).resolve();assert p.parent==directory.resolve()
        return p.read_bytes()
    plan=Plan(manifest,read)
    expected={e['strip'] for e in plan.groups.values() if e['strip'] is not None}
    assert {p.name for p in directory.glob('*_strip.png')}==expected
    return plan

def check(plan,source=SOURCE,out=OUT,baseline=False):
    from gfn_dogrula import verify_pair
    assert {p.relative_to(source).as_posix() for p in source.rglob('*.gfn')}==set(plan.by_path)
    assert {p.relative_to(out).as_posix() for p in out.rglob('*.gfn')}==set(plan.by_path)
    for rel,(s,e) in plan.by_path.items():
        a=(source/rel).read_bytes();got=plan.rebuild(rel,a);old=(out/rel).read_bytes()
        verify_pair(a,got)
        assert got==old,rel
        if baseline:assert sha(got)==e['baseline_output_sha256'],rel
    print('GFN PLAN HATA 0',len(plan.by_path),'payload byte-identical;',len(plan.groups),'source groups')

def main():
    ap=argparse.ArgumentParser()
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--export',action='store_true',help='Export a verified font plan from current patch')
    mode.add_argument('--check',action='store_true',help='Check editable plan against current patch')
    mode.add_argument('--rebuild-fonts',action='store_true',help='Rebuild only the 44 GFN outputs from plan')
    mode.add_argument('--preview',action='store_true',help='Create a derived strip overview in calisma/')
    ap.add_argument('--from-source',action='store_true',help='With export, regenerate default glyphs directly from source')
    ap.add_argument('--overwrite',action='store_true',help='With export, explicitly replace current editable plan')
    ap.add_argument('--baseline',action='store_true',help='With check, require original baseline SHA values')
    args=ap.parse_args()
    if args.export:
        if (ASSETS/MANIFEST).exists() and not args.overwrite:raise SystemExit('Plan exists; use --overwrite only to replace edited working inputs')
        manifest,blobs=export(from_source=args.from_source)
        plan=Plan(manifest,lambda name:blobs[name])
        if not args.from_source:check(plan,baseline=True)
        ASSETS.mkdir(parents=True,exist_ok=True)
        for name,data in blobs.items():(ASSETS/name).write_bytes(data)
    else:
        plan=load()
        if args.check:check(plan,baseline=args.baseline)
        elif args.rebuild_fonts:
            from gfn_dogrula import verify_pair
            result={}
            for rel in plan.by_path:
                a=(SOURCE/rel).read_bytes();b=plan.rebuild(rel,a);verify_pair(a,b);result[rel]=b
            for rel,b in result.items():
                p=OUT/rel;assert OUT.resolve() in p.resolve().parents;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
            check(plan)
        else:
            strips=[(e['paths'][0],e['strip']) for e in plan.groups.values() if e['strip']]
            width=780;canvas=Image.new('RGB',(width,90*len(strips)),(35,35,35));d=ImageDraw.Draw(canvas)
            for j,(rel,name) in enumerate(strips):
                im=Image.open(ASSETS/name).convert('RGB');im=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST)
                d.text((4,j*90+4),rel,fill='white');canvas.paste(im,(250,j*90+4))
            target=ROOT/'calisma/gfn_preview.png';target.parent.mkdir(exist_ok=True);canvas.save(target)
            print(target)
if __name__=='__main__':main()
