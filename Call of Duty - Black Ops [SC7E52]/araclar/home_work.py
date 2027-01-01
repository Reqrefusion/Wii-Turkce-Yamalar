"""Native, editable HOME text-only masks and RFNT glyph inputs."""
import os,json,struct,hashlib
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'varliklar'/'sdk_home'
def sha(b):return hashlib.sha256(b).hexdigest()
def generated():return os.environ.get('HOME_WORK_MODE')=='generated'
def manifest():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def save_mask(name,im):
    assert im.mode=='L' and im.getbbox()
    im.save(BASE/name)
def mask(name,size,nibble=False):
    with Image.open(BASE/name) as im:
        assert im.mode=='L' and im.size==tuple(size) and im.getbbox()
        data=list(im.getdata());assert not nibble or all(x%17==0 for x in data)
        return data
def glyph_matrix(raw,f,ch,gid,ng):
    proof=manifest()['glyphs'][ch];assert sha(raw)==proof['source_sha256']
    assert [f.cw,f.ch]==proof['size'] and f.fmt==proof['format']
    assert gid==proof['donor_gid'] and ng==proof['gid'] and list(f.hucre(ng))==proof['cell']
    assert list(f.metrik(gid))==proof['metrics']
    assert sha(bytes(v for row in f.matris(gid) for v in row))==proof['donor_sample_sha256']
    vals=mask(proof['png'],proof['size'],True)
    return [[v//17 for v in vals[i:i+f.cw]] for i in range(0,len(vals),f.cw)]
def label_image(raw,path,member,tr):
    p=manifest()['labels'][path+'|'+member]
    assert sha(raw)==p['source_sha256'] and tr==p['TR']
    h,w,fmt,off=struct.unpack_from('>HHII',raw,20)
    assert [w,h]==p['size'] and fmt==p['format'] and off==p['data_offset']
    vals=mask(p['png'],p['size'],fmt==0)
    return vals
def label_patch(raw,path,member,tr):
    h,w,fmt,off=struct.unpack_from('>HHII',raw,20)
    vals=label_image(raw,path,member,tr);out=bytearray(raw);pos=off
    if fmt==0:
        assert w%8==h%8==0
        for y in range(0,h,8):
            for x in range(0,w,8):
                for dy in range(8):
                    for dx in range(0,8,2):
                        i=(y+dy)*w+x+dx;out[pos]=(vals[i]//17)*16+vals[i+1]//17;pos+=1
    else:
        assert fmt==1
        for y in range(0,h,4):
            for x in range(0,w,8):
                for dy in range(4):
                    for dx in range(8):
                        if x+dx<w and y+dy<h:out[pos]=vals[(y+dy)*w+x+dx]
                        pos+=1
    assert pos==len(raw)
    return bytes(out)
def capture():
    os.environ['HOME_WORK_MODE']='generated'
    import home as h,home_dogrula as d
    BASE.mkdir(parents=True,exist_ok=True)
    id=ROOT.name[-7:-1];outdir=ROOT/'yama'/'riivolution'/id/'files'
    labels={};glyphs={};arcs={};count=0
    for path,digest in h.inventory().items():
        raw=(h.SOURCE/path).read_bytes();old=(outdir/path).read_bytes();assert sha(raw)==digest
        built=h.csv_update(path,raw) if path.endswith('.csv') else h.arc_update(path,raw)
        assert built==old,path
        if path.endswith('.csv'):continue
        src=d.archive(raw);dst=d.archive(old);assert src.keys()==dst.keys()
        arcs[path]={'source_sha256':digest,'target_sha256':sha(old)}
        spec={r['member']:r for r in h.labels() if r['path']==path}
        for k,v in src.items():
            name=k.rsplit('/',1)[-1];target=dst[k]
            if name in spec:
                fmt=h.u32(v,24);decode=h.decode if fmt==0 else h.decode8
                a,b=decode(v),decode(target);key=path+'|'+name;num=len(labels)
                fn=f'label_{num:02d}.png'
                save_mask(fn,b)
                labels[key]={'source_sha256':sha(v),'target_sha256':sha(target),'png':fn,'native_path':k,'format':fmt,'size':list(a.size),'data_offset':h.u32(v,28),'source_bbox':list(a.getbbox()),'target_bbox':list(b.getbbox()),'TR':spec[name]['TR']}
            elif v[:4]==b'RFNT' and path.endswith('homeBtn_ENG.arc'):
                oa,_=h.cmap_correct(v);ob,_=h.cmap_correct(target)
                a,b=h.gfx.Font(v),h.gfx.Font(target);a.cmap=oa;b.cmap=ob
                for c in sorted(set(ob)-set(oa)):
                    ch=chr(c);gid=oa[ord({'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch])];ng=ob[c];mat=b.matris(ng)
                    fn=f'glyph_{c:04x}.png';im=Image.new('L',(b.cw,b.ch));im.putdata([v*17 for row in mat for v in row])
                    proof={'source_sha256':sha(v),'target_sha256':sha(target),'png':fn,'format':a.fmt,'size':[a.cw,a.ch],'gid':ng,'donor_gid':gid,'cell':list(a.hucre(ng)),'donor_cell':list(a.hucre(gid)),'metrics':list(a.metrik(gid)),'donor_sample_sha256':sha(bytes(v for row in a.matris(gid) for v in row))}
                    assert list(b.metrik(ng))==proof['metrics']
                    if ch in glyphs:
                        assert glyphs[ch]==proof and mask(fn,im.size,True)==list(im.getdata())
                    else:save_mask(fn,im);glyphs[ch]=proof
                    count+=1
            else:assert v==target
    assert len(labels)==32 and len(glyphs)==4 and count==8
    (BASE/'plan.json').write_text(json.dumps({'game':id,'arcs':arcs,'glyphs':glyphs,'labels':labels},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(id,'captured',len(labels),'labels,',len(glyphs),'unique glyph masks',count,'physical')
def verify():
    import home as h,home_dogrula as d
    import xml.etree.ElementTree as ET
    id=ROOT.name[-7:-1];outdir=ROOT/'yama'/'riivolution'/id/'files'
    for path,digest in h.inventory().items():
        raw=(h.SOURCE/path).read_bytes();assert sha(raw)==digest
        expected=(outdir/path).read_bytes()
        actual=h.csv_update(path,raw) if path.endswith('.csv') else h.arc_update(path,raw)
        assert actual==expected,path
    d.validate_home(ET.parse(ROOT/'yama'/'riivolution'/(id+'.xml')).getroot())
    print(id,'8 HOME files exact')
if __name__=='__main__':
    import sys
    if '--capture' in sys.argv:capture()
    else:verify()
