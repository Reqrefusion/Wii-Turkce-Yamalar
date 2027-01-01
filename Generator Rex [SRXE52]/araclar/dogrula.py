import strap_dogrula
# Independent Data.pak/Data.dat hash-table, stream, GFX glyph, and HOME verification.
from pathlib import Path
import csv,json,hashlib,struct,zlib,collections,re,io
from xml.etree.ElementTree import parse
G=Path(__file__).resolve().parents[1];SRC=Path.home()/'AppData/Local/Temp/opencode/wii/SRXE52/kaynak/DATA/files';Y=G/'yama/riivolution';ID='SRXE52'
def sha(b):return hashlib.sha256(b).hexdigest()
def le(b,i):return int.from_bytes(b[i:i+4],'little')
def be(b,i):return int.from_bytes(b[i:i+4],'big')
def idx(b):
    assert le(b,0)==2 and le(b,28)==len(b)
    p=32;out={}
    while p+20<len(b):
        at=p;meta=struct.unpack_from('<5I',b,p);p+=20
        names=[]
        for i in range(2):
            n=le(b,p);p+=4;names.append(b[p:p+n].decode('ascii'));p+=n
        assert names[0] not in out
        out[names[0]]=(names[1],at,meta)
    assert len(out)==44666 and b[p:]==bytes(16)
    return out
def stream(b,p):
    h=le(b,p);n=le(b,p+4);assert h>=4 and h%4==0
    sizes=[le(b,i) for i in range(p+8,p+4+h,4)];cursor=p+4+h;result=[]
    for i,s in enumerate(sizes):
        target=min(4096,n-4096*i);raw=b[cursor:cursor+s];cursor+=s
        if s==target:out=raw
        else:
            z=zlib.decompressobj();out=z.decompress(raw);assert z.eof and not z.unused_data
        assert len(out)==target;result.append(out)
    raw=b''.join(result);assert len(raw)==n
    return raw,cursor
def resource(b,rec):
    typ,at,(o,flag,h,c,s)=rec
    ref=le(b,o);n=le(b,o+ref+12)
    assert h==ref+12+8*n
    xml,x=stream(b,o+h+4);assert len(xml)==s and x==o+h+c+4
    z=[xml]
    for i in range(n):
        pair=o+h+4-8*n+8*i;cmp,raw=le(b,pair),le(b,pair+4)
        out,nx=stream(b,x);assert nx-x==cmp and len(out)==raw;x=nx;z.append(out)
    return z,x
def loc(b):
    n,ver=struct.unpack_from('>II',b);assert (n,ver)==(2396,1)
    base=8+12*n;records={}
    for i in range(n):
        key=b[8+8*i:16+8*i];off=be(b,8+8*n+4*i);end=b.index(0,base+off)
        records[key]=b[base+off:end].decode('utf8')
    assert len(records)==n and list(records)==sorted(records)
    return records
def tags(b):
    assert b[:3]==b'GFX' and le(b,4)==len(b)
    n=b[8]>>3;p=8+(5+4*n+7)//8+4;out=[]
    while p<len(b):
        h=int.from_bytes(b[p:p+2],'little');p+=2;t=h>>6;s=h&63
        if s==63:s=le(b,p);p+=4
        out.append((t,b[p:p+s]));p+=s
        if t==0:break
    assert p==len(b)
    return out
def fonts(b):
    id,fl,lang,nm=struct.unpack_from('<HBBB',b);name=b[5:5+nm];n=int.from_bytes(b[5+nm:7+nm],'little');p=7+nm;cw=2 if fl&4 else 1;ow=4 if fl&8 else 2
    off=[p+int.from_bytes(b[p+ow*i:p+ow*(i+1)],'little') for i in range(n+1)]
    q=off[-1];codes=[int.from_bytes(b[q+i*cw:q+(i+1)*cw],'little') for i in range(n)];q+=n*cw
    shapes=[b[off[i]:off[i+1]] for i in range(n)]
    if fl&128:
        metr=b[q:q+6];q+=6
        adv=[int.from_bytes(b[q+2*i:q+2*i+2],'little',signed=True) for i in range(n)];q+=2*n
        bb=[]
        for i in range(n):
            ln=(5+4*(b[q]>>3)+7)//8;bb.append(b[q:q+ln]);q+=ln
        kern=b[q:]
        assert len(kern)==2+int.from_bytes(kern[:2],'little')*(2*cw+2)
    else:metr=kern=b'';adv=[0]*n;bb=[b'']*n;assert q==len(b)
    return (id,fl,lang,name,metr,kern),dict(zip(codes,zip(shapes,adv,bb)))
