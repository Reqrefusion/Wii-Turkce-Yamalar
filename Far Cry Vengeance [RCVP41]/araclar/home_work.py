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

def parts(data):
    assert data[:4]==bytes.fromhex('55aa382d');root=struct.unpack_from('>I',data,4)[0];cnt=struct.unpack_from('>I',data,root+8)[0];names=root+cnt*12
    out={}
    for i in range(1,cnt):
        t,o,n=struct.unpack_from('>III',data,root+i*12)
        if t>>24:continue
        pos=names+(t&0xffffff);name=data[pos:data.index(0,pos)].decode('ascii')
        assert o+n<=len(data)
        out[name]=data[o:o+n]
    return out
def inputs():
    import csv,home
    game=ROOT.name[-7:-1]
    if game=='RCVP41':
        import farcry_home as d
        paths=sorted(d.PATHS);read=d.source
    elif game=='RIAP52':
        import ice_home as d
        paths=[d.PREFIX+n for n in d.NAMES];read=lambda p:d.source(Path(p).name)
    elif game=='RSVP8P':
        import sonic_home as d
        paths=[d.PREFIX+n for n in d.NAMES];read=lambda p:d.source(Path(p).name)
    else:raise AssertionError(game)
    out=ROOT/'yama'/'riivolution'/game/'files'
    for path in paths:
        raw=read(path);target=(out/path).read_bytes()
        yield path,raw,target
def capture():
    os.environ['HOME_WORK_MODE']='generated'
    import home as h,csv
    BASE.mkdir(parents=True,exist_ok=True)
    labels={};glyphs={};arcs={};count=0
    spec={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    for path,raw,target in inputs():
        if path.endswith('.csv'):
            assert h.csv_patch(Path(path).name,raw)==target
            continue
        assert h.archive(raw)==target,path
        dig=sha(raw);arcs[path]={'source_sha256':dig,'target_sha256':sha(target)}
        src,dst=parts(raw),parts(target);assert src.keys()==dst.keys()
        for k,v in src.items():
            output=dst[k]
            if k in spec and v!=output:
                assert h.u32(v,24)==0
                a,b=h.decode(v),h.decode(output)
                fn=f'label_{len(labels):02d}.png';save_mask(fn,b)
                labels[dig+'|'+k]={'source_sha256':sha(v),'target_sha256':sha(output),'png':fn,'native_path':k,'format':0,'size':list(a.size),'data_offset':h.u32(v,28),'source_bbox':list(a.getbbox()),'target_bbox':list(b.getbbox()),'TR':spec[k]}
            elif v[:4]==b'RFNT':
                oa,_=h.cmap_correct(v);ob,_=h.cmap_correct(output)
                a,b=h.gfx.Font(v),h.gfx.Font(output);a.cmap=oa;b.cmap=ob
                for c in sorted(set(ob)-set(oa)):
                    ch=chr(c);gid=oa[ord({'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch])];ng=ob[c];mat=b.matris(ng)
                    fn=f'glyph_{c:04x}.png';im=Image.new('L',(b.cw,b.ch));im.putdata([v*17 for row in mat for v in row])
                    proof={'source_sha256':sha(v),'target_sha256':sha(output),'png':fn,'format':a.fmt,'size':[a.cw,a.ch],'gid':ng,'donor_gid':gid,'cell':list(a.hucre(ng)),'donor_cell':list(a.hucre(gid)),'metrics':list(a.metrik(gid)),'donor_sample_sha256':sha(bytes(v for row in a.matris(gid) for v in row))}
                    assert list(b.metrik(ng))==proof['metrics']
                    if ch in glyphs:assert glyphs[ch]==proof and mask(fn,im.size,True)==list(im.getdata())
                    else:save_mask(fn,im);glyphs[ch]=proof
                    count+=1
            else:assert v==output
    assert len(labels) in (14,29) and len(glyphs)==4 and count in (4,8)
    (BASE/'plan.json').write_text(json.dumps({'game':ROOT.name[-7:-1],'arcs':arcs,'glyphs':glyphs,'labels':labels},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(ROOT.name,'captured',len(labels),'labels',len(glyphs),'unique glifs')
def verify_native(raw,target,path):
    import home as h,csv
    spec={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    dig=sha(raw);a,b=parts(raw),parts(target);assert a.keys()==b.keys()
    wanted={key.split('|',1)[1] for key in manifest()['labels'] if key.startswith(dig+'|')}
    for k,v in a.items():
        out=b[k]
        if k in wanted:
            assert v[:h.u32(v,28)]==out[:h.u32(v,28)]
            assert list(h.decode(out).getdata())==label_image(v,dig,k,spec[k])
        elif v[:4]==b'RFNT':
            ca,_=h.cmap_correct(v);cb,_=h.cmap_correct(out)
            fa,fb=h.gfx.Font(v),h.gfx.Font(out);fa.cmap=ca;fb.cmap=cb
            assert all(cb[c]==g and fa.matris(g)==fb.matris(g) and fa.metrik(g)==fb.metrik(g) for c,g in ca.items())
            assert len(cb)-len(ca)==4
            for c,g in cb.items():
                if c in ca:continue
                ch=chr(c);donor=ca[ord({'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch])]
                assert fb.matris(g)==glyph_matrix(v,fa,ch,donor,g) and fb.metrik(g)==fa.metrik(donor)
        else:assert v==out
    return len(wanted)
def verify():
    import home as h
    count=0;files=0
    for path,raw,target in inputs():
        actual=h.csv_patch(Path(path).name,raw) if path.endswith('.csv') else h.archive(raw)
        assert actual==target,path
        if path.endswith('.arc'):count+=verify_native(raw,target,path)
        files+=1
    print(ROOT.name,'HOME HATA0',files,'files',count,'actual labels')
if __name__=='__main__':
    import sys
    if '--capture' in sys.argv:capture()
    else:verify()
