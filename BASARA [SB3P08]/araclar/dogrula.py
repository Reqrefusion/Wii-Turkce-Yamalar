"""Independent verification of native SB3P08 output against original and CSV."""
from format import *
from font import parse_fnt,decode,P
import json,xml.etree.ElementTree as ET
def sha(x):return hashlib.sha256(x).hexdigest()
def tokens(s):
    mapping={v:k for k,v in OUTPUT_GLYPHS.items()};out=[]
    for t in re.split(r'(\[\[[a-f0-9]{4}\]\])',s):
        if re.fullmatch(r'\[\[[a-f0-9]{4}\]\]',t):out.append(int(t[2:6],16))
        else:out.extend(0xfffe if c=='\n' else mapping[c] for c in t)
    return tuple(out)
def check_msg(a,b,lookup):
    pa,ba,ra=messages(a);pb,bb,rb=messages(b);assert ba==bb and len(ra)==len(rb)
    n=0;end1=end2=0;counts=collections.Counter()
    for j,(o,l,q) in sorted(enumerate(ra),key=lambda v:v[1][0]):
        oo,ll,qq=rb[j]
        if q is None:assert qq is None;continue
        assert o==end1 and oo==end2
        result=[];prev=0
        for st,en,t in segments(q):
            counts[t]+=1
            result.extend(q[prev:st]);result.extend(lookup.get(t,q[st:en]));prev=en
            n+=t in lookup
        result.extend(q[prev:]);assert tuple(result)==qq and ll==len(result),j
        end1=o+l;end2=oo+ll
    for (o,l,q),(oo,ll,qq) in zip(ra,rb):
        if q is None:assert (oo,ll)==(o+end2-end1,l)
    assert pa-end1==pb-end2 and a[ba+2*end1:]==b[bb+2*end2:]
    if not n:assert a==b
    return counts,n
