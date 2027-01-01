"""Read-only independent check of native additive Unicode mappings and source runtime."""
import csv,hashlib,struct
from pathlib import Path
G=Path(__file__).resolve().parents[1];T=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01'
F=T/'kaynak/DATA/files/Data/font';A=T/'font-audit/DATA/files/Data/font'
NAMES=('Chisel_CN','Chisel_CN_O','Techno_HB')
def sha(b):return hashlib.sha256(b).hexdigest()
def fst():
    b=(T/'native_font_runtime/sys/fst.bin').read_bytes();assert sha(b)=='19c7d4ae53be08a9e32ee13d4bddb4c5e7dce561b483efc8fe8ac2911e37898f'
    count=struct.unpack_from('>I',b,8)[0];pool=count*12;stack=[('',count)];out={}
    for i in range(1,count):
        while i>=stack[-1][1]:stack.pop()
        t,o,n=struct.unpack_from('>III',b,12*i);p=pool+(t&0xffffff);name=b[p:b.index(0,p)].decode('latin1')
        path=stack[-1][0]+'/'+name
        if t>>24:stack.append((path,n))
        else:out[path]=n
    return out
def parse_fnc(b):
    assert b[:4]==b'fnc0';nr,np,lo,zero,hi,z2=struct.unpack_from('<6H',b,4);assert (nr,lo,zero,z2)==(1,32,0,0)
    rec={}
    for gid in range(lo,hi+1):
        adv,n,k,off=struct.unpack_from('<IBBH',b,16+8*(gid-lo));p=24+8*off
        assert p>=16+8*(hi-lo+1);rec[gid]=(adv,n,k,b[p:p+8*n+4*k])
    adv,n,k,off=struct.unpack_from('<IBBH',b,16+8*(hi-lo))
    q=32+8*(off+n-1)+8*((k+1)//2)+8*nr
    count=struct.unpack_from('<I',b,q)[0];selector=b[q+4:q+260];assert count==1
    num=count+sum(bool(v) for v in selector);assert q+260+512*num==len(b)
    def lookup(c):
        page=0 if c<256 else selector[c>>8]-1;assert 0<=page<num
        return struct.unpack_from('<H',b,q+260+512*page+2*(c&255))[0]
    return np,rec,selector,lookup
def atlas(b):
    assert b[:4] in (b'FTBG',b'FTBX') and struct.unpack_from('<I',b,4)[0]==len(b)-8
    p=12;out=[]
    for i in range(struct.unpack_from('<I',b,8)[0]):
        t=b[p:p+4];l=struct.unpack_from('<I',b,p+4)[0];c=b[p:p+l+8];p+=l+8
        n=32 if t==b'DXTG' else 16;w,h=struct.unpack_from(('>' if n==32 else '<')+'II',c,8+n);q=len(c)-w*h
        assert w%8==h%4==0 and c[q-8:q-4]==b' PIM' and struct.unpack_from('<I',c,q-4)[0]==w*h
        if n==32:assert t==b'DXTG' and c[60:64].endswith(b'8I');pal=None
        else:assert t==b'TXET' and c[40:44]==b'P8\0\0' and c[q-528:q-524]==b' LAP';pal=struct.unpack_from('>256H',c,q-520)
        nm=c[8:8+n].split(b'\0')[0];assert nm.endswith(str(i).encode())
        out.append((c,w,h,q,n,pal))
    assert p==len(b);return out
def pixel(pg,x,y):
    c,w,h,q,_,pal=pg;assert 0<=x<w and 0<=y<h
    o=q+32*((y//4)*(w//8)+x//8)+8*(y&3)+(x&7);v=c[o]
    return v if pal is None else pal[v]
def crop(pgs,rec):
    assert rec[1]==1;p,x,y,bx,by,w,h=struct.unpack('<H6B',rec[3][:8])
    return (p,x,y,bx,by,w,h),[[pixel(pgs[p],x+xx,y+yy) for xx in range(w)] for yy in range(h)]
def verify(xml,fpaths=None):
    fpaths=fst() if fpaths is None else fpaths
    dol=(T/'native_font_runtime/sys/main.dol').read_bytes();assert sha(dol)=='7cf132b897d50112b07b4c1292c17725d7b08c57c37f0ad26fa83d275a83528c'
    # PPC native loader at VA 0x803558d8 computes table offset from final metric range,
    # counts nonzero 256-byte selector entries; renderer VA 0x8031c5f8 selects
    # high Unicode byte and (selector-1)<<9, then loads low byte's u16 GID.
    assert sha(dol[0x351438:0x351600])=='70133275d674b3c9f2896bb9c97359ea534fd7d9823e878fd3f3875a8cbf7aff'
    assert sha(dol[0x318158:0x3181a4])=='27e83f71d7ba5537f94e4ee994d8864370e14c90df9ab70361b04cd25ef84360'
    rows=list(csv.DictReader((G/'ceviri/native_glifler.csv').open(encoding='utf8',newline='')));assert len(rows)==18
    target={f'/Data/font/{name}{suffix}' for name in NAMES for suffix in ('0.fnc','.btf')}
    nodes={n.get('disc'):n for n in xml.findall('.//file') if n.get('disc') in target};assert set(nodes)==target and all(n.get('external')=='RBWP01/files'+k for k,n in nodes.items())
    total=old_pages=0
    for name in NAMES:
        fn=name+'0.fnc';an=name+'.btf';f0=(F/fn).read_bytes();a0=(A/an).read_bytes()
        assert len(f0)==fpaths['/Data/font/'+fn] and len(a0)==fpaths['/Data/font/'+an]
        dst=G/'yama/riivolution/RBWP01/files/Data/font';f1=(dst/fn).read_bytes();a1=(dst/an).read_bytes();total+=len(f1)+len(a1)
        n0,r0,s0,l0=parse_fnc(f0);n1,r1,s1,l1=parse_fnc(f1);assert n1==n0+1 and len(r0)==215 and len(r1)==221
        assert not any(s0) and s1[1]==2 and sum(s1)==2
        assert all(r0[g]==r1[g] for g in r0) and all(l0(c)==l1(c) for c in range(256))
        aa=atlas(a0);ab=atlas(a1);assert len(aa)==n0 and len(ab)==n1 and aa==ab[:n0];old_pages+=len(aa)
        c0,w,h,q,n,pal=aa[0];c1,W,H,Q,N,newpal=ab[-1];assert (w,h,q,n)==(W,H,Q,N)
        # New chunk only: exact template header other than name and its new palette.
        end=q if pal is None else q-520
        assert c0[:8]==c1[:8] and c0[8+n:end]==c1[8+n:end] and c0[q-8:q]==c1[q-8:q]
        rr=[r for r in rows if r['font']==name];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        codes={ord(r['TR']) for r in rr};assert all(l1(c)==32 for c in range(256,512) if c not in codes)
        used=set()
        for j,r in enumerate(rr):
            gid=l1(ord(r['TR']));assert gid==247+j and r1[gid][2]==0
            (pg,x,y,bx,by,gw,gh),got=crop(ab,r1[gid]);assert pg==n0 and (x,y)==(int(r['x']),int(r['y']))
            (_,_,_,obx,oby,ow,oh),old=crop(aa,r0[l0(ord(r['base']))]);assert bx==obx and gw==ow and r1[gid][0]==r0[l0(ord(r['base']))][0]
            rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+gh)};assert not used&rect;used|=rect
            from native_font_inputs import verify_glyph
            if not verify_glyph(name,r,f0,a0,'I8' if name=='Chisel_CN' else 'P8',(pg,x,y,bx,by,gw,gh),r1[gid][0],got):
                print(name,r['TR'],'editable native crop verified');continue
            mode=r['mode'];oy,trim=map(int,(r['overlay_y'],r['trim']));mark=None
            if r['donor'] and r['donor']!='breve':
                _,donor=crop(aa,r0[l0(ord(r['donor']))]);X,Y,X2,Y2=map(int,r['rect'].split());mark=[z[X:X2] for z in donor[Y:Y2]]
            if mode=='overlay':
                assert by==oby and gh==oh
                mh=len(mark) if mark else 3;mw=len(mark[0]) if mark else 5;left=(gw-mw)//2
                assert all(old[yy][xx]==got[yy][xx] for yy in range(gh) for xx in range(gw) if not(oy<=yy<oy+mh and left<=xx<left+mw))
                assert not any(v for z in old[oy:oy+mh] for v in z)
                att=[z[left:left+mw] for z in got[oy:oy+mh]]
                assert any(v for z in att for v in z) and (mark is None or att==mark)
            elif mode=='erase':assert by==oby and gh==oh and not any(v for z in got[:trim] for v in z) and got[trim:]==old[trim:]
            elif mode=='identity':assert by==oby and got==old
            elif mode=='trim':assert by==((oby+trim)&255) and got==old[trim:]
            elif mode=='above':
                delta=gh-oh;assert delta>=4 and by==((oby-delta)&255) and got[delta:]==old and not any(got[delta-1])
                if mark:
                    left=(gw-len(mark[0]))//2;assert [z[left:left+len(mark[0])] for z in got[:len(mark)]]==mark
                else:assert any(v for z in got[:delta-1] for v in z)
            elif mode=='below':
                assert by==oby and got[:oh]==old and mark;left=(gw-len(mark[0]))//2
                assert [z[left:left+len(mark[0])] for z in got[oh:]]==mark
            else:raise AssertionError(mode)
            assert any(v for z in got for v in z)
            print(name,r['TR'],'native GID',gid,'bearing',bx,by,'size',gw,gh)
        assert all(pixel(ab[-1],x,y)==0 for y in range(h) for x in range(w) if (x,y) not in used)
    print('NATIVE FONT HATA 0:',len(NAMES),'pairs, 18 real Unicode glyphs,',old_pages,'old page chunks, 645 old metrics, 768 lookup entries exact;',total,'B; other four font pairs checked separately')
    return target,total
