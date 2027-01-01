"""Add four source-guarded safety images to each of three boot PAKs."""
import hashlib,json,os,struct,zlib,xml.etree.ElementTree as ET
from avatar_codec import GAME,SOURCE,pak,data,align
from strap_native import rows,patch
ID='RV9P78'
ROOT=GAME/'yama/riivolution'
BASE=json.loads((GAME/'araclar/strap_baseline.json').read_text(encoding='utf8'))
def sig(d):return [len(d),hashlib.sha256(d).hexdigest()]
def rel(n,s):return f'{ID}/files/Data/{n}_{s}.bin'
def restore(n,d,rr):
    if n=='boot':return d[:min(x[2] for x in rr)],b''
    head=bytearray((ROOT/rel(n,'index')).read_bytes());tail=(ROOT/rel(n,'append')).read_bytes()
    for r in rr:
        if r[0] in rows():head[r[1]:r[1]+12]=d[r[1]:r[1]+12]
    tail=tail[:BASE['files'][rel(n,'append')][0]]
    assert sig(head)==BASE['files'][rel(n,'index')] and sig(tail)==BASE['files'][rel(n,'append')],n
    return bytes(head),tail
def apply():
    rr=rows();targets=BASE['sources'];tree=ET.fromstring(bytes.fromhex(BASE['xml']));xml=ROOT/(ID+'.xml')
    # The only acceptable preexisting XML is the original, or our exact transformed form.
    current=ET.parse(xml).getroot();oldattrs={x.get('external'):x.attrib for x in tree.findall('./patch/file')}
    ca={x.get('external'):x.attrib for x in current.findall('./patch/file')}
    assert set(ca)-set(oldattrs)<= {rel('boot','index'),rel('boot','append')}
    for k,a in oldattrs.items():
        b=dict(ca[k])
        if k in (rel('boot_en_normal','append'),rel('boot_en_wide','append')):b['length']=a['length']
        assert a==b
    for k,v in BASE['files'].items():
        if not any(k==rel(n,t) for n in targets for t in ('index','append')):assert sig((ROOT/k).read_bytes())==v,k
    outs={};cache={};manifest={}
    for n,expected in targets.items():
        d=(SOURCE/'Data'/f'{n}.pak').read_bytes();assert sig(d)==expected
        rrs=pak(d);h,a=restore(n,d,rrs);h=bytearray(h);a=bytearray(a);hits=set()
        for r in rrs:
            name,at,off,raw,c,codec=r
            if name not in rr:continue
            assert name not in hits and codec==b'zlib';hits.add(name)
            old=data(d,r)
            if name not in cache:cache[name]=patch(old,rr[name])
            else:assert all(x['source_sha']==hashlib.sha256(old).hexdigest() for x in rr[name])
            new=cache[name];b=zlib.compress(new,9);a+=bytes(align(len(a))-len(a));pos=len(d)+len(a)
            a+=b;struct.pack_into('>3I',h,at,pos,len(new),len(b))
        assert hits==rr.keys();a+=bytes(align(len(a))-len(a))
        for label,blob,off,res in [('index',bytes(h),0,'false'),('append',bytes(a),len(d),'true')]:
            k=rel(n,label);outs[k]=blob
            node=next((x for x in tree.findall('./patch/file') if x.get('external')==k),None)
            if node is None:node=ET.SubElement(tree.find('patch'),'file',disc=f'/Data/{n}.pak',external=k,offset=hex(off),resize=res)
            node.set('length',hex(len(blob)))
            manifest[k]=sig(blob)
    for k,b in outs.items():
        path=ROOT/k;path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,path)
    ET.indent(tree);tmp=xml.with_suffix('.tmp');ET.ElementTree(tree).write(tmp,encoding='utf-8',xml_declaration=True);os.replace(tmp,xml)
    print('Safety: 4 unique / 12 physical images; 8 text rectangles; 65 total patch parts; bytes',sum(x.stat().st_size for x in (ROOT/ID/'files').rglob('*') if x.is_file()))
if __name__=='__main__':apply()
