"""Sengoku Basara native partial translation producer. Requires original WIT extractions."""
from format import *
from font import patch
import json,xml.etree.ElementTree as ET,tempfile,os
TAG=re.compile(r'\[\[([0-9a-f]{4})\]\]')
CONTROL=re.compile(r'\[\[[0-9a-f]{4}\]\]|\n')
INV={v:k for k,v in OUTPUT_GLYPHS.items()}
FONTROOT='msg/ascii/eng'
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(t):
    z=[];i=0
    while i<len(t):
        m=TAG.match(t,i)
        if m:z.append(int(m[1],16));i=m.end()
        else:z.append(0xfffe if t[i]=='\n' else INV[t[i]]);i+=1
    return z
def tables():
    lookup={};expected={};hashes={};filled=0;idx=0;eligible={}
    scopefile=GAME/'ceviri/ingilizce_kapsam.json';scope_raw=scopefile.read_bytes();scope=json.loads(scope_raw);hashes[scopefile]=sha(scope_raw)
    for p in ((GAME/'ceviri')/'metin.csv',):
        raw=p.read_bytes();hashes[p]=sha(raw)
        for r in csv.DictReader(raw.decode('utf-8-sig').splitlines(keepends=True)):
            en,tr=r['EN'],r['TR'];assert int(r['id'])==idx and en not in expected;idx+=1
            expected[en]=int(r['adet'])
            if r['id'] in scope['eligible_ids_runtime']:eligible[en]=scope['eligible_ids_runtime'][r['id']]
            if not tr:continue
            assert en in eligible,('non-English translation',r['id'])
            filled+=1
            assert CONTROL.findall(en)==CONTROL.findall(tr),('ordered tag/newline signature mismatch',r['id'])
            if en!=tr:lookup[en]=encode(tr)
    assert len(eligible)==scope['eligible_unique'] and sum(eligible.values())==scope['eligible_runtime']
    return lookup,expected,eligible,hashes,filled
def pack_msg(d,lookup):
    pool,base,rows=messages(d);out=bytearray(d[:base]);words=[];counter=collections.Counter();changes=0;oldend=0
    for j,(o,l,q) in sorted(enumerate(rows),key=lambda v:v[1][0]):
        if q is None:continue
        assert o==oldend,(o,oldend);oldend=o+l
        new=[];k=0
        for s,e,t in segments(q):
            counter[t]+=1
            if t not in lookup:continue
            new+=q[k:s];new+=lookup[t];k=e;changes+=1
        new+=q[k:]
        struct.pack_into('>II',out,16+j*8,len(words),len(new));words+=new
    delta=len(words)-oldend
    for j,(o,l,q) in enumerate(rows):
        if q is None:
            assert o>=oldend
            struct.pack_into('>II',out,16+j*8,o+delta,l)
    struct.pack_into('>I',out,8,pool+delta)
    out+=struct.pack('>'+'H'*len(words),*words)+d[base+oldend*2:]
    if not changes:assert out==d
    return bytes(out),counter,changes
def pack_arc(b,repl):
    entries=arc(b);out=bytearray(b[:8+80*len(entries)])
    for name,typ,c,s,o,a in sorted(entries,key=lambda e:e[4]):
        if a in repl:
            raw=repl[a];payload=zlib.compress(raw,9);s=len(raw)*8|(s&7)
        else:payload=b[o:o+c]
        struct.pack_into('>4I',out,a+64,typ,len(payload),s,len(out));out+=payload
    if not repl:assert out==b
    return bytes(out)
