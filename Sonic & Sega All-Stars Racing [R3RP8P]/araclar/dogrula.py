# Independent STZ verifier: parse compressed payloads, pointers, original records and Riivolution paths.
import csv,json,hashlib,struct,zlib,collections,re,io
from pathlib import Path
from xml.etree.ElementTree import parse
import ui_hold_dogrula as UI
G=Path(__file__).resolve().parents[1]
S=Path.home()/'AppData/Local/Temp/opencode/wii/R3RP8P/kaynak/DATA/files/Resource/SumoToolResources'
Y=G/'yama/riivolution';ID='R3RP8P'
def sha(b):return hashlib.sha256(b).hexdigest()
def u32(b,i):return struct.unpack_from('>I',b,i)[0]
def stz(b):
    rows=list(struct.iter_unpack('>III',b[:72]));result=[]
    for j,(offset,size,cmp) in enumerate(rows):
        assert offset>=72 and (offset-72)%64==0 and offset+cmp<=len(b)
        if j:assert offset==rows[j-1][0]+((rows[j-1][2]+63)//64)*64
        raw=zlib.decompress(b[offset:offset+cmp]) if cmp else b''
        assert len(raw)==size
        groups=[];i=0
        while i<size:
            fmt,tsz,used,mark=struct.unpack_from('>4sIII',raw,i)
            assert mark==0x44332211 and tsz>=16 and used+16<=tsz and i+tsz<=size
            groups.append((fmt,raw[i:i+tsz]));i+=tsz
        assert i==size;result.append(groups)
    return result
def text(b):
    count=u32(b,24);rows=[]
    for j in range(count):
        key,ptr=struct.unpack_from('>II',b,28+j*8);ptr+=16
        assert ptr>=28+count*8 and ptr<16+u32(b,8)
        stop=b.index(0,ptr);assert stop<16+u32(b,8)
        rows.append((key,b[ptr:stop].decode('utf8')))
    return rows
def tex(b):
    count=u32(b,24);rr=[struct.unpack_from('>IIHHHHIIII',b,28+j*32) for j in range(count)]
    rr.sort(key=lambda x:x[6]);out={}
    for j,r in enumerate(rr):
        end=rr[j+1][6] if j+1<len(rr) else u32(b,8)
        assert r[6]<=end and end+16<=len(b)
        out[r[0]]=(r,b[r[6]+16:end+16])
        if r[1]==2:assert end-r[6]==r[9]*2
    assert len(out)==count
    return out
def fonts(b):
    n=u32(b,24);out={}
    for j in range(n):
        x=struct.unpack_from('>IHHIIIIII',b,28+j*32)
        a=[struct.unpack_from('>I10H',b,16+x[3]+24*k) for k in range(x[1])]
        assert a[-1][1]==65535
        out[x[0]]=(x,a)
    return out
def relo(b):
    n=u32(b,8)
    r=list(struct.iter_unpack('>II',b[20:16+n]))
    assert r[-1]==(0,0)
    return b[16:20],r[:-1]
def main():
    lookup={};counts={};rows=[]
    for f in [G/'ceviri/metin.csv']:
        for r in csv.DictReader(f.open(encoding='utf-8-sig',newline='')):
            s,t=r['EN'],r['TR']
            assert s not in lookup and (t or not s)
            assert int(r['id'])==len(rows) and (r['scope']!='original' or s==t)
            # Resource string tokens are preserved in original order.
            pat=r'\{[^}]*\}|<[^>]*>|%[\d\$\.]*[a-zA-Z]|[\ue000-\uf8ff]'
            assert re.findall(pat,s)==re.findall(pat,t),(r['id'],s,t)
            assert t.count('\n')==s.count('\n'),(r['id'],s,t)
            lookup[s]=t;counts[s]=int(r['adet']);rows.append(r)
    m=json.loads((G/'yama/manifest.json').read_text(encoding='utf8'))
    patch={r['path']:r for r in m['files']}
    root=parse(Y/(ID+'.xml')).getroot()
    assert root.attrib['root']=='/riivolution' and root.find('id').attrib=={'game':'R3RP','developer':'8P'}
    config={x.attrib['disc'][1:]:x.attrib['external'] for x in root.findall('.//file')}
    sysfiles={r['path']:r for r in m['system']}
    assert set(config)==set(patch)|set(sysfiles)
    assert set(str(x.relative_to(Y/ID/'files')).replace(chr(92),'/') for x in (Y/ID/'files').rglob('*.stz'))==set(patch)
    rt=ch=ng=0;counter=collections.Counter();seen=set();ui_rows=UI.rows();ui_count=ui_blocks=ui_alpha=0
    for p in sorted(S.rglob('*.stz')):
        if not p.stem.endswith(('_EN','_US')):continue
        path='Resource/SumoToolResources/'+p.relative_to(S).as_posix()
        old=p.read_bytes();r=patch.get(path)
        if r:
            assert config[path]==ID+'/files/'+path
            new=(Y/ID/'files'/path).read_bytes();assert sha(old)==r['source'] and sha(new)==r['output'] and len(new)==r['size'] and old!=new;seen.add(path)
        else:new=old
        n=c=g=0
        prev=None
        for aa,bb in zip(stz(old),stz(new)):
            assert [m for m,d in aa]==[m for m,d in bb]
            aa=dict((m,d) for m,d in aa if m!=b'RELO');bb2=dict((m,d) for m,d in bb if m!=b'RELO')
            for mag,a in aa.items():
                b=bb2[mag]
                if mag==b'TEXT':
                    src=text(a);tr=text(b);assert tr==[(k,lookup[v]) for k,v in src]
                    n+=len(src);c+=sum(v!=lookup[v] for k,v in src);counter.update(v for k,v in src)
                elif mag==b'PTEX' and a!=b:
                    ta,tb=tex(a),tex(b)
                    for key,(record,pixels) in ta.items():
                        q,qpx=tb[key]
                        assert record[:6]+record[7:]==q[:6]+q[7:]
                        if path in UI.FILES and key in ui_rows:
                            blocks,alpha=UI.check(key,record,pixels,qpx,ui_rows[key]);ui_count+=1;ui_blocks+=blocks;ui_alpha+=alpha
                        else:assert qpx==pixels
                elif mag==b'FONT' and a!=b:
                    f1,f2=fonts(a),fonts(b);assert set(f1)==set(f2)
                    pages=tex(bb2[b'PTEX'])
                    for k,(header,gr) in f1.items():
                        hdr,newgr=f2[k]
                        add=collections.Counter(newgr)-collections.Counter(gr)
                        assert not(collections.Counter(gr)-collections.Counter(newgr))
                        assert len(newgr)==len(gr)+sum(add.values())
                        if add:
                            assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=set(x[1] for x in newgr)
                            for q in add:
                                assert q[0] in pages and q[4]>0 and q[5]>0
                                rec,_=pages[q[0]];assert q[2]+q[4]<=rec[4] and q[3]+q[5]<=rec[5]
                        g+=sum(add.values())
                else:assert a==b,(path,mag)
            prev=bb2 if bb2 else prev
        # RELO blocks must keep every original record except PTEX table additions.
        ob=stz(old);nb=stz(new)
        for j,(a,b) in enumerate(zip(ob,nb)):
            for (mag,x),(mag2,y) in zip(a,b):
                if mag!=b'RELO':continue
                k,rr=relo(x);kk,ss=relo(y);assert k==kk
                if k==b'PTEX':
                    d=next(v for mm,v in nb[j-1] if mm==b'PTEX')
                    assert ss==[(65536,28+32*i) for i in range(u32(d,24))]
                else:assert x==y
        if r:assert (n,c,g)==(r['runtime'],r['changed'],r['glyphs']),(path,n,c,g)
        rt+=n;ch+=c;ng+=g
    assert ui_count==len(UI.FILES)*len(ui_rows)==8
    print('UI HOLD HATA 0:',ui_count,'physical texture labels',ui_blocks,'native CMPR blocks',ui_alpha,'alpha pixels')
    assert seen==set(patch) and counter==counts
    assert (rt,ch,ng,len(rows))==(m['runtime'],m['changed'],m['glyphs'],m['unique'])
    # Verify HOME source and output independent of native producer.
    hsrc=S.parents[2].parent.parent/'system/DATA/files/Resource/System/HomeButton2'
    hsrc=Path.home()/'AppData/Local/Temp/opencode/wii/R3RP8P/system/DATA/files/Resource/System/HomeButton2'
    hrs=list(csv.DictReader((G/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    labels={r['dosya'] for r in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    assert len(hrs)==8 and len(labels)==14
    def u8(b):
        assert b[:4]==bytes.fromhex('55aa382d')
        root=u32(b,4);n=u32(b,root+8);pool=root+12*n;out={}
        for i in range(1,n):
            t,o,l=struct.unpack_from('>III',b,root+12*i)
            if t>>24:continue
            at=pool+(t&0xffffff);name=b[at:b.index(0,at)].decode('ascii');out[name]=b[o:o+l]
        return out
    def cmap(b):
        out={};at=16;n=struct.unpack_from('>H',b,14)[0]
        for i in range(n):
            size=u32(b,at+4)
            if b[at:at+4]==b'CMAP':
                lo,hi,mode,_=struct.unpack_from('>HHHH',b,at+8)
                if mode==1:
                    for j in range(hi-lo+1):
                        gid=struct.unpack_from('>H',b,at+20+2*j)[0]
                        if gid!=65535:out[lo+j]=gid
                elif mode==2:
                    count=struct.unpack_from('>H',b,at+20)[0]
                    for j in range(count):
                        code,gid=struct.unpack_from('>HH',b,at+22+4*j);assert code not in out;out[code]=gid
                else:raise AssertionError(mode)
            at+=size
        assert at==len(b);return out
    import strap_dogrula
    strap_path='Resource/System/WristStrap/strap_ENG.tpl'
    assert set(sysfiles)=={'Resource/System/HomeButton2/'+fn for fn in ('home.csv','home_nosave.csv','homeBtn_ENG.arc')}|{strap_path}
    for path,r in sysfiles.items():
        name=Path(path).name;old=(hsrc.parent/'WristStrap'/name if path==strap_path else hsrc/name).read_bytes();new=(Y/ID/'files'/path).read_bytes()
        assert config[path]==ID+'/files/'+path and sha(old)==r['source'] and sha(new)==r['output'] and len(new)==r['size'] and new!=old
        if path==strap_path:
            assert sha((G/'ceviri/strap.csv').read_bytes())==r['csv']
            strap_dogrula.verify(old,new);continue
        if name.endswith('.csv'):
            a=list(csv.reader(io.StringIO(old[2:].decode('utf-16be'),newline=''),delimiter='\t'))
            b=list(csv.reader(io.StringIO(new[2:].decode('utf-16be'),newline=''),delimiter='\t'))
            for org,tr,row in zip(a,b,[x for x in hrs if x['dosya']==name]):
                assert org==[row[k] for k in ('JA','EN','DE','FR','ES','IT','NL','CHN','TW','KOR')]
                assert tr==org[:1]+[row['TR']]+org[2:]
        else:
            a,b=u8(old),u8(new);assert a.keys()==b.keys()
            f=next(k for k in a if a[k][:4]==b'RFNT')
            assert {k for k in a if a[k]!=b[k]}==labels|{f}
            aa,bb=cmap(a[f]),cmap(b[f]);assert all(bb[k]==v for k,v in aa.items())
            assert set(ord(c) for row in hrs for c in row['TR'] if c not in '\r\n')<=set(bb)
            for k in labels:assert a[k][:64]==b[k][:64] and len(a[k])==len(b[k])
    print('HOME 8 prompts, 14 bitmap labels, verified')
    print('runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'files',len(seen),'HATA 0')
if __name__=='__main__':main()
