"""Editable exact native DefineFont3 curves and source/advance proof."""
from pathlib import Path
import struct,json,hashlib,zlib,sys
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'font_vectors'
def sha(b):return hashlib.sha256(b).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def swf(arc):
    import yama_uret as y
    _,off,n=y.u8_dosya_bul(arc,'SWFFont.swf');return arc[off:off+n]
def font(raw):
    import yama_uret as y
    assert raw[:3]==b'CWS';data=b'FWS'+raw[3:8]+zlib.decompress(raw[8:])
    br=y.BR(data,8);nb=br.u(5)
    for _ in range(4):br.u(nb)
    br.align();pos=br.p+4
    while pos+2<=len(data):
        h=struct.unpack_from('<H',data,pos)[0];pos+=2;code=h>>6;n=h&63
        if n==63:n=struct.unpack_from('<I',data,pos)[0];pos+=4
        if code==75:return y.SFont(data[pos:pos+n])
        pos+=n
    raise AssertionError('missing font')
def shape(f,i):
    o=f.tstart+f.offs[i];n=f.tstart+(f.offs[i+1] if i+1<f.ng else f.codeoff)
    return f.tag[o:n]
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def capture():
    import yama_uret as y
    BASE.mkdir(parents=True,exist_ok=True)
    a=swf(y.FONT_ARC.read_bytes());b=swf((y.FILES/'system/SwfFont.arc').read_bytes());f,q=font(a),font(b)
    assert y.font_turkce(a)==b
    plan=[]
    for old,tr,base in [(0x110,'ğ','g'),(0x141,'Ğ','G'),(0x142,'İ','I'),(0x152,'ş','s'),(0x153,'Ş','S')]:
        i=f.codes.index(old);d=f.codes.index(ord(base));assert q.codes[i]==ord(tr) and q.adv[i]==f.adv[d]
        nf,nl,contours,_=q.contours[i]
        raw=shape(q,i);assert y.shape_yaz(contours,nf,nl)==raw
        filename=f'{ord(tr):04x}.json';payload={'fill_bits':nf,'line_bits':nl,'contours':contours}
        (BASE/filename).write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        # SVG is a display/reference of the editable native commands, not a second source of truth.
        coords=[v for c in contours for cmd in c['cmds'] for v in cmd[1:]]
        xx=[cmd[j] for c in contours for cmd in c['cmds'] for j in range(1,len(cmd),2)]
        yy=[cmd[j] for c in contours for cmd in c['cmds'] for j in range(2,len(cmd),2)]
        path=' '.join(' '.join(map(str,cmd))+' ' for c in contours for cmd in c['cmds'])
        width=max(xx)-min(xx)+1000;height=max(yy)-min(yy)+1000
        (BASE/f'{ord(tr):04x}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{min(xx)-500} {min(yy)-500} {width} {height}"><path d="{path}" fill="black" fill-rule="evenodd"/></svg>\n',encoding='utf-8')
        plan.append({'old_code':old,'text':tr,'source_code':ord(base),'source_gid':d,'gid':i,'source_native_sha256':sha(shape(f,d)),'reused_slot_sha256':sha(shape(f,i)),'target_native_sha256':sha(raw),'old_advance':f.adv[i],'advance':q.adv[i],'file':filename})
    (BASE/'plan.json').write_text(json.dumps({'source_swf_sha256':sha(a),'target_swf_sha256':sha(b),'source_font_sha256':sha(f.tag),'font_name':f.name,'source_kerning_sha256':sha(f.kern_raw),'glyphs':plan},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def row(f,gid):
    p=info();assert sha(f.tag)==p['source_font_sha256'] and sha(f.kern_raw)==p['source_kerning_sha256']
    r=next(r for r in p['glyphs'] if r['gid']==gid)
    assert f.codes[gid]==r['old_code'] and f.codes[r['source_gid']]==r['source_code'] and f.adv[r['source_gid']]==r['advance']
    assert sha(shape(f,r['source_gid']))==r['source_native_sha256'] and sha(shape(f,gid))==r['reused_slot_sha256']
    v=json.loads((BASE/r['file']).read_text(encoding='utf-8'));assert v['fill_bits']==1 and v['line_bits']==0 and v['contours']
    return r,v
def load(f,gid):
    r,v=row(f,gid)
    return v['contours'],r['advance'],ord(r['text'])
def validate(a,b):
    import yama_uret as y
    p=info();assert sha(a)==p['source_swf_sha256'];f,q=font(a),font(b)
    slots={r['gid'] for r in p['glyphs']}
    for i in range(f.ng):
        if i not in slots:assert f.codes[i]==q.codes[i] and f.adv[i]==q.adv[i] and shape(f,i)==shape(q,i)
        else:
            r,v=row(f,i);assert q.codes[i]==ord(r['text']) and q.adv[i]==r['advance'] and shape(q,i)==y.shape_yaz(v['contours'],1,0)
    assert q.kern_raw==f.kern_raw and f.ng==q.ng
def verify():
    import yama_uret as y
    a=y.FONT_ARC.read_bytes();b=(y.FILES/'system/SwfFont.arc').read_bytes()
    s,t=swf(a),swf(b);validate(s,t);assert y.u8_degistir(a,'SWFFont.swf',y.font_turkce(s))==b
    print('SJZP41 five actual native DefineFont3 shapes/arc byte exact HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
