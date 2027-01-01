"""Independent append-only GFX label validator; source and previous archive verified."""
import csv,struct,json,re,hashlib,mmap
from pathlib import Path
from xml.etree.ElementTree import parse
G=Path(__file__).resolve().parents[1];Y=G/'yama';F=Y/'riivolution/SRXE52/files'
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/SRXE52/kaynak/DATA/files'
MF=Y/'gfx_ui_manifest.json';BASE=Y/'manifest.json'
def sha(x):return hashlib.sha256(x).hexdigest()
def peel_static(i,t,u):
    if 'static' not in u:return i,t
    x=u['static'];assert sha(i)==x['index_sha'] and sha(t)==x['tail_sha']
    assert len(t)==x['prior_tail_size']+x['size']
    assert int.from_bytes(i[x['index_offset']:x['index_offset']+4],'little')==x['offset']
    j=bytearray(i);struct.pack_into('<I',j,x['index_offset'],x['prior_offset'])
    return bytes(j),t[:x['prior_tail_size']]
def recover_base():
    """Return previous validated patch bytes unchanged, even with a new tail appended."""
    m=json.loads(BASE.read_text(encoding='utf-8'));i=(F/'Data.pak').read_bytes();t=(F/'Data.dat.tail').read_bytes()
    files=m['files']
    if sha(i)==files['Data.pak']['sha'] and sha(t)==files['Data.dat.tail']['sha']:
        return i,t,m
    u=json.loads(MF.read_text(encoding='utf-8'))
    i,t=peel_static(i,t,u)
    assert sha(BASE.read_bytes())==u['base_manifest_sha'] and sha(i)==u['index_sha'] and sha(t)==u['tail_sha']
    orig=bytearray(i)
    for a in u['assets']:struct.pack_into('<I',orig,a['index_offset'],a['prior_offset'])
    orig=bytes(orig);prior=t[:u['base_tail_size']]
    assert sha(orig)==files['Data.pak']['sha']==u['base_index_sha']
    assert sha(prior)==files['Data.dat.tail']['sha']==u['base_tail_sha']
    assert len(prior)==files['Data.dat.tail']['size']
    return orig,prior,m
def readrec(source,tail,base,rec):
    from dogrula import resource
    typ,at,(o,fl,h,c,s)=rec
    if o>=base:
        rr=(typ,at,(o-base,fl,h,c,s));v,e=resource(tail,rr);return v,e+base
    return resource(source,rec)
def edit(b):
    """Independent SWF flag parser: all bytes before InitialText preserved exactly."""
    cid=int.from_bytes(b[:2],'little');p=2+(5+4*(b[2]>>3)+7)//8
    f,g=b[p:p+2];p+=2;font_id=None
    if f&1:font_id=int.from_bytes(b[p:p+2],'little');p+=2
    if g&128:p=b.index(0,p)+1
    if f&1 or g&128:p+=2
    if f&4:p+=4
    maxlen=None
    if f&2:maxlen=int.from_bytes(b[p:p+2],'little');p+=2
    if g&32:p+=9
    p=b.index(0,p)+1;pre=b[:p]
    if f&128:
        assert b.endswith(b'\0') and b.index(0,p)==len(b)-1
        text=b[p:-1].decode('utf-8')
    else:assert p==len(b);text=''
    return cid,font_id,maxlen,pre,text
def verify():
    from dogrula import idx,resource,tags,fonts
    oi,ot,m=recover_base();u=json.loads(MF.read_text(encoding='utf-8'))
    fi=(F/'Data.pak').read_bytes();ft=(F/'Data.dat.tail').read_bytes()
    ni,nt=peel_static(fi,ft,u)
    assert sha(ni)==u['index_sha'] and sha(nt)==u['tail_sha']
    assert nt[:len(ot)]==ot and len(ot)==u['base_tail_size']
    xml=parse(Y/'riivolution/SRXE52.xml').getroot();node=next(e for e in xml.findall('.//file') if e.get('disc')=='/Data.dat')
    assert int(node.get('offset'),16)==m['base'] and int(node.get('length'),16)==len(ft) and node.get('resize')=='true'
    assert len(xml.findall('.//file'))==5
    with (G/'ceviri/gfx_ui.csv').open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
    rows={(r['asset'],int(r['id'])):r for r in rs};assert len(rows)==len(rs)
    si=(SRC/'Data.pak').read_bytes();assert sha(si)==m['source_index']
    s,a,b=idx(si),idx(oi),idx(ni);assert s.keys()==a.keys()==b.keys() and len(a)==44666
    prior=bytearray(ni);cursor=m['base']+len(ot);hit=set();nassets=0
    with (SRC/'Data.dat').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        assert sha(d)==m['source_dat']
        for asset in u['assets']:
            name=asset['name'];old,new,original=a[name],b[name],s[name]
            assert old[0]==new[0]==original[0]=='Flash_Resource'
            assert old[:2]==new[:2] and old[2][1:]==new[2][1:]
            assert old[2][0]==asset['prior_offset'] and new[2][0]==cursor==asset['offset'] and old[1]==asset['index_offset']
            struct.pack_into('<I',prior,old[1],old[2][0])
            x,_=readrec(d,ot,m['base'],old);y,end=readrec(d,nt,m['base'],new);z,_=resource(d,original)
            assert end-cursor==asset['size'];cursor=end
            assert x[0]==y[0]==z[0] and sha(x[1])==asset['prior_binary'] and sha(y[1])==asset['binary']
            tx,ty,tz=tags(x[1]),tags(y[1]),tags(z[1]);assert [t for t,v in tx]==[t for t,v in ty]==[t for t,v in tz]
            fontmap={fonts(v)[0][0]:fonts(v)[1] for t,v in tx if t==75}
            count=0
            for (t,v),(_,w),(_,org) in zip(tx,ty,tz):
                if t!=37:assert v==w;continue
                assert v==org  # previous font-only patch did not touch labels
                cid,fid,ml,pre,en=edit(v);key=(name,cid)
                if key not in rows:assert v==w;continue
                q=rows[key];newid,newfont,newml,newpre,tr=edit(w)
                assert (cid,fid,ml,pre)==(newid,newfont,newml,newpre)
                assert en==q['EN'] and tr==q['TR'] and tr!=en and fid==int(q['font']) and sha(pre)==q['prefix_sha']
                TOK=r'<[^>]*>|\$[^$]*\$|[\r\n\t]'
                assert re.findall(TOK,en)==re.findall(TOK,tr)
                assert ml is None or len(tr)<=ml
                assert set(ord(c) for c in tr if c not in '\r\n\t')<=set(fontmap[fid])
                from native_inputs import verify_dynamic_label
                verify_dynamic_label(name,cid,fid,pre,en,tr,v,w)
                hit.add(key);count+=1
            assert count==asset['labels'];nassets+=1
    assert cursor==m['base']+len(nt) and bytes(prior)==oi and hit==set(rows)
    assert len(u['assets'])==nassets==len({r['asset'] for r in rs}) and u['labels']==len(hit)
    if 'static' in u:
        from gfx_static_dogrula import verify_static
        verify_static(ni,nt,fi,ft,u,m)
    print('GFX-UI HATA 0:',len(hit),'labels',nassets,'GFX assets; previous tail byte-exact, every unrelated index record exact, GFX fonts/scripts/media and all unrelated tags exact')
    return oi,ot,m
if __name__=='__main__':verify()
