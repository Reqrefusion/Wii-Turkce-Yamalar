import csv,hashlib,json,struct,tempfile,os,collections
from pathlib import Path
from xml.etree.ElementTree import Element,SubElement,indent,tostring
from format import GAME,SOURCE,sources,unpack,repack,chunks,texts,textpack
from font import Library,patch,parse_tex,parse_font,TURKISH
import home
import ui_hold as UI
ID='R3RP8P'
ROOT=GAME/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
    lookup={};runtime=0;rows=[]
    for p in [GAME/'ceviri/metin.csv']:
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                assert r['EN'] not in lookup and int(r['id'])==len(rows)
                assert r['TR'] or r['EN']=='',(p.name,r['id'])
                assert r['scope']!='original' or r['TR']==r['EN']
                lookup[r['EN']]=r['TR'];runtime+=int(r['adet']);rows.append(r)
    assert len(lookup)==2759 and runtime==12820
    return lookup,rows
def relocation(old,count):
    assert old[:4]==b'RELO' and old[16:20]==b'PTEX'
    n=struct.unpack_from('>I',old,8)[0]
    current=list(struct.iter_unpack('>II',old[20:16+n]))
    assert current==[(65536,28+32*j) for j in range(len(current)-1)]+[(0,0)]
    b=bytearray(old[:20])+bytearray(b''.join(struct.pack('>II',65536,28+j*32) for j in range(count)))+bytearray(8)
    struct.pack_into('>I',b,8,len(b)-16);b+=b'\0'*((-len(b))%64);struct.pack_into('>I',b,4,len(b));return bytes(b)
def patchfile(p,old,lookup,lib,needed):
    blocks=unpack(old);out=[];runtime=changed=glyphs=0
    for i,block in enumerate(blocks):
        cs=list(chunks(block));new={};ptex=next((d for m,o,d in cs if m==b'PTEX'),None);font=next((d for m,o,d in cs if m==b'FONT'),None)
        if font is not None:
            assert ptex is not None
            pt,ft,n=patch(p,ptex,font,lib,needed,block_index=i)
            if n:new[b'PTEX']=pt;new[b'FONT']=ft;glyphs+=n
        if ptex is not None:
            candidate=new.get(b'PTEX',ptex)
            ui=UI.patch_pt(p.relative_to(SOURCE).as_posix(),candidate)
            if ui!=candidate:new[b'PTEX']=ui
        if i and newpt is not None:
            # Relocation chunk immediately follows its data block (validated source-wide).
            assert cs and cs[0][0]==b'RELO'
        bb=[]
        for m,o,d in cs:
            result=new.get(m,d)
            if m==b'TEXT':
                rr=texts(d);runtime+=len(rr);changed+=sum(lookup[v]!=v for _,v,_ in rr)
                if any(lookup[v]!=v for _,v,_ in rr):result=textpack(d,lookup)
            if m==b'RELO' and d[16:20]==b'PTEX' and i and newpt is not None:result=relocation(d,struct.unpack_from('>I',newpt,24)[0])
            bb.append(result)
        out.append(b''.join(bb))
        newpt=new.get(b'PTEX')
    result=repack(old,out)
    return result,runtime,changed,glyphs