def main(check=False):
    lookup,expected,eligible,hashes,filled=tables();font=patch();
    from gfx_menu import load as gfx_load,patch as gfx_patch,PATH as gfx_path
    graphics=gfx_load();gc=collections.Counter();gcache={};hashes[gfx_path]=sha(gfx_path.read_bytes());cache={};observed=collections.Counter();english=collections.Counter();other_assets=0;manifest={};changed=0
    target=GAME/'yama/riivolution';work=GAME/'calisma'
    if not check:work.mkdir(exist_ok=True)
    oldmanifest=target/'SB3P08.manifest.json'
    old=json.loads(oldmanifest.read_text(encoding='utf8')) if oldmanifest.exists() else None
    if old:
        for path,rec in old['files'].items():assert sha((target/'SB3P08/files/nativeWii'/path).read_bytes())==rec['output'],path
        assert sha((target/'SB3P08.xml').read_bytes())==old['xml_sha']
    else:assert not (target/'SB3P08').exists() and not (target/'SB3P08.xml').exists()
    from contextlib import nullcontext
    with (nullcontext(target) if check else tempfile.TemporaryDirectory(prefix='sb3_stage_',dir=work)) as tmp:
        stage=Path(tmp);src_hashes={}
        def emit(path,b,new):
            out=stage/'SB3P08/files/nativeWii'/path
            if check:assert out.read_bytes()==new,path
            else:out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(new)
            manifest[path]={'source':sha(b),'output':sha(new),'size':len(new)}
        from hbm_menu import build as hbm_build,PATH as hbm_path,SOURCE as hbm_source
        from strap_menu import build as strap_build,PATH as strap_path,SOURCE as strap_source
        raw,new=hbm_build();src_hashes[hbm_source/hbm_path]=sha(raw);emit(hbm_path,raw,new)
        raw,new=strap_build(pack_arc);src_hashes[strap_source/strap_path]=sha(raw);emit(strap_path,raw,new)
        for fn in ('home.csv','home_labels.csv','strap_labels.csv'):
            p=GAME/'ceviri'/fn;hashes[p]=sha(p.read_bytes())
        for name,new in font.items():
            path=FONTROOT+'/'+name;b=(SOURCE/path).read_bytes();emit(path,b,new)
        for path,p in sources():
            b=p.read_bytes();src_hashes[p]=sha(b)
            if b[:4]!=b'\0CRA':continue
            repl={}
            entries=arc(b);palettes={e[0]:e for e in entries if e[1]==0x619cf7e7}
            for e in entries:
                name,typ,c,s,o,a=e
                if typ==MSGT:
                    raw=item(b,e);lang=next((x for x in name.split('\\') if x in ('eng','ger','fre','spa','ita','jpn','usa')),'neutral');targetlang=lang in ('eng','neutral');h=(sha(raw),targetlang)
                    if h not in cache:cache[h]=pack_msg(raw,lookup if targetlang else {})
                    new,counts,n=cache[h];observed.update(counts)
                    if targetlang:english.update(counts);changed+=n
                    else:other_assets+=1;assert new==raw and n==0
                    if n:repl[a]=new
                elif typ==0x241f5deb and name in graphics:
                    raw=item(b,e);pal=item(b,palettes[name]) if name in palettes else None;rr=graphics[name];key=(name,sha(raw),sha(pal) if pal else '')
                    if key not in gcache:gcache[key]=gfx_patch(raw,pal,rr)
                    repl[a]=gcache[key];gc[name]+=1
                elif path=='rom/eng/basara.arc':
                    for fn,new in font.items():
                        if name==('msg\\ascii\\eng\\'+fn.rsplit('.',1)[0]) and typ in (0x1d609ffb,0x241f5deb):
                            raw=item(b,e);assert raw==(SOURCE/FONTROOT/fn).read_bytes();repl[a]=new
            if repl:emit(path,b,pack_arc(b,repl))
        assert gc==collections.Counter({k:int(v[0]['copies']) for k,v in graphics.items()}),gc
        assert observed==collections.Counter(expected),(len(observed),len(expected),list((observed-collections.Counter(expected)).items())[:5])
        assert english==collections.Counter(eligible),('English scope mismatch',len(english),len(eligible))
        node=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(node,'id',game='SB3P',developer='08')
        section=ET.SubElement(ET.SubElement(node,'options'),'section',name='Türkçe Yama')
        option=ET.SubElement(section,'option',name='Türkçe',default='1');ET.SubElement(ET.SubElement(option,'choice',name='Açık'),'patch',id='tr')
        patchnode=ET.SubElement(node,'patch',id='tr')
        for path in sorted(manifest):ET.SubElement(patchnode,'file',disc='/nativeWii/'+path,external='SB3P08/files/nativeWii/'+path,resize='true')
        ET.indent(node);xb=ET.tostring(node,encoding='utf-8',xml_declaration=True)
        if check:assert (target/'SB3P08.xml').read_bytes()==xb
        else:(stage/'SB3P08.xml').write_bytes(xb)
        rec={'unique':len(expected),'eligible_unique':len(eligible),'eligible_runtime':sum(english.values()),'other_language_assets':other_assets,'filled':filled,'changed_unique':len(lookup),'runtime_changed':changed,'runtime_total':sum(observed.values()),'xml_sha':sha(xb),'graphics_labels':sum(map(len,graphics.values())),'graphics_assets':len(graphics),'graphics_copies':sum(gc.values()),'files':manifest}
        if check:assert rec==old and set(manifest)==set(old['files'])
        else:(stage/'SB3P08.manifest.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        for p,h in {**hashes,**src_hashes}.items():assert sha(p.read_bytes())==h,('changed input',p)
        if check:
            print('URETIM HATA 0',len(manifest),'payload bytes exact; manifest and XML exact')
            return
        target.mkdir(parents=True,exist_ok=True)
        for path in (stage/'SB3P08').rglob('*'):
            if path.is_file():
                dst=target/path.relative_to(stage);dst.parent.mkdir(parents=True,exist_ok=True);os.replace(path,dst)
        if old:
            for path in set(old['files'])-set(manifest):
                dst=target/'SB3P08/files/nativeWii'/path;assert dst.resolve().is_relative_to(target.resolve());dst.unlink()
        for name in ('SB3P08.xml','SB3P08.manifest.json'):os.replace(stage/name,target/name)
    print('graphics',sum(map(len,graphics.values())),len(graphics),sum(gc.values()))
    print('unique',len(expected),'filled',filled,'changed_unique',len(lookup),'eligible',len(eligible),'runtime',changed,'of',sum(english.values()),'all_runtime',sum(observed.values()),'other_language_assets',other_assets,'files',len(manifest),'bytes',sum(x['size'] for x in manifest.values()))
if __name__=='__main__':
    import sys
    main('--check' in sys.argv)
