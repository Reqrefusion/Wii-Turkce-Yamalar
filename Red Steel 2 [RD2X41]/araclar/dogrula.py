"""Independent validator of the generated compact Riivolution overlay and native fields."""
from pathlib import Path
import csv,struct,lzo,mmap,hashlib,re,xml.etree.ElementTree as ET
import native_abe as a
import motionplus as m
import red_home as home
import strap,strap_dogrula
from font_native import FONT_ENTRIES,validate_font
ROOT=a.ROOT
OUT=ROOT/'yama/riivolution'
BASE=OUT/'RD2X41/files'
XML=OUT/'RD2X41.xml'
def u32(b,p):return int.from_bytes(b[p:p+4],'little')
def be32(b,p):return int.from_bytes(b[p:p+4],'big')
def unpack_entry(raw,d):
    stored=u32(d,100);size=u32(d,128)
    assert len(raw)==stored==max(164,size+64)
    assert u32(raw,4)==size and u32(raw,12)==4
    n=u32(raw,32);p=36+n*4;xs=[]
    assert n==(size+262139)//262140
    for i in range(n):
        z=u32(raw,36+4*i)
        assert p+z<=len(raw)
        block=lzo.decompress(raw[p:p+z],False,min(262140,size-262140*i))
        assert len(block)==min(262140,size-262140*i)
        xs.append(block);p+=z
    assert p==32+u32(raw,0)
    return b''.join(xs)
def tables(v):
    # Native table check by numeric size fields, key offsets and exact NUL boundaries;
    # scan all possible even byte positions, independent from producer regex search.
    found=[]
    for p in range(4,len(v)-20,2):
        if u32(v,p+12)!=4:continue
        n=u32(v,p+16);size=u32(v,p+4);memory=u32(v,p+8)
        if not 0<n<10000 or memory!=size+8*n-4:continue
        q=p+20+n*28
        if q+4>len(v):continue
        words=u32(v,q);end=q+4+words*2
        if end!=p+size+8 or end>len(v):continue
        pool=v[q+4:end];records=[]
        for j in range(n):
            k=p+20+j*28;key=u32(v,k);off=u32(v,k+4)*2
            if off>=len(pool) or (off and pool[off-2:off]!=b'\0\0'):break
            e=off
            while e<len(pool) and pool[e:e+2]!=b'\0\0':e+=2
            if e==len(pool):break
            try:txt=pool[off:e].decode('utf-16le')
            except UnicodeDecodeError:break
            records.append((key,txt,v[k+8:k+28],off,e+2))
        if len(records)!=n:continue
        spans=sorted(set((o,e) for _,_,_,o,e in records))
        if not spans or spans[0][0]!=0 or spans[-1][1]!=len(pool) or any(x[1]!=y[0] for x,y in zip(spans,spans[1:])):continue
        found.append((p,end,u32(v,p),records))
    return found
def check_tables(old,new,tr):
    v=tables(old);w=tables(new)
    assert len(v)==len(w)>0
    assert u32(new,0)-u32(old,0)==len(new)-len(old)
    p=q=4;count=0
    for (s,e,k,rs),(ss,ee,kk,rr) in zip(v,w):
        assert old[p:s]==new[q:ss] and k==kk and len(rs)==len(rr)
        for (key,txt,attr,_,_),(key2,txt2,attr2,_,_) in zip(rs,rr):
            assert key==key2 and attr==attr2 and txt2==tr[key]
            count+=1
        p=e;q=ee
    assert old[p:]==new[q:]
    return count
def mag_start(v):
    hits=[x.start()-12 for x in re.finditer(b'MAGMA',v) if x.start()>=12 and x.start()-4+u32(v,x.start()-8)==len(v)]
    assert len(hits)==1
    return hits[0]
