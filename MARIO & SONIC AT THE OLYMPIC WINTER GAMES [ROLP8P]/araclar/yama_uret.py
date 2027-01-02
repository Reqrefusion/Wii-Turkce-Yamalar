# Reproduce ROLP8P PAL native text/font + HOME patch, with guarded staging.
import csv,hashlib,json,collections,re,os,tempfile
from xml.etree.ElementTree import Element,SubElement,indent,tostring
from format import GAME,SOURCE,sources,one,records,onepack,replace_text
from font import Native,patch,TURKISH
import home,tls_ui,grade_ci8,grade_team,pause_native,header_native,competition_native
ID='ROLP8P';ROOT=GAME/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
    result={};rows=[]
    for p in [GAME/'ceviri/metin.csv']:
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            assert int(r['id'])==len(rows) and r['EN'] not in result
            assert r['TR'] or not r['EN'],(p.name,r['id'])
            assert r['scope']!='original' or r['TR']==r['EN']
            result[r['EN']]=r['TR'];rows.append(r)
    assert len(rows)==3417 and sum(int(r['adet']) for r in rows)==12560
    return result,rows
def main():
    import argparse
    from pathlib import Path
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=ROOT);target=ap.parse_args().hedef
    lookup,rows=load();libraries={a:Native(a) for a in ('16_9','4_3')}
    inputs={p:sha(p.read_bytes()) for p in sorted((GAME/'ceviri').glob('*.csv'))}
    cfg=Element('wiidisc',version='1',root='/riivolution');SubElement(cfg,'id',game='ROLP',developer='8P')
    opts=SubElement(cfg,'options');sec=SubElement(opts,'section',name='Mario & Sonic');opt=SubElement(sec,'option',name='Türkçe',id='tr',default='1');choice=SubElement(opt,'choice',name='Etkin');SubElement(choice,'patch',id='tr')
    pa=SubElement(cfg,'patch',id='tr')
    (GAME/'calisma').mkdir(exist_ok=True);stage=tempfile.TemporaryDirectory(prefix='ROLP8P-',dir=GAME/'calisma');st=__import__('pathlib').Path(stage.name)
    files=[];counter=collections.Counter();rt=ch=ng=0
    def stagefile(path,old,new,kind,**extra):
        if old==new:return
        target=st/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(new)
        SubElement(pa,'file',disc='/'+path,external=ID+'/files/'+path,resize='true')
        files.append(dict(path=path,kind=kind,source=sha(old),output=sha(new),size=len(new),**extra))
    try:
        for p in sources():
            old=p.read_bytes();ref,data=one(old);rr=records(ref,data)
            n=len(rr);changed=sum(lookup[x[-1]]!=x[-1] for x in rr);rt+=n;ch+=changed;counter.update(x[-1] for x in rr)
            base='message/'+p.relative_to(SOURCE).as_posix()
            if changed:
                new=onepack(old,replace_text(ref,data,lookup))
                stagefile(base,old,new,'one',runtime=n,changed=changed)
            needed=''.join(re.sub(r'<[^>]*>','',lookup[x[-1]]) for x in rr)
            needed=''.join(sorted(set(needed)))
            inf=p.with_suffix('.inf');bpp=p.with_suffix('.bpp');a,b=inf.read_bytes(),bpp.read_bytes()
            aa,bb,added=patch(a,b,needed,libraries[p.parent.name]);ng+=added
            stagefile(base[:-3]+'inf',a,aa,'inf',glyphs=added)
            stagefile(base[:-3]+'bpp',b,bb,'bpp')
        assert rt==12560 and len(counter)==3417 and all(counter[r['EN']]==int(r['adet']) for r in rows)
        for fn in ('home.csv','home_nosave.csv','homeBtn_ENG.arc'):
            old=(home.SOURCE/fn).read_bytes();new=home.archive(old) if fn.endswith('.arc') else home.csv_patch(fn,old)
            stagefile('hbm/HomeButton2/'+fn,old,new,'home')
        for path,old,new,labels,pixels in tls_ui.patches():
            stagefile(path,old,new,'tls_ui',labels=labels,pixels=pixels)
        for path,old,new,labels,pixels in grade_ci8.patches():
            stagefile(path,old,new,'grade_ci8',labels=labels,pixels=pixels)
        for path,old,new,labels,pixels in grade_team.patches():
            stagefile(path,old,new,'grade_team',labels=labels,pixels=pixels)
        for path,old,new,labels,pixels in pause_native.patches():
            stagefile(path,old,new,'pause_native',labels=labels,pixels=pixels)
        for path,old,new,labels,pixels in header_native.patches():
            stagefile(path,old,new,'header_native',labels=labels,pixels=pixels)
        for path,old,new,labels,pixels in competition_native.patches():
            stagefile(path,old,new,'competition_native',labels=labels,pixels=pixels)
        import kayis
        for path,old,new in kayis.patches():
            stagefile(path,old,new,'strap')
        assert all(sha(p.read_bytes())==v for p,v in inputs.items()),'CSV changed while producing'
        mf=target.parent/'manifest.json';dst=target/ID/'files';dst.mkdir(parents=True,exist_ok=True)
        if mf.exists():
            prior=json.loads(mf.read_text(encoding='utf8'))
            for rec in prior['files']:
                q=dst/rec['path'];assert q.is_relative_to(dst) and q.exists() and sha(q.read_bytes())==rec['output'],q
        else:assert not any(q.is_file() for q in dst.rglob('*'))
        for rec in files:
            q=dst/rec['path'];assert q.is_relative_to(dst);q.parent.mkdir(parents=True,exist_ok=True);os.replace(st/rec['path'],q)
        if mf.exists():
            keep={r['path'] for r in files}
            for rec in prior['files']:
                if rec['path'] not in keep:
                    q=dst/rec['path'];assert q.is_relative_to(dst);q.unlink()
        indent(cfg,space='  ');(target/(ID+'.xml')).write_bytes(b'<?xml version="1.0" encoding="utf-8"?>\n'+tostring(cfg,encoding='utf-8')+b'\n')
        mf.write_text(json.dumps({'id':ID,'runtime':rt,'changed':ch,'unique':len(rows),'glyphs':ng,'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print('runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'files',len(files),'bytes',sum(r['size'] for r in files))
    finally:
        assert st.resolve().is_relative_to((GAME/'calisma').resolve()) and st.name.startswith('ROLP8P-')
        stage.cleanup()
if __name__=='__main__':main()
