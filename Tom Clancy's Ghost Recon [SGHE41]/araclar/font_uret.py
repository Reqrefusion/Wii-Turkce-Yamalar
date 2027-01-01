"""SGHE41 editable font plan and LA native strip tools (source assets remain external)."""
from pathlib import Path
import json,io,argparse
import numpy as np
from PIL import Image,ImageDraw
import font_native as N

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SGHE41/kaynak/DATA/files/art/FE/fonts'
OUT=ROOT/'yama/riivolution/SGHE41/files/art/FE/fonts'
ASSETS=ROOT/'varliklar/fontlar'
MANIFEST='font_plan.json'
def png(strip):
    im=Image.fromarray(strip,'LA');out=io.BytesIO();im.save(out,'PNG',optimize=True)
    return out.getvalue()
def load_strip(data,size):
    with Image.open(io.BytesIO(data)) as im:
        assert im.format=='PNG' and im.mode=='LA' and list(im.size)==size
        a=np.asarray(im,dtype=np.uint8).copy()
    assert a.shape==(size[1],size[0],2)
    return a

def export(source=SOURCE):
    manifest={'version':1,'format':'GX IA8 native two channels; editable LA PNG strips','fonts':{}}
    blobs={}
    for name in N.FONTS:
        b=(source/name).read_bytes();p=N.parse(b);e,strip=N.make_plan(b)
        q=N.rebuild(b,e,strip)
        info={'source_sha256':N.sha(b),'baseline_output_sha256':N.sha(q),
              'page_size':p['ps'],'page_count':p['pc'],'render_height':p['rh'],
              'source_record_count':len(p['records']),'mip_counts':[len(pg) for pg in p['pages']],
              'source_declared_TR':''.join(c for c in 'çÇğĞıİöÖşŞüÜ' if ord(c) in p['cells']),
              'source_resource_table':[list(r) for r in p['entries']],'glyphs':e}
        if strip is None:info.update(strip=None,strip_size=None)
        else:
            path=name.removesuffix('.res')+'_strip.png'
            info.update(strip=path,strip_size=[strip.shape[1],strip.shape[0]]);blobs[path]=png(strip)
        manifest['fonts'][name]=info
    blobs[MANIFEST]=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
    return manifest,blobs

class Plan:
    def __init__(self,manifest,read):
        assert manifest['version']==1 and set(manifest['fonts'])==set(N.FONTS)
        self.fonts=manifest['fonts'];self.read=read
        assert {n for n,x in self.fonts.items() if x['strip'] is not None}==set(N.PATCH_FONTS)
        for name,e in self.fonts.items():
            if e['strip'] is not None:assert e['strip']==name.removesuffix('.res')+'_strip.png'
    def source_and_strip(self,name,b):
        e=self.fonts[name];assert N.sha(b)==e['source_sha256']
        p=N.parse(b)
        assert p['ps']==e['page_size'] and p['pc']==e['page_count'] and p['rh']==e['render_height']
        assert len(p['records'])==e['source_record_count'] and [len(pg) for pg in p['pages']]==e['mip_counts']
        assert [list(r) for r in p['entries']]==e['source_resource_table']
        strip=load_strip(self.read(e['strip']),e['strip_size']) if e['strip'] else None
        return e['glyphs'],strip
    def rebuild(self,name,b):
        e,strip=self.source_and_strip(name,b)
        return N.rebuild(b,e,strip)

def load(directory=ASSETS):
    manifest=json.loads((directory/MANIFEST).read_text(encoding='utf8'))
    def read(name):
        p=(directory/name).resolve();assert p.parent==directory.resolve()
        return p.read_bytes()
    plan=Plan(manifest,read)
    assert {p.name for p in directory.glob('*_strip.png')}=={e['strip'] for e in plan.fonts.values() if e['strip']}
    return plan

def build_fonts(source=SOURCE,plan=None):
    plan=plan or load()
    result={}
    for name in N.FONTS:
        a=(source/name).read_bytes();b=plan.rebuild(name,a)
        if name in N.PATCH_FONTS:result[name]=b
        else:assert a==b
    return result

def check(plan=None,source=SOURCE,out=OUT,baseline=False):
    plan=plan or load();result=build_fonts(source,plan)
    assert set(result)=={p.name for p in out.glob('*.res')}
    for name,b in result.items():
        assert b==(out/name).read_bytes(),name
        if baseline:assert N.sha(b)==plan.fonts[name]['baseline_output_sha256']
    print('FONT PLAN HATA 0',len(result),'native .res payloads byte-identical')
    return result

def main():
    ap=argparse.ArgumentParser()
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--export',action='store_true')
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--rebuild-fonts',action='store_true')
    mode.add_argument('--preview',action='store_true')
    ap.add_argument('--overwrite',action='store_true')
    ap.add_argument('--baseline',action='store_true')
    args=ap.parse_args()
    if args.export:
        if (ASSETS/MANIFEST).exists() and not args.overwrite:raise SystemExit('Plan exists; --overwrite intentionally resets edited inputs')
        m,blobs=export();p=Plan(m,lambda name:blobs[name]);assert len(build_fonts(plan=p))==3
        ASSETS.mkdir(parents=True,exist_ok=True)
        for name,data in blobs.items():(ASSETS/name).write_bytes(data)
    elif args.check:check(baseline=args.baseline)
    elif args.rebuild_fonts:
        plan=load();res=build_fonts(plan=plan)
        from font_dogrula import verify_pair
        for name,b in res.items():
            a=(SOURCE/name).read_bytes();e,strip=plan.source_and_strip(name,a);verify_pair(a,b,e,strip)
        OUT.mkdir(parents=True,exist_ok=True)
        for name,b in res.items():(OUT/name).write_bytes(b)
        check(plan)
    else:
        plan=load();canvas=Image.new('RGB',(720,360),'white');d=ImageDraw.Draw(canvas)
        for j,name in enumerate(N.PATCH_FONTS):
            e=plan.fonts[name];a=load_strip(plan.read(e['strip']),e['strip_size'])
            im=Image.fromarray(255-a[:,:,0],'L').convert('RGB').resize((a.shape[1]*3,a.shape[0]*2),Image.Resampling.NEAREST)
            d.text((4,j*120),name,fill='black');canvas.paste(im,(120,j*120+5))
        target=ROOT/'calisma/font_preview.png';target.parent.mkdir(exist_ok=True);canvas.save(target);print(target)
if __name__=='__main__':main()
