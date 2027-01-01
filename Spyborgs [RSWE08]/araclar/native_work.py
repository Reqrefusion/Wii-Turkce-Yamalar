"""Native editable mask export from independently validated current RSWE08 output."""
from pathlib import Path
import hashlib,json,csv
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native_work'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads((DIR/'plan.json').read_text('utf-8'))
def record(group,raw,key=None):
    group=plan()[group][sha(raw)]
    return group if key is None else next(r for r in group['glyphs'] if r['char']==key)
def mask(rec):
    img=Image.open(DIR/rec['png']);assert img.mode==rec['mode'] and list(img.size)==rec['size']
    return img
def export():
    import font_native as f
    import home_dogrula as h
    from lcl_codec import SOURCE
    from wad_codec import read_wad
    src=SOURCE/'files';out=ROOT/'yama/riivolution/RSWE08/files'
    manifest=json.loads((ROOT/'raporlar/manifest.json').read_text('utf-8'))
    for p,m in manifest['files'].items():
        assert sha((src/p).read_bytes())==m['source_sha256'] and sha((out/p).read_bytes())==m['sha256']
    DIR.mkdir(parents=True,exist_ok=True);data={'game':{},'home_font':{},'label':{}}
    def save(im,name):
        im.save(DIR/name)
        return {'png':name,'mode':im.mode,'size':list(im.size),'initial_pixel_sha256':sha(im.tobytes())}
    def member(b,i):
        r,*_=read_wad(b);_,l,o=r[i];return b[o:o+l]
    m1,m2=(src/'Global/Globals.mem1').read_bytes(),(src/'Global/Globals.mem2').read_bytes()
    n1,n2=(out/'Global/Globals.mem1').read_bytes(),(out/'Global/Globals.mem2').read_bytes()
    ctx,CTX=member(m2,25),member(n2,25)
    import struct
    for name,e in manifest['fonts'].items():
        i=e['member'];fmt=e['format'];tex=e['tex'];raw,new=member(m1,i),member(n1,i)
        count,off,g=f.metrics(raw);N,O,G=f.metrics(new)
        th,to=struct.unpack_from('>II',ctx,4+8*tex);size=256*512*(1 if fmt==1 else 4)
        native=ctx[to:to+size];v=f.decode(native,fmt);V=f.decode(CTX[to:to+size],fmt)
        rr=[]
        for z in e['glyphs']:
            c=z['char'];base=z['base'];gid=z['gid'];bg=f.gid(raw,base);old=f.gid(raw,c)
            im=Image.fromarray(f.glyph(V,G[gid]),'L' if fmt==1 else 'RGBA')
            assert sha(im.tobytes())==z['pixels_sha256']
            rr.append({**z,'source_gid':old,'donor_gid':bg,'donor_metric':list(g[bg]),'donor_pixel_sha256':sha(f.glyph(v,g[bg]).tobytes()),'metric':list(G[gid]),'map_offset':f.map_offset(raw,c),**save(im,f'game_{i}_{ord(c):04x}.png')})
        data['game'][sha(raw)]={'name':name,'atlas_sha256':sha(native),'source_ctx_sha256':sha(ctx),'member':i,'texture':tex,'texture_hash':th,'format':fmt,'source_count':count,'metric_offset':off,'glyphs':rr}
    for bank in ['american','english']:
        o=member((src/f'Global/{bank}.wad').read_bytes(),1);n=member((out/f'Global/{bank}.wad').read_bytes(),1)
        oi,ni=h.u8(o),h.u8(n)
        for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')):
            if r['EN']==r['TR']:continue
            key=r['member'];_,a,b=oi[key];_,A,B=ni[key];q,Q=o[a:a+b],n[A:A+B]
            if sha(q) in data['label']:continue
            im,off=h.read_i4(Q);source,_=h.read_i4(q);box=source.point(lambda v:255 if v>32 else 0).getbbox();roi=im.getbbox()
            data['label'][sha(q)]={'member':key,'text':r['TR'],'source_bbox':list(box),'roi':list(roi),'native_size':list(im.size),'data_offset':off,**save(im.crop(roi),f'home_label_{len(data["label"]):02}.png')}
        key=next(k for k in oi if k.endswith('.brfnt'));_,a,b=oi[key];_,A,B=ni[key];q,Q=o[a:a+b],n[A:A+B]
        if sha(q) not in data['home_font']:
            om,omt,oinf,og=h.parse_rfnt(q);nm,nmt,ninf,ng=h.parse_rfnt(Q);cw,ch=oinf[:2]
            rr=[]
            for cp in sorted(set(nm)-set(om)):
                gid=nm[cp];page,slot=divmod(gid,oinf[6]*oinf[7]);x=1+slot%oinf[6]*(cw+1);y=1+slot//oinf[6]*(ch+1)
                im=Image.frombytes('L',(cw,ch),bytes(v*17 for v in ng(gid)))
                rr.append({'char':chr(cp),'gid':gid,'metric':list(nmt[gid]),'page':page,'roi':[x,y,x+cw,y+ch],**save(im,f'home_glyph_{cp:04x}.png')})
            data['home_font'][sha(q)]={'member':key,'source_geometry':list(oinf),'source_metric_count':len(omt),'glyphs':rr}
    (DIR/'plan.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':export()
