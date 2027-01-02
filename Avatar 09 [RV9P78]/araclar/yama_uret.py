"""Sparse Riivolution patches of native localized PAK archives."""
import csv,io,sys,os,re,hashlib,json,xml.etree.ElementTree as ET
from avatar_codec import *
from metin_parcala import extract,tokens
from font_native import FONT_NAMES,font_patch
import home
ID='RV9P78'
def translation():
    src=extract();rows=[]
    for p in ((GAME/'ceviri')/'metin.csv',):
        with p.open(encoding='utf-8-sig',newline='') as f:rows+=list(csv.DictReader(f))
    assert len(src)==len(rows);tr={}
    for i,(a,b) in enumerate(zip(src,rows)):
        assert int(b['id'])==i and all(str(v)==b[k] for k,v in a.items() if k!='TR')
        en=b['EN'];val=b['TR'];assert val or not en
        assert tokens(en)==tokens(val) and '\0' not in val and (a['scope']!='original' or val==en),(i,en,val)
        tr[en]=val
    return tr
def subtitles():
    rows={}
    for r in csv.DictReader((GAME/'ceviri/altyazi.csv').open(encoding='utf-8-sig',newline='')):
        rows.setdefault(r['dosya'],[]).append(r)
    return rows
def subpatch(name,b,sub):
    orig=b.decode('utf8').splitlines(keepends=True);rr=sub[name]
    assert len(rr)==len(orig);out=[]
    for j,(x,r) in enumerate(zip(orig,rr)):
        assert x.endswith('\r\n')
        at,dur,en=x[:-2].split(' ',2)
        assert (int(r['id']),r['baslangic'],r['sure'],r['EN'])==(j,at,dur,en)
        v=r['TR'];assert v and '\r' not in v and '\n' not in v and (not re.fullmatch(r'\d+-\d+',en) or v==en)
        out.append(f'{at} {dur} {v}\r\n')
    return ''.join(out).encode('utf8')
