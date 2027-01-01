"""Explicit local fallback: native contiguous world PAKs from owned E: disc.
Never commit or distribute these original-content output files. This option
requires local disk space (up to ~4.3 GiB) and a local source copy.
"""
import argparse,hashlib,mmap,struct,json,shutil
import xml.etree.ElementTree as ET
import pak_codec as pc
import world_overlay as w

def full(path,b,info,groups,target):
    ver,idx,start,al,rows,names=info;first=start+rows[0][4];header=bytearray(b[:first])
    mods={i:v for g,_ in groups for i,v in g.items()}
    fmt='>I4sIII' if ver==1 else '>I4sQII';step=20 if ver==1 else 24
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('wb+') as f:
        f.write(header)
        for i,r in enumerate(rows):
            if i in mods:
                flag,data,_=mods[i];size=len(data)
            else:flag,size=r[0],r[3];data=None
            struct.pack_into(fmt,header,idx+step*i,flag,r[1],r[2],size,f.tell()-start)
            if data is not None:f.write(data)
            else:
                a=start+r[4]
                for o in range(a,a+r[3],1<<20):f.write(b[o:min(a+r[3],o+(1<<20))])
        total=f.tell()
        if ver==3:pc.put(header,88,total-start)
        f.seek(0);f.write(header);f.flush()
        if ver==3:
            f.seek(64);h=hashlib.md5()
            while chunk:=f.read(1<<20):h.update(chunk)
            f.seek(8);f.write(h.digest())
    english_uses=changed_uses=0
    with target.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as out:
        ni=w.index(out);assert ni[:4]==info[:4] and ni[5]==info[5] and len(ni[4])==len(rows)
        for i,(r,q) in enumerate(zip(rows,ni[4])):
            assert r[1:3]==q[1:3]
            if r[1]==b'STRG':
                a=pc.parse_strg(pc.extract_member(b,info,i));z=pc.parse_strg(pc.extract_member(out,ni,i))
                aa=next(ss for lang,ss,_ in a[4] if lang=='ENGL');zz=next(ss for lang,ss,_ in z[4] if lang=='ENGL')
                english_uses+=len(aa);changed_uses+=sum(x!=y for x,y in zip(aa,zz))
                assert {lang:ss for lang,ss,_ in a[4] if lang!='ENGL'}=={lang:ss for lang,ss,_ in z[4] if lang!='ENGL'}
            if i in mods:
                data=pc.extract_member(out,ni,i);expected=mods[i][2]
                if r[1]==b'STRG':assert pc.parse_strg(data)[4]==pc.parse_strg(expected)[4]
                else:assert data[:len(expected)]==expected and all(x==255 for x in data[len(expected):])
            else:
                assert r[:4]==q[:4]
                a=start+r[4];z=start+q[4]
                for o in range(0,r[3],1<<20):assert b[a+o:a+min(r[3],o+(1<<20))]==out[z+o:z+min(r[3],o+(1<<20))]
    print(path,'CONTIGUOUS HATA 0',len(mods),'changed',total,'bytes',flush=True)
    return {'members':len(mods),'size':total,'glyphs':sum(n for _,n in groups),'english_uses':english_uses,'changed_uses':changed_uses}