def check_ui(old,new,i,uirows):
    p0=mag_start(old);q0=mag_start(new)
    assert old[p0:p0+4]==new[q0:q0+4]
    assert u32(old,p0+4)==len(old)-p0-8 and u32(new,q0+4)==len(new)-q0-8
    assert u32(old,p0+8)==len(old)-p0-12 and u32(new,q0+8)==len(new)-q0-12
    order='little' if i==4 else 'big';enc='utf-16le' if i==4 else 'utf-16be'
    p=p0+12;q=q0+12;count=0
    for loc,src,tr in sorted(uirows[i]):
        assert loc>=p
        n=int.from_bytes(old[loc:loc+4],order)
        assert old[loc+4:loc+4+2*n].decode(enc)==src
        delta=loc-p
        assert old[p:loc]==new[q:q+delta]
        q+=delta
        nn=int.from_bytes(new[q:q+4],order)
        assert new[q+4:q+4+2*nn].decode(enc)==tr
        p=loc+4+2*n;q+=4+2*nn;count+=1
    assert old[p:]==new[q:]
    return count
def fst_paths():
    f=(m.TEMP/'motionplus/DATA/sys/fst.bin').read_bytes();n=be32(f,8);stack=[(n,'')];out={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        a0=be32(f,i*12);q=n*12+(a0&0xffffff);name=f[q:f.index(0,q)].decode('ascii');path=stack[-1][1]+'/'+name
        if a0>>24:stack.append((be32(f,i*12+8),path))
        else:out[path]=be32(f,i*12+8)
    return out
def bmg_read(data):
    assert data[:8]==b'MESGbmg1' and be32(data,8)==len(data)
    q=32;parts={}
    for _ in range(be32(data,12)):
        k=data[q:q+4];n=be32(data,q+4);parts[k]=data[q+8:q+n];q+=n
    assert q==len(data)
    inf=parts[b'INF1'];dat=parts[b'DAT1'];n=int.from_bytes(inf[:2],'big');step=int.from_bytes(inf[2:4],'big')
    assert (n,step)==(153,12) and dat[:2]==b'\0\0'
    out=[]
    for i in range(n):
        off=be32(inf,8+i*step);t=[]
        if not off:out.append('');continue
        p=off
        while p+2<=len(dat):
            x=int.from_bytes(dat[p:p+2],'big')
            if x==0:break
            if x==0x1a:
                l=dat[p+2];assert l>=4 and l%2==0;t.append('[['+dat[p:p+l].hex().upper()+']]');p+=l
            else:t.append(chr(x));p+=2
        else:raise AssertionError('BMG termination')
        out.append(''.join(t))
    return out,parts
def verify():
    xml=ET.parse(XML).getroot();assert xml.find('id').attrib=={'game':'RD2X','developer':'41'}
    # Yükleme ipucu resimleri (ipucu_ekranlari.py) ayrı üretilir; yalnız varlıkları denetlenir.
    ipucu=[r for r in xml.findall('./patch/file') if r.attrib['disc'].startswith('/logos/Splash/')]
    assert len(ipucu)==13 and all((OUT/r.attrib['external']).is_file() for r in ipucu)
    records=[r for r in xml.findall('./patch/file') if r not in ipucu];assert len(records)==24
    paths=fst_paths()
    def ext(r):
        f=OUT/r.attrib['external'];assert f.is_file();return f.read_bytes()
    d,t,mp,f1,f2=records[:5]
    assert d.attrib['disc']==t.attrib['disc']=='/RS2.bbf' and paths['/RS2.bbf']==a.SOURCE_SIZE
    doff=int(d.attrib['offset'],0);toff=int(t.attrib['offset'],0)
    db=ext(d);tb=ext(t)
    assert doff==5336 and len(db)==9197*200==int(d.attrib['length'],0) and d.attrib['resize']=='false'
    assert toff==a.SOURCE_SIZE//2048*2048 and len(tb)==int(t.attrib['length'],0) and t.attrib['resize']=='true'
    assert doff+len(db)<=toff<a.SOURCE_SIZE and toff+len(tb)>a.SOURCE_SIZE
    tr={};uirows={}
    for f in [ROOT/'ceviri/metin.csv']:
        for r in csv.DictReader(f.open(encoding='utf-8-sig',newline='')):tr[int(r['key'],16)]=r['TR']
    for r in csv.DictReader((ROOT/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='')):
        for x in r['locations'].split():
            i,p=x.split(':');uirows.setdefault(int(i),[]).append((int(p,16),r['EN'],r['TR']))
    wanted=set(a.EN)|set(a.UI)|set(FONT_ENTRIES)
    ntext=nui=0
    with a.SOURCE.open('rb') as h,mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as src:
        assert tb[:a.SOURCE_SIZE-toff]==src[toff:] and hashlib.sha256(src).hexdigest()==a.SOURCE_SHA
        cursor=a.SOURCE_SIZE
        for i in range(9197):
            p=doff+i*200;old=bytes(src[p:p+200]);new=db[i*200:(i+1)*200]
            if i not in wanted:assert new==old;continue
            # Only allocation size, data position and expanded length can change.
            mutable={*range(100,104),*range(120,124),*range(128,132)}
            assert all(old[j]==new[j] for j in range(200) if j not in mutable)
            off=u32(new,120);sz=u32(new,100);assert off==cursor and off+sz<=toff+len(tb)
            cursor+=sz
            oo=u32(old,120);os=u32(old,100);ov=unpack_entry(src[oo:oo+os],old)
            nv=unpack_entry(tb[off-toff:off-toff+sz],new)
            if i in a.EN:ntext+=check_tables(ov,nv,tr)
            if i in a.UI:nui+=check_ui(ov,nv,i,uirows)
            if i in FONT_ENTRIES:validate_font(i,ov,nv)
        assert cursor==toff+len(tb)
    assert (ntext,nui)==(1995,606)
    assert mp.attrib['disc']==m.DISC_DOL and paths[m.DISC_DOL]==m.DOL.stat().st_size
    pos=int(mp.attrib['offset'],0);new=ext(mp);assert mp.attrib['resize']=='false' and len(new)==int(mp.attrib['length'],0)==4576
    dol=m.DOL.read_bytes();old=dol[pos:pos+len(new)]
    o,op=bmg_read(old);r,rp=bmg_read(new)
    csvrows=list(csv.DictReader((ROOT/'ceviri/motionplus.csv').open(encoding='utf-8-sig',newline='')))
    assert o==[x['EN'] for x in csvrows] and r==[x['TR'] for x in csvrows]
    assert op[b'MID1']==rp[b'MID1'] and op[b'INF1'][:8]==rp[b'INF1'][:8]
    for i in range(153):assert op[b'INF1'][12+i*12:20+i*12]==rp[b'INF1'][12+i*12:20+i*12]
    import sys
    sys.path.insert(0,str(ROOT.parent/'araclar'))
    from brfnt_tr import Font,glyph_planes
    from brfnt_kapsama import bloklar,cmap_oku
    for rec,name in zip((f1,f2),m.FONT_NAMES):
        assert rec.attrib['disc']==m.DISC_FONT+name and paths[rec.attrib['disc']]==(m.FONTS/name).stat().st_size and rec.attrib['resize']=='true'
        old=Font((m.FONTS/name).read_bytes());data=ext(rec);c=cmap_oku(data,bloklar(data));f=Font(data)
        assert all(ord(x) in c for x in m.TARGETS)
        for cp,gid in old.cmap.items():
            assert cp in c and f.metrik(c[cp])==old.metrik(gid) and glyph_planes(f,c[cp])==glyph_planes(old,gid)
    home.validate_home(OUT,{e.attrib['disc']:e.attrib['external'] for e in records[5:8]})
    strap_dogrula.verify_strap(OUT,{e.attrib['disc']:e.attrib['external'] for e in records[8:]})
    print(f'HATA 0 | ABE {len(wanted)}/9197 patched, {ntext} native pool occurrences / 1491 keys, {nui} UI occurrences / 332, {len(FONT_ENTRIES)} font resources, MotionPlus 153 entries / 24 nonempty and 2 BRFNT 12/12')
    print('Virtual file length',toff+len(tb),'source untouched',a.SOURCE_SIZE)
    for r in records:
        data=ext(r);print(r.attrib['external'],len(data),hashlib.sha256(data).hexdigest())
if __name__=='__main__':
    import sys
    if '--system-only' in sys.argv:strap.verify_system(OUT)
    elif '--home-only' in sys.argv:home.verify_home_only(OUT)
    else:verify()
