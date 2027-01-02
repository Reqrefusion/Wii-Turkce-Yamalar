# Independently verify PRS archives, reference tables, strings, native font cells, and HOME.
import csv,json,hashlib,struct,re,collections,io
import tls_ui_dogrula as tlscheck
import grade_ci8_dogrula as gradecheck
import grade_team_dogrula as teamcheck
import pause_native_dogrula as pausecheck
import header_native_dogrula as headercheck
import competition_native_dogrula as competitioncheck
from pathlib import Path
from xml.etree.ElementTree import parse
G=Path(__file__).resolve().parents[1]
BASE=Path.home()/'AppData/Local/Temp/opencode/wii/ROLP8P'
SRC=BASE/'kaynak/DATA/files/message';HSRC=BASE/'home/DATA/files/hbm/HomeButton2'
Y=G/'yama/riivolution';ID='ROLP8P'
def sha(b):return hashlib.sha256(b).hexdigest()
def le(b,i):return int.from_bytes(b[i:i+4],'little')
def be(b,i):return int.from_bytes(b[i:i+4],'big')
def prs(data,size):
    dst=bytearray();at=0;mask=0;control=0
    def take():
        nonlocal at,mask,control
        if mask==0:control=data[at];at+=1;mask=1
        v=bool(control&mask);mask=(mask<<1)&255;return v
    while at<len(data):
        if take():dst.append(data[at]);at+=1;continue
        if take():
            word=int.from_bytes(data[at:at+2],'little');at+=2
            if not word:assert at==len(data) and len(dst)==size;return bytes(dst)
            distance=8192-(word>>3)
            if word&7:count=(word&7)+2
            else:count=data[at]+1;at+=1
        else:
            count=(int(take())<<1)+int(take())+2;distance=256-data[at];at+=1
        assert 0<distance<=len(dst)
        for j in range(count):dst.append(dst[len(dst)-distance])
    raise AssertionError('no PRS terminator')
def archive(b):
    assert b[:13]==b'ThisIsOneFile' and le(b,52)==2
    out=[];end=640
    for at,name in ((0xc0,b'_work\\ref.bin'),(0x198,b'_work\\data.bin')):
        comp,flag,raw=le(b,at),le(b,at+4),le(b,at+8);off=le(b,at+16)
        assert b[at+20:].startswith(name) and off==end and off%32==0 and flag==1
        out.append(prs(b[off:off+comp],raw));end=(off+comp+31)//32*32
        assert not any(b[off+comp:end])
    assert end==len(b);return out