def build(paths,combined=False,verify_only=False):
    snapshot=w.catalog_hash();m,rows,refs=w.inputs();assert snapshot==w.catalog_hash()
    stage=w.STAGE.parent/('localfull_check' if verify_only else 'localfull')
    stage.mkdir(exist_ok=True)
    xml=ET.Element('wiidisc',version='1');ET.SubElement(ET.SubElement(xml,'id',game='R3M'),'region',type='P')
    opts=ET.SubElement(xml,'options');sec=ET.SubElement(opts,'section',name='Metroid dünya yaması')
    op=ET.SubElement(sec,'option',name='Dünya Türkçe (yerel tam PAK + küçük yama)',id='r3mp01-world-local',default='0')
    ET.SubElement(ET.SubElement(op,'choice',name='Etkin'),'patch',id='r3mp01-world-local');patch=ET.SubElement(xml,'patch',id='r3mp01-world-local')
    hashes=json.loads((w.ROOT/'ceviri/world_source_hashes.json').read_text(encoding='utf8'))
    results={}
    if combined:
        inplace=w.STAGE.parent/(w.STAGE.name+'_inplace')
        w.check_catalog_snapshot(inplace,snapshot)
        inv=json.loads((inplace/'manifest.json').read_text(encoding='utf8'))
        # Sparse patches for an archive are omitted completely when replacing
        # that archive with its locally rebuilt contiguous version.
        paths={path for path,d in inv.items() if d['overflow']}
        for path,d in inv.items():
            if path in paths:continue
            for seg in d['segments']:
                rel=seg['file'];src=(inplace/rel).resolve();dst=(stage/rel).resolve()
                assert src.is_relative_to(inplace.resolve()) and dst.is_relative_to(stage.resolve())
                assert w.digest(src.read_bytes())==seg['sha256']
                if not verify_only:
                    dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
                ET.SubElement(patch,'file',disc='/'+path,external='/riivolution/'+rel,offset=str(seg['offset']),length=str(seg['size']),resize='false')
            requested={i for (i,j),(_,en,tr,k) in refs.get(path,{}).items() if en!=tr}
            assert requested<=set(d['modified'])
            results[path]={'mode':'inplace','members':len(d['modified']),'patch_bytes':sum(x['size'] for x in d['segments']),'glyphs':d['glyphs'],'english_uses':len(refs.get(path,{})),'changed_uses':sum(en!=tr for _,en,tr,k in refs.get(path,{}).values())}
    for path,a in m['archives'].items():
        if path not in paths:continue
        raw=w.acquire(path,a['size'])
        try:
            with raw.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
                assert w.digest(b)==hashes[path]
                info=w.index(b);g=w.modifications(path,b,info,refs.get(path,{}),a,rows)
                if not g:continue
                rel='R3MP01_world_local/'+path;output=(stage/rel).resolve();assert output.is_relative_to(stage.resolve())
                try:
                    results[path]={'mode':'localfull',**full(path,b,info,g,output)}
                    assert results[path]['english_uses']==len(refs.get(path,{})) and results[path]['changed_uses']==sum(en!=tr for _,en,tr,k in refs.get(path,{}).values())
                finally:
                    if verify_only and output.exists():output.unlink()
                ET.SubElement(patch,'file',disc='/'+path,external='/riivolution/'+rel)
        finally:raw.unlink()
    assert snapshot==w.catalog_hash(),'CSV changed; rerun'
    (stage/'check_manifest.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    if not verify_only:
        ET.indent(xml);ET.ElementTree(xml).write(stage/'R3MP01-world.xml',encoding='utf-8',xml_declaration=True)
        print('Local output only:',stage)
    print('COMBINED HATA 0',len(results),'targets',sum(d['members'] for d in results.values()),'members',sum(d['glyphs'] for d in results.values()),'glyphs',sum(d.get('size',0) for d in results.values()),'locally rebuilt bytes',sum(d.get('patch_bytes',0) for d in results.values()),'sparse bytes',sum(d['english_uses'] for d in results.values()),'English uses',sum(d['changed_uses'] for d in results.values()),'changed uses',flush=True)
    return results

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--path',action='append');ap.add_argument('--all-local',action='store_true')
    ap.add_argument('--from-inplace',action='store_true');ap.add_argument('--verify-only',action='store_true')
    a=ap.parse_args();assert a.path or a.all_local or a.from_inplace,'Explicit --path, --all-local or --from-inplace required'
    m,_,_=w.inputs()
    paths=set(a.path or []) if not a.all_local else {p for p,d in m['archives'].items() if d['counts'].get('STRG',0) or d['fonts']}
    assert paths<=set(m['archives'])
    build(paths,a.from_inplace,a.verify_only)