def homeproof(old,new,labels,rr):
    if old[:2]==b'\xfe\xff':
        a=list(csv.reader(io.StringIO(old[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        assert len(new)>=len(old)
        text=new[2:].decode('utf-16be').rstrip('\0')
        assert len(new)==max(len(old),2+len(text.encode('utf-16be')))
        b=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
        assert len(a)==len(b)==len(rr)==4
        for org,tr,row in zip(a,b,rr):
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
        a,b=u8(old),u8(new);assert a.keys()==b.keys()
        f=next(k for k in a if a[k][:4]==b'RFNT');assert {k for k in a if a[k]!=b[k]}==labels|{f}
        aa,bb=cmap(a[f]),cmap(b[f]);assert all(bb[k]==v for k,v in aa.items())
        assert set(ord(c) for row in rr for c in row['TR'] if c not in '\r\n')<=set(bb)
        for k in labels:assert a[k][:64]==b[k][:64] and len(a[k])==len(b[k])
def main():
    import sys
    from gfx_ui_dogrula import verify as verify_ui
    if "--gfx-ui-only" in sys.argv:verify_ui();return
    base_i,base_t,base_m=verify_ui()
    lookup={};counts={};rows=[]
    pat=r'\$[^$]*\$|<[^>]*>|\{[^}]*\}|%[\d\$\.]*[a-zA-Z]|\[ICON_[^\]]+\]'
    for p in [G/'ceviri/metin.csv']:
        for row in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            s,t=row['EN'],row['TR'];assert s not in lookup and (t or not s)
            assert int(row['id'])==len(rows) and (row['scope']!='original' or s==t)
            assert re.findall(pat,s)==re.findall(pat,t) and all(s.count(k)==t.count(k) for k in ('\n','\r','\t','\xa0')),(row['id'],s,t)
            lookup[s]=t;counts[s]=int(row['adet']);rows.append(row)
    m=json.loads((G/'yama/manifest.json').read_text(encoding='utf8'));files=m['files'];assets={r['name']:r for r in m['assets']}
    root=parse(Y/(ID+'.xml')).getroot();assert root.find('id').attrib=={'game':'SRXE','developer':'52'} and root.attrib['root']=='/riivolution'
    xml={e.attrib['disc']:e.attrib for e in root.findall('.//file')};assert set(xml)=={'/Data.dat','/Data.pak','/hbm/message','/hbm/layout/ENG','/StrapReminder/en.tpl'}
    assert int(xml['/Data.dat']['offset'],16)==m['base'] and len(base_t)==files['Data.dat.tail']['size']
    out=Y/ID/'files';assert {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==set(files)
    for k,r in files.items():
        b=base_i if k=='Data.pak' else base_t if k=='Data.dat.tail' else (out/k).read_bytes();assert len(b)==r['size'] and sha(b)==r['sha']
        disc='/'+(k[:-5] if k.endswith('.tail') else k);assert xml[disc]['external']==ID+'/files/'+k
    d=(SRC/'Data.dat').read_bytes();i=(SRC/'Data.pak').read_bytes();assert sha(d)==m['source_dat'] and sha(i)==m['source_index']
    tail=base_t;base=m['base'];assert tail[:len(d)-base]==d[base:]
    nd=d[:base]+tail;ni=base_i;a,b=idx(i),idx(ni);assert a.keys()==b.keys()
    ix=bytearray(i);cursor=len(d);rt=ch=ng=nf=0;counter=collections.Counter()
    for name,r in assets.items():
        orig,new=a[name],b[name];assert orig[:2]==new[:2] and orig[2][1:]==new[2][1:]
        assert new[2][0]==r['offset']==cursor and orig[2][0]==r['source_offset'];struct.pack_into('<I',ix,orig[1],cursor)
        old,oe=resource(d,orig);data,end=resource(nd,new);assert end-cursor==r['size'];cursor=end
        assert old[0]==data[0] and sha(old[1])==r['source_binary'] and sha(data[1])==r['binary']
        if orig[0]=='ResourceLoc':
            rr,tt=loc(old[1]),loc(data[1]);assert tt=={k:lookup[v] for k,v in rr.items()}
            n=len(rr);c=sum(v!=lookup[v] for v in rr.values());assert (n,c)==(r['runtime'],r['changed']);rt+=n;ch+=c;counter.update(rr.values())
        else:
            t0,t1=tags(old[1]),tags(data[1]);assert [t for t,x in t0]==[t for t,x in t1]
            g=f=0
            for (mag,a0),(mag2,a1) in zip(t0,t1):
                if mag!=75:assert a0==a1;continue
                if a0==a1:continue
                h0,q0=fonts(a0);h1,q1=fonts(a1)
                assert (h0[0],h0[1]&~8,*h0[2:])==(h1[0],h1[1]&~8,*h1[2:])
                assert list(q1)[:len(q0)]==list(q0) and all(q1[k]==v for k,v in q0.items())
                assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=set(q1)
                for k in set(q1)-set(q0):assert len(q1[k][0])>2 and q1[k][1]>0
                from native_inputs import verify_gfx
                verify_gfx(name,old[1],a0,h0,q0,h1,q1)
                g+=len(q1)-len(q0);f+=1
            assert (g,f)==(r['glyphs'],r['fonts']);ng+=g;nf+=f
    from native_inputs import verify_providers,verify_home,verify_strap
    verify_providers(d,a)
    assert bytes(ix)==ni and cursor==len(nd) and counter==counts
    assert (rt,ch,ng,nf,len(rows))==(m['runtime'],m['changed'],m['glyphs'],m['fonts'],m['unique'])
    labels={x['dosya'] for x in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    rr=list(csv.DictReader((G/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    for k in ('hbm/message','hbm/layout/ENG'):homeproof((SRC/k).read_bytes(),(out/k).read_bytes(),labels,rr)
    assert xml['/StrapReminder/en.tpl']['resize']=='false'
    verify_home((SRC/'hbm/layout/ENG').read_bytes(),(out/'hbm/layout/ENG').read_bytes())
    verify_strap((SRC/'StrapReminder/en.tpl').read_bytes(),(out/'StrapReminder/en.tpl').read_bytes())
    strap_dogrula.verify(G,SRC,out)
    print('HOME 4 prompts +14 bitmap labels; runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'fonts',nf,'assets',len(assets),'HATA 0')
if __name__=='__main__':main()