def main():
    if '--flying-font-only' in sys.argv:
        from flying_font import apply
        apply();return
    if '--strap-only' in sys.argv:
        from strap_patch import apply
        apply();return
    from flying_font_dogrula import validate_flying
    from strap_dogrula import validate as verify_previous_strap
    priorroot=GAME/'yama/riivolution'
    # A pristine checkout may rebuild from source; any existing output must
    # pass the prior independent layer checks before its guard is re-anchored.
    if (priorroot/(ID+'.xml')).exists() or any((priorroot/ID).rglob('*')):
        validate_flying();verify_previous_strap()
    tr=translation();sub=subtitles();outroot=GAME/'yama/riivolution';dest=outroot/ID/'files';dest.mkdir(parents=True,exist_ok=True)
    parts=[];physical=changed=fontcount=subcount=0;cache={}
    from glif_varliklari import read_groups,verify_identity
    glyph_groups=read_groups()
    for p in sorted((SOURCE/'Data').glob('*_en_*.pak')):
        d=p.read_bytes();rr=pak(d);assert len(d)%2048==0
        source_pak_sha=hashlib.sha256(d).hexdigest()
        meta=bytearray(d[:min(x[2] for x in rr)]);append=bytearray()
        for r in rr:
            name,at,off,raw,c,codec=r
            if not (name.endswith(('.str','.sub')) or name in FONT_NAMES):continue
            old=data(d,r)
            if name.endswith('.str'):
                new=textpatch(old,tr);rrs=strtab(old)[0];physical+=len(rrs);changed+=sum(x[3]!=tr[x[3]] for x in rrs)
            elif name.endswith('.sub'):new=subpatch(name,old,sub);subcount+=len(sub[name])
            else:
                verify_identity(glyph_groups,p.stem,source_pak_sha,r,old)
                key=hashlib.sha256(old).digest()
                if key not in cache:cache[key]=font_patch(old)
                new=cache[key];fontcount+=1
            if new==old:continue
            packed=zlib.compress(new,9) if codec==b'zlib' else new
            assert (zlib.decompress(packed) if codec==b'zlib' else packed)==new
            append+=bytes(align(len(append))-len(append));pos=len(d)+len(append)
            append+=packed;s.pack_into('>3I',meta,at,pos,len(new),len(packed))
        if append:
            append+=bytes(align(len(append))-len(append))
            parts += [(f'/Data/{p.name}',f'Data/{p.stem}_index.bin',0,bytes(meta),False),(f'/Data/{p.name}',f'Data/{p.stem}_append.bin',len(d),bytes(append),True)]
    for name in ('home.csv','home_nosave.csv','homeBtn_ENG.arc'):
        old=(SOURCE/'Homebutton2'/name).read_bytes()
        new=home.csv_patch(name,old) if name.endswith('.csv') else home.archive(old)
        parts.append((f'/Homebutton2/{name}',f'Homebutton2/{name}',None,new,False))
    # Full text rebuild changes the native append/index hashes; re-anchor guards
    # only after validating the complete previous layered patch and source.
    newmap={f'{ID}/files/{name}':blob for disc,name,off,blob,res in parts}
    base_path=GAME/'araclar/strap_baseline.json'
    baseline=json.loads(base_path.read_text(encoding='utf8'))
    assert set(newmap)==set(baseline['files'])
    fly_path=GAME/'ceviri/flying_font.csv'
    flyrows=list(csv.DictReader(fly_path.open(encoding='utf-8-sig',newline='')))
    for row in flyrows:
        name=row['pak'];d=(SOURCE/'Data'/f'{name}.pak').read_bytes()
        assert hashlib.sha256(d).hexdigest()==row['source_sha256']
        n=next(r for r in pak(d) if r[0]=='data/formal_big_large.rcb')
        assert hashlib.sha256(data(d,n)).hexdigest()==row['source_font_sha256']
        h=bytearray(newmap[f'{ID}/files/Data/{name}_index.bin']);a=newmap[f'{ID}/files/Data/{name}_append.bin']
        off,raw,c=s.unpack_from('>3I',h,n[1]);cut=off-len(d)
        assert cut>=0 and cut%2048==0 and align(cut+c)==len(a)
        h[n[1]:n[1]+12]=d[n[1]:n[1]+12]
        row['base_index_sha256']=hashlib.sha256(h).hexdigest()
        row['base_append_sha256']=hashlib.sha256(a[:cut]).hexdigest()
        row['base_append_size']=str(cut)
    baseline['files']={k:[len(v),hashlib.sha256(v).hexdigest()] for k,v in newmap.items()}
    for disc,name,off,b,res in parts:
        p=dest/name;p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,p)
    tree=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(tree,'id',game='RV9P',developer='78')
    sec=ET.SubElement(ET.SubElement(tree,'options'),'section',name='Avatar: Aang Efsanesi')
    opt=ET.SubElement(sec,'option',name='Türkçe',id='tr',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    patch=ET.SubElement(tree,'patch',id='tr_patch')
    for disc,name,off,b,res in parts:
        attrs=dict(disc=disc,external=f'{ID}/files/{name}')
        if off is not None:attrs.update(offset=hex(off),length=hex(len(b)),resize='true' if res else 'false')
        ET.SubElement(patch,'file',**attrs)
    ET.indent(tree);p=outroot/(ID+'.xml');tmp=p.with_suffix('.tmp');ET.ElementTree(tree).write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);os.replace(tmp,p)
    bellek_ekle(p)
    print('distinct',len(tr),'physical',physical,'changed',changed,'font copies',fontcount,'subtitle rows',subcount,'patches',len(parts),'bytes',sum(len(x[3]) for x in parts))
    baseline['xml']=p.read_bytes().hex()
    # Atomic baseline writes after the validated native full rebuild.
    tmp=base_path.with_suffix('.tmp');tmp.write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,base_path)
    tmp=fly_path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=flyrows[0].keys());w.writeheader();w.writerows(flyrows)
    os.replace(tmp,fly_path)
    from strap_patch import apply
    apply()
if __name__=='__main__':main()