def main():
    lookup,rows=load();needed=''.join(set(''.join(lookup.values())))+TURKISH
    lib=Library(sorted(SOURCE.rglob('*.stz')))
    ROOT.mkdir(parents=True,exist_ok=True)
    dst=ROOT/ID/'files'/'Resource'/'SumoToolResources'
    dst.mkdir(parents=True,exist_ok=True)
    cfg=Element('wiidisc',version='1',root='/riivolution');SubElement(cfg,'id',game='R3RP',developer='8P')
    opts=SubElement(cfg,'options');sec=SubElement(opts,'section',name='Türkçe Yama');opt=SubElement(sec,'option',name='Türkçe',id='tr',default='1');choice=SubElement(opt,'choice',name='Etkin');SubElement(choice,'patch',id='tr')
    pa=SubElement(cfg,'patch',id='tr')
    records=[];system=[];rt=ch=ng=0
    inputs={p:sha(p.read_bytes()) for p in sorted((GAME/'ceviri').glob('*.csv'))}
    stage=Path(tempfile.mkdtemp(prefix='R3RP8P-',dir=GAME/'calisma'))
    allcounts=collections.Counter()
    try:
        for p in sources():
            old=p.read_bytes();result,n,k,g=patchfile(p,old,lookup,lib,needed);rt+=n;ch+=k;ng+=g
            for block in unpack(old):
                for m,o,d in chunks(block):
                    if m==b'TEXT':allcounts.update(v for _,v,_ in texts(d))
            if old==result:continue
            rel=p.relative_to(SOURCE);file=stage/rel;file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes(result)
            path='Resource/SumoToolResources/'+rel.as_posix()
            SubElement(pa,'file',disc='/'+path,external=ID+'/files/'+path,resize='true')
            records.append(dict(path=path,source=sha(old),output=sha(result),size=len(result),runtime=n,changed=k,glyphs=g))
            if len(records)%30==0:print('staged',len(records),rt,ch,ng,flush=True)
        for fn in ('home.csv','home_nosave.csv','homeBtn_ENG.arc'):
            old=(home.SOURCE/fn).read_bytes()
            result=home.archive(old) if fn.endswith('.arc') else home.csv_patch(fn,old)
            assert result!=old
            q=stage/'home'/fn;q.parent.mkdir(exist_ok=True);q.write_bytes(result)
            path='Resource/System/HomeButton2/'+fn
            SubElement(pa,'file',disc='/'+path,external=ID+'/files/'+path,resize='true')
            system.append(dict(path=path,source=sha(old),output=sha(result),size=len(result)))
        import strap
        old=strap.SOURCE.read_bytes();result=strap.patch(old);assert result!=old
        (stage/'home'/Path(strap.PATH).name).write_bytes(result)
        SubElement(pa,'file',disc='/'+strap.PATH,external=ID+'/files/'+strap.PATH,resize='true')
        system.append(dict(path=strap.PATH,source=sha(old),output=sha(result),size=len(result),csv=sha((GAME/'ceviri/strap.csv').read_bytes())))
        assert rt==12820 and len(allcounts)==2759
        assert all(allcounts[r['EN']]==int(r['adet']) for r in rows)
        assert all(sha(p.read_bytes())==h for p,h in inputs.items()),'translation CSV changed during build'
        # Before writing any output, verify existing generated files have not been edited since prior manifest.
        mf=GAME/'yama/manifest.json'
        if mf.exists():
            prior=json.loads(mf.read_text(encoding='utf8'))
            for rec in prior['files']+prior.get('system',[]):
                q=ROOT/ID/'files'/rec['path'];assert q.exists() and sha(q.read_bytes())==rec['output'],q
        else:
            assert not any(dst.rglob('*.stz')),'existing output without manifest'
        for rec in records:
            rel=Path(rec['path']).relative_to('Resource/SumoToolResources');q=dst/rel;q.parent.mkdir(parents=True,exist_ok=True);os.replace(stage/rel,q)
        for rec in system:
            q=ROOT/ID/'files'/rec['path'];q.parent.mkdir(parents=True,exist_ok=True);os.replace(stage/'home'/q.name,q)
        if mf.exists():
            newpaths={r['path'] for r in records}
            for rec in prior['files']:
                if rec['path'] not in newpaths:
                    q=ROOT/ID/'files'/rec['path'];assert q.is_relative_to(dst);q.unlink()
        indent(cfg,space='  ');(ROOT/(ID+'.xml')).write_bytes(b'<?xml version="1.0" encoding="utf-8"?>\n'+tostring(cfg,encoding='utf-8')+b'\n')
        mf.write_text(json.dumps({'id':ID,'runtime':rt,'changed':ch,'unique':len(rows),'glyphs':ng,'files':records,'system':system},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print('runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'files',len(records),'bytes',sum(r['size'] for r in records),flush=True)
    finally:
        # Only own staging files; leave directory for inspection if interrupted.
        for q in stage.rglob('*'):
            if q.is_file():q.unlink()
        for q in sorted((q for q in stage.rglob('*') if q.is_dir()),key=lambda q:len(q.parts),reverse=True):q.rmdir()
        stage.rmdir()
if __name__=='__main__':
    (GAME/'calisma').mkdir(exist_ok=True)
    main()