def main():
    target=GAME/'yama/riivolution';base=target/'SB3P08/files/nativeWii';m=json.loads((target/'SB3P08.manifest.json').read_text(encoding='utf8'))
    lookup={};expected={};eligible={};filled=0;idx=0
    scope=json.loads((GAME/'ceviri/ingilizce_kapsam.json').read_text(encoding='utf8'))
    for p in ((GAME/'ceviri')/'metin.csv',):
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            en,tr=r['EN'],r['TR'];assert int(r['id'])==idx and en not in expected;idx+=1
            expected[en]=int(r['adet'])
            if r['id'] in scope['eligible_ids_runtime']:eligible[en]=scope['eligible_ids_runtime'][r['id']]
            if tr:
                assert en in eligible,('non-English TR',r['id'])
                filled+=1;assert re.findall(r'\[\[[a-f0-9]{4}\]\]|\n',en)==re.findall(r'\[\[[a-f0-9]{4}\]\]|\n',tr)
                if tr!=en:lookup[en]=tokens(tr)
    xml=(target/'SB3P08.xml').read_bytes();assert sha(xml)==m['xml_sha'];tree=ET.fromstring(xml);assert tree.find('id').attrib=={'game':'SB3P','developer':'08'}
    files={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()};assert files==set(m['files'])
    seen=set()
    for x in tree.findall('./patch/file'):
        path=x.attrib['disc'].removeprefix('/nativeWii/');assert x.attrib=={'disc':'/nativeWii/'+path,'external':'SB3P08/files/nativeWii/'+path,'resize':'true'} and path not in seen;seen.add(path)
    assert seen==files
    fst=(GAME.parent/'raporlar/dosya-listeleri/SB3P08.txt').read_text(encoding='utf-8-sig').splitlines()
    fst_paths={x.removeprefix('./files/nativeWii/') for x in fst if x.startswith('./files/nativeWii/')}
    assert files<=fst_paths,files-fst_paths
    fonts={}
    for f in ('ascii.fnt','ascii_01_ID_HQ.tex'):
        path='msg/ascii/eng/'+f;old=(P/f).read_bytes();new=(base/path).read_bytes();fonts[f]=new
        assert m['files'][path]=={'source':sha(old),'output':sha(new),'size':len(new)}
    orig=parse_fnt((P/'ascii.fnt').read_bytes());new=parse_fnt(fonts['ascii.fnt']);assert len(new)==193 and new[:184]==orig
    io,_=decode((P/'ascii_01_ID_HQ.tex').read_bytes());im,_=decode(fonts['ascii_01_ID_HQ.tex'])
    for i,(cell,x,y,w) in enumerate(new):
        if cell>>8!=1:continue
        crop=im.crop((x,y,x+22,y+26))
        if i<184:assert crop.tobytes()==io.crop((x,y,x+22,y+26)).tobytes()
        elif i>=186:assert crop.getbbox()
        else:assert crop.getbbox() is None
    from hbm_menu import PATH as hbm_path,SOURCE as hbm_source
    from hbm_dogrula import verify as hbm_verify
    from strap_menu import PATH as strap_path,SOURCE as strap_source
    from strap_dogrula import verify as strap_verify
    for path,source,check in ((hbm_path,hbm_source,hbm_verify),(strap_path,strap_source,strap_verify)):
        a=(source/path).read_bytes();b=(base/path).read_bytes();assert m['files'][path]=={'source':sha(a),'output':sha(b),'size':len(b)};check(b)
    from texture_dogrula import verify_texture
    groups=collections.defaultdict(list);gc=collections.Counter();gcache={};npixels=0
    for row in csv.DictReader((GAME/'ceviri/gfx_labels.csv').open(encoding='utf-8-sig',newline='')):
        assert row['asset'].startswith('id\\texture\\eng\\') and row['EN']!=row['TR'] and row['TR']
        groups[row['asset']].append(row)
    observed=collections.Counter();english=collections.Counter();other_assets=0;n=0;arcseen={strap_path};cache={};embedded=set()
    for path,p in sources():
        a=p.read_bytes()
        if a[:4]!=b'\0CRA':continue
        b=(base/path).read_bytes() if path in files else a
        if path in files:
            arcseen.add(path);assert m['files'][path]=={'source':sha(a),'output':sha(b),'size':len(b)}
        ea,eb=arc(a),arc(b);assert len(ea)==len(eb)
        palettes={e[0]:e for e in ea if e[1]==0x619cf7e7}
        off=8+80*len(eb)
        for e in sorted(eb,key=lambda z:z[4]):assert e[4]==off;off+=e[2]
        assert off==len(b)
        for old,new in zip(ea,eb):
            name,typ,c,s,o,at=old;nn,tt,cc,ss,oo,aa=new
            assert (name,typ,s&7,at)==(nn,tt,ss&7,aa)
            if typ==MSGT:
                x,y=item(a,old),item(b,new);targetlang=not any(z in name.split('\\') for z in ('ger','fre','spa','ita','jpn','usa'));k=(sha(x),sha(y),targetlang)
                if k not in cache:cache[k]=check_msg(x,y,lookup if targetlang else {})
                ct,nnn=cache[k];observed.update(ct)
                if targetlang:english.update(ct);n+=nnn
                else:other_assets+=1;assert x==y and nnn==0
                if not nnn:assert a[o:o+c]==b[oo:oo+cc]
            elif typ==0x241f5deb and name in groups:
                x,y=item(a,old),item(b,new);rr=groups[name];praw=item(a,palettes[name]) if name in palettes else None
                assert (sha(praw) if praw else '')==rr[0]['palette_sha256']
                key=(name,sha(x),sha(y))
                if key not in gcache:gcache[key]=verify_texture(x,y,rr)
                npixels+=gcache[key];gc[name]+=1
            elif path=='rom/eng/basara.arc' and name.startswith('msg\\ascii\\eng\\') and typ in (0x1d609ffb,0x241f5deb):
                fn=name.split('\\')[-1]+('.fnt' if typ==0x1d609ffb else '.tex')
                if fn in fonts:assert item(a,old)==(P/fn).read_bytes() and item(b,new)==fonts[fn];embedded.add(fn);continue
                assert a[o:o+c]==b[oo:oo+cc]
            else:assert s==ss and a[o:o+c]==b[oo:oo+cc],(path,name)
    assert gc==collections.Counter({k:int(v[0]['copies']) for k,v in groups.items()})
    assert (m['graphics_labels'],m['graphics_assets'],m['graphics_copies'])==(sum(map(len,groups.values())),len(groups),sum(gc.values()))
    print('GFX HATA 0:',sum(map(len,groups.values())),'labels',len(groups),'unique',sum(gc.values()),'native copies',npixels,'changed pixel refs, outside cells and palette exact')
    assert embedded==set(fonts) and arcseen=={x for x in files if x.endswith('.arc')}
    assert observed==collections.Counter(expected) and english==collections.Counter(eligible)
    assert (len(eligible),sum(english.values()),other_assets)==(scope['eligible_unique'],scope['eligible_runtime'],sum(v for k,v in scope['assets'].items() if k not in ('eng','neutral')))
    assert (m['unique'],m['filled'],m['changed_unique'],m['runtime_changed'],m['runtime_total'])==(len(expected),filled,len(lookup),n,sum(observed.values()))
    assert (m['eligible_unique'],m['eligible_runtime'],m['other_language_assets'])==(len(eligible),sum(english.values()),other_assets)
    print('HATA 0; benzersiz',len(expected),'İngilizce',len(eligible),'dolu',filled,'değişen',len(lookup),'çalışma zamanı',n,'/',sum(english.values()),'diğer dil varlıkları byte-exact',other_assets,'dosya',len(files),'bayt',sum(x['size'] for x in m['files'].values()))
if __name__=='__main__':main()