def refs(ref,data):
    n=le(ref,0);width=(len(ref)-4)//(n+1);assert 4+(n+1)*width==len(ref)
    rows={};flags={}
    for i in range(n):
        start=4+width*i;key=le(ref,start)
        for j in range(4,width,4):
            ptr=le(ref,start+j)
            if ptr==0:continue
            assert ptr%8==0 and le(data,ptr)==1
            offset=le(data,ptr+4);assert offset==ptr+20
            end=offset
            while data[end:end+2]!=b'\0\0':end+=2;assert end<len(data)
            ident=(i,key,j//4)
            rows[ident]=data[offset:end].decode('utf-16le');flags[ident]=data[ptr+8:ptr+20]
    return rows,flags
def finfo(b):
    w,h=map(int,re.search(rb'bitmapSize : (\d+) (\d+)',b).groups())
    n=int(re.search(rb'letter : (\d+)',b)[1])
    metrics=[tuple(map(int,t)) for t in re.findall(rb'index :\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)',b)]
    rr={int(k,16):int(v,16) for v,k in re.findall(rb'indexList : 0x([0-9a-f]+) 0x([0-9a-f]+)',b,re.I)}
    assert len(metrics)==n==len(rr)+1 and widthok(w,h)
    return w,h,metrics,rr
def widthok(w,h):return w==1024 and h%24==0
def cell(b,w,x,y):
    return bytes((b[(v*w+u)//4]>>(2*(u%4)))&3 for v in range(y-12,y+12) for u in range(x-12,x+12))
def homecheck(path,old,new,hrs,labels):
    name=Path(path).name
    if name.endswith('.csv'):
        a=list(csv.reader(io.StringIO(old[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        b=list(csv.reader(io.StringIO(new[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        assert len(a)==len(b)==4
        for org,tr,row in zip(a,b,[x for x in hrs if x['dosya']==name]):
            assert org==[row[k] for k in ('JA','EN','DE','FR','ES','IT','NL','CHN','TW','KOR')]
            assert tr==org[:1]+[row['TR']]+org[2:]
    else:
        def u8(b):
            assert b[:4]==bytes.fromhex('55aa382d');off=be(b,4);n=be(b,off+8);pool=off+n*12;out={}
            for i in range(1,n):
                t,o,l=struct.unpack_from('>III',b,off+12*i)
                if t>>24:continue
                at=pool+(t&0xffffff);out[b[at:b.index(0,at)].decode('ascii')]=b[o:o+l]
            return out
        def cmap(b):
            out={};at=16;n=struct.unpack_from('>H',b,14)[0]
            for i in range(n):
                size=be(b,at+4)
                if b[at:at+4]==b'CMAP':
                    lo,hi,mode,_=struct.unpack_from('>HHHH',b,at+8)
                    if mode==1:
                        for j in range(hi-lo+1):
                            gid=struct.unpack_from('>H',b,at+20+j*2)[0]
                            if gid!=65535:out[lo+j]=gid
                    elif mode==2:
                        count=struct.unpack_from('>H',b,at+20)[0]
                        for j in range(count):
                            code,gid=struct.unpack_from('>HH',b,at+22+j*4);out[code]=gid
                    else:raise AssertionError(mode)
                at+=size
            assert at==len(b);return out
        a,b=u8(old),u8(new);assert a.keys()==b.keys();font=next(k for k in a if a[k][:4]==b'RFNT')
        assert {k for k in a if a[k]!=b[k]}==labels|{font}
        aa,bb=cmap(a[font]),cmap(b[font]);assert all(bb[k]==v for k,v in aa.items())
        assert set(ord(c) for row in hrs for c in row['TR'] if c not in '\r\n')<=set(bb)
        for k in labels:assert a[k][:64]==b[k][:64] and len(a[k])==len(b[k])
def main():
    import argparse
    global Y
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=Y);Y=ap.parse_args().hedef
    lookup={};counts={};rows=[]
    pat=r'<[^>]*>|\{[^}]*\}|%(?:\d+\$)?(?:[-+#0]*\d*(?:\.\d+)?)?(?:hh|ll|[hlLzjt])?[diouxXfFeEgGaAcspn%]|[◆♪∀Б②①ΓΕИΔшΖ∴㎜]'
    for q in [G/'ceviri/metin.csv']:
        for r in csv.DictReader(q.open(encoding='utf-8-sig',newline='')):
            s,t=r['EN'],r['TR'];assert s not in lookup and (t or not s)
            assert int(r['id'])==len(rows) and (r['scope']!='original' or s==t)
            assert re.findall(pat,s)==re.findall(pat,t),(r['id'],s,t)
            assert s.count('\n')==t.count('\n'),(r['id'],s,t)
            if r['id']=='424':assert s==t
            lookup[s]=t;counts[s]=int(r['adet']);rows.append(r)
    manifest=json.loads((Y.parent/'manifest.json').read_text(encoding='utf8'));files={r['path']:r for r in manifest['files']}
    root=parse(Y/(ID+'.xml')).getroot();assert root.attrib['root']=='/riivolution' and root.find('id').attrib=={'game':'ROLP','developer':'8P'}
    xml={e.attrib['disc'][1:]:e.attrib['external'] for e in root.findall('.//file')};assert set(xml)==set(files)
    output=Y/ID/'files';assert {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}==set(files)
    def patched(path,original):
        if path not in files:return original
        rec=files[path];b=(output/path).read_bytes();assert xml[path]==ID+'/files/'+path
        assert sha(original)==rec['source'] and sha(b)==rec['output'] and len(b)==rec['size'] and original!=b
        return b
    counter=collections.Counter();rt=ch=ng=0;seen=set()
    for p in sorted(SRC.rglob('*EN.one')):
        path='message/'+p.relative_to(SRC).as_posix()
        a=p.read_bytes();b=patched(path,a);seen.update([path] if path in files else [])
        aa=archive(a);bb=archive(b);r1,flags1=refs(*aa);r2,flags2=refs(*bb)
        assert r2=={key:lookup[v] for key,v in r1.items()} and flags1==flags2
        # Header and fixed reference record structure after masking changed pointers.
        assert aa[0][:4]==bb[0][:4] and aa[1][:24]==bb[1][:24]
        rr=len(aa[0]);nn=le(aa[0],0);wd=(rr-4)//(nn+1)
        for j in range(nn):
            offset=4+j*wd;assert aa[0][offset:offset+4]==bb[0][offset:offset+4]
            for k in range(4,wd,4):assert bool(le(aa[0],offset+k))==bool(le(bb[0],offset+k))
        assert aa[0][4+nn*wd:]==bb[0][4+nn*wd:]
        n=len(r1);c=sum(v!=lookup[v] for v in r1.values());rt+=n;ch+=c;counter.update(r1.values())
        if path in files:assert (n,c)==(files[path]['runtime'],files[path]['changed'])
        ip=path[:-3]+'inf';bp=path[:-3]+'bpp'
        i0=p.with_suffix('.inf').read_bytes();b0=p.with_suffix('.bpp').read_bytes()
        i1=patched(ip,i0);b1=patched(bp,b0);seen.update(k for k in (ip,bp) if k in files)
        w,h,m0,map0=finfo(i0);w1,h1,m1,map1=finfo(i1)
        assert w==w1 and h1>=h and len(b1)==w1*h1//4 and len(b0)==w*h//4
        assert m1[:len(m0)]==m0 and all(map1[k]==v for k,v in map0.items())
        for gid in range(1,len(m0)):
            _,_,x,y=m0[gid];assert cell(b0,w,x,y)==cell(b1,w,x,y)
        for k,gid in map1.items():
            if k in map0:continue
            l,r,x,y=m1[gid];assert 0<=l<=r<24 and any(cell(b1,w,x,y))
        assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=set(map1)
        needed=set(map(ord,re.sub(r'<[^>]*>','',''.join(r2.values()))))-{10,13}
        assert needed<=set(map1),(path,needed-set(map1))
        delta=len(m1)-len(m0);ng+=delta
        if ip in files:assert files[ip]['glyphs']==delta
    hrs=list(csv.DictReader((G/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    labels={r['dosya'] for r in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    for path,rec in files.items():
        if rec['kind']!='home':continue
        old=(HSRC/Path(path).name).read_bytes();new=patched(path,old);homecheck(path,old,new,hrs,labels);seen.add(path)
    tl=tlscheck.rows(G);ls=px=0
    for path,rr in tl.items():
        old=(tlscheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=tlscheck.verify(path,old,new,rr);assert files[path]['kind']=='tls_ui' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==19
    for path,rr in gradecheck.rows(G).items():
        old=(gradecheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=gradecheck.verify(path,old,new,rr);assert files[path]['kind']=='grade_ci8' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==20
    for path,rr in teamcheck.rows(G).items():
        old=(teamcheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=teamcheck.verify(path,old,new,rr);assert files[path]['kind']=='grade_team' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==24
    for path,rr in pausecheck.rows(G).items():
        old=(pausecheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=pausecheck.verify(path,old,new,rr);assert files[path]['kind']=='pause_native' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==54
    for path,rr in headercheck.rows(G).items():
        old=(headercheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=headercheck.verify(path,old,new,rr);assert files[path]['kind']=='header_native' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==69
    for path,rr in competitioncheck.rows(G).items():
        old=(competitioncheck.SOURCE/path).read_bytes();new=patched(path,old)
        labels,pixels=competitioncheck.verify(path,old,new,rr);assert files[path]['kind']=='competition_native' and files[path]['labels']==labels and files[path]['pixels']==pixels
        ls+=labels;px+=pixels;seen.add(path)
    assert ls==104
    import kayis
    for path,old,new in kayis.patches():
        assert files[path]['kind']=='strap' and patched(path,old)==new;seen.add(path)
    print('TLS native labels',ls,'native pixels changed',px)
    assert seen==set(files) and counter==counts and (rt,ch,ng,len(rows))==(manifest['runtime'],manifest['changed'],manifest['glyphs'],manifest['unique'])
    print('HOME 8 prompts + 14 bitmap labels; runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'files',len(files),'HATA 0')
if __name__=='__main__':main()
