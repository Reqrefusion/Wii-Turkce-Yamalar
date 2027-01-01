"""Add the two source-guarded multi-page flying HUD fonts, without reextracting other PAKs."""
import csv,hashlib,json,os,struct,zlib,xml.etree.ElementTree as ET,re
from avatar_codec import GAME,SOURCE,pak,data,align
from font_native import font_patch,parse,MISSING
ID='RV9P78';ROOT=GAME/'yama/riivolution';BASE=GAME/'araclar/strap_baseline.json';MEMBER='data/formal_big_large.rcb'
def sha(b):return hashlib.sha256(b).hexdigest()
def sig(b):return [len(b),sha(b)]
def rows():
    rs=list(csv.DictReader((GAME/'ceviri/flying_font.csv').open(encoding='utf-8-sig',newline='')))
    assert {r['pak'] for r in rs}=={'20_flying_en_normal','20_flying_en_wide'} and len(rs)==2
    assert all(r['glyphs']==MISSING and int(r['original_glyphs'])==203 for r in rs)
    return rs
def rel(n,label):return f'{ID}/files/Data/{n}_{label}.bin'
def restore(r,d,h,a):
    name=r['pak'];assert sha(d)==r['source_sha256']
    old=next(x for x in pak(d) if x[0]==MEMBER);b=data(d,old)
    assert sha(b)==r['source_font_sha256'] and parse(b)['n']==int(r['original_glyphs'])
    meta=bytearray(h);meta[old[1]:old[1]+12]=d[old[1]:old[1]+12]
    prev=a[:int(r['base_append_size'])]
    assert sha(meta)==r['base_index_sha256'] and sha(prev)==r['base_append_sha256']
    return meta,bytearray(prev),old,b
def apply():
    xp=ROOT/(ID+'.xml');tree=ET.parse(xp)
    baseline=json.loads(BASE.read_text(encoding='utf8'));bx=bytes.fromhex(baseline['xml']).decode('utf8')
    outputs={}
    from glif_varliklari import read_groups,verify_identity
    glyph_groups=read_groups()
    for r in rows():
        n=r['pak'];d=(SOURCE/'Data'/f'{n}.pak').read_bytes();ki,ka=rel(n,'index'),rel(n,'append')
        h=(ROOT/ki).read_bytes();a=(ROOT/ka).read_bytes();meta,append,old,raw=restore(r,d,h,a)
        assert len(meta)==min(x[2] for x in pak(d))
        verify_identity(glyph_groups,n,sha(d),old,raw)
        assert old[5]==b'zlib';new=font_patch(raw);packed=zlib.compress(new,9)
        append+=bytes(align(len(append))-len(append));pos=len(d)+len(append);append+=packed;append+=bytes(align(len(append))-len(append))
        struct.pack_into('>III',meta,old[1],pos,len(new),len(packed))
        for label,blob in (('index',bytes(meta)),('append',bytes(append))):
            k=rel(n,label);node=next(x for x in tree.findall('./patch/file') if x.get('external')==k)
            assert node.get('disc')==f'/Data/{n}.pak' and int(node.get('offset'),0)==(0 if label=='index' else len(d))
            node.set('length',hex(len(blob)));outputs[k]=blob;baseline['files'][k]=sig(blob)
            # Keep the safety proof anchored to the exact new base; old base hashes remain independently recorded in CSV.
            pattern=r'(external="'+re.escape(k)+r'" offset="[^"]+" length=")[^"]+(")'
            bx,count=re.subn(pattern,lambda m:m[1]+hex(len(blob))+m[2],bx);assert count==1
        print(n,'font glyphs',parse(raw)['n'],'->',parse(new)['n'],'added patch bytes',len(append)-int(r['base_append_size']))
    for k,b in outputs.items():
        path=ROOT/k;tmp=path.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,path)
    baseline['xml']=bx.encode('utf8').hex()
    tmp=BASE.with_suffix('.tmp');tmp.write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,BASE)
    tmp=xp.with_suffix('.tmp');tree.write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);os.replace(tmp,xp)
if __name__=='__main__':apply()
