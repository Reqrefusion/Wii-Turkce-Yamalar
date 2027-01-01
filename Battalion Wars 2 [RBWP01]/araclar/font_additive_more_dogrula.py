"""Independent validation of original and additive IA4/RGBA8/ModelView P8 fonts."""
import csv,struct
from font_additive_dogrula import G,T,F,A,sha,fst,parse_fnc
NAMES=('Chisel_CN_L','Debugging','ModelView/fonta','ModelView/tcktape')
def atlas(b,fmt):
    assert b[:4] in (b'FTBG',b'FTBX') and struct.unpack_from('<I',b,4)[0]==len(b)-8
    out=[];p=12
    for i in range(struct.unpack_from('<I',b,8)[0]):
        t=b[p:p+4];l=struct.unpack_from('<I',b,p+4)[0];c=b[p:p+l+8];p+=l+8
        n=32 if fmt=='IA4' else 16
        w,h=struct.unpack_from(('>' if n==32 else '<')+'II',c,8+n)
        q=128 if fmt=='IA4' else 100 if fmt=='RGBA8' else len(c)-w*h
        size=w*h*(4 if fmt=='RGBA8' else 1)
        assert c[q-8:q-4]==b' PIM' and struct.unpack_from('<I',c,q-4)[0]==size
        assert c[8:8+n].split(b'\0')[0].endswith(str(i).encode())
        if fmt=='IA4':assert t==b'DXTG' and c[60:64].endswith(b'AI') and len(c)>=q+size;pal=None
        elif fmt=='RGBA8':assert t==b'TXET' and c[40:48]==b'A8R8G8B8' and len(c)==q+size;pal=None
        else:assert t==b'TXET' and c[40:44]==b'P8\0\0' and c[q-528:q-524]==b' LAP';pal=struct.unpack_from('>256H',c,q-520)
        out.append((c,w,h,q,n,pal))
    assert p==len(b);return out
def pixel(pg,x,y,fmt):
    c,w,h,q,n,pal=pg
    assert 0<=x<w and 0<=y<h
    if fmt=='RGBA8':
        z=q+64*((y//4)*(w//4)+x//4)+2*((y%4)*4+x%4)
        return int.from_bytes(c[z:z+2]+c[z+32:z+34],'big')
    z=q+32*((y//4)*(w//8)+x//8)+8*(y%4)+x%8
    return c[z] if pal is None else pal[c[z]]
def crop(pgs,r,fmt):
    assert r[1]==1
    p,x,y,bx,by,w,h=struct.unpack('<H6B',r[3][:8])
    return (p,x,y,bx,by,w,h),[[pixel(pgs[p],x+xx,y+yy,fmt) for xx in range(w)] for yy in range(h)]
def verify(xml):
    fpaths=fst();dol=(T/'native_font_runtime/sys/main.dol').read_bytes()
    assert sha(dol)=='7cf132b897d50112b07b4c1292c17725d7b08c57c37f0ad26fa83d275a83528c'
    assert sha(dol[0x317ac0:0x317bbc])=='5805f3548ba1dc460ce936e6e261fe5465c67dc6b14c2323e7638dc6c4dfd6e3'
    rows=list(csv.DictReader((G/'ceviri/native_glifler_more.csv').open(encoding='utf8',newline='')));assert len(rows)==24
    targets={f'/Data/font/{name}{suffix}' for name in NAMES for suffix in ('0.fnc','.btf')}
    nodes={n.get('disc'):n for n in xml.findall('.//file') if n.get('disc') in targets}
    assert set(nodes)==targets and all(n.get('external')=='RBWP01/files'+k for k,n in nodes.items())
    dst=G/'yama/riivolution/RBWP01/files/Data/font';total=pages=0
    for name in NAMES:
        fmt='IA4' if name==NAMES[0] else 'RGBA8' if name==NAMES[1] else 'P8'
        blank=0 if fmt=='IA4' else 0x77000000 if fmt=='RGBA8' else 0x0fff
        fn=name+'0.fnc';an=name+'.btf';f0=((A if '/' in name else F)/fn).read_bytes();a0=(A/an).read_bytes()
        assert len(f0)==fpaths['/Data/font/'+fn] and len(a0)==fpaths['/Data/font/'+an]
        f1=(dst/fn).read_bytes();a1=(dst/an).read_bytes();total+=len(f1)+len(a1)
        n0,r0,s0,l0=parse_fnc(f0);n1,r1,s1,l1=parse_fnc(f1)
        aa=atlas(a0,fmt);ab=atlas(a1,fmt);np=len(aa)
        assert (n0,np)==(6,7) if fmt=='IA4' else n0==np
        assert n1==np+1 and len(ab)==n1 and aa==ab[:np]
        assert len(r0)==215 and len(r1)==221 and not any(s0) and s1[1]==2 and sum(s1)==2
        assert all(r0[g]==r1[g] for g in r0) and all(l0(c)==l1(c) for c in range(256))
        assert all(struct.unpack_from('<H',r[3],8*i)[0]<n0 for r in r0.values() for i in range(r[1]))
        pages+=np
        c0,w,h,q,n,pal=aa[1 if fmt=='IA4' else 0];c1,W,H,Q,N,newpal=ab[-1]
        assert (w,h,q,n)==(W,H,Q,N) and len(c1)==q+w*h*(4 if fmt=='RGBA8' else 1)
        end=q if pal is None else q-520
        assert c0[:8]==c1[:8] and c0[8+n:end]==c1[8+n:end] and c0[q-8:q]==c1[q-8:q]
        rr=[r for r in rows if r['font']==name];assert [r['TR'] for r in rr]==list('\u011e\u011f\u0130\u0131\u015e\u015f')
        codes={ord(r['TR']) for r in rr};assert all(l1(c)==32 for c in range(256,512) if c not in codes)
        used=set()
        for j,r in enumerate(rr):
            gid=l1(ord(r['TR']));assert gid==247+j and r1[gid][2]==0
            (pg,x,y,bx,by,gw,gh),got=crop(ab,r1[gid],fmt)
            (_,_,_,obx,oby,ow,oh),old=crop(aa,r0[l0(ord(r['base']))],fmt)
            assert pg==np and (x,y)==(int(r['x']),int(r['y'])) and bx==obx and gw==ow and r1[gid][0]==r0[l0(ord(r['base']))][0]
            rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+gh)};assert not used&rect;used|=rect
            from native_font_inputs import verify_glyph
            if not verify_glyph(name,r,f0,a0,fmt,(pg,x,y,bx,by,gw,gh),r1[gid][0],got):
                print(name,r['TR'],'editable native crop verified');continue
            mode=r['mode'];oy,trim=map(int,(r['overlay_y'],r['trim']))
            mark=None
            if r['donor']=='breve':
                if fmt=='IA4':mark=[[161,253,48,0,48,253,161],[48,253,161,48,161,253,48],[0,161,253,253,253,161,0],[0,48,161,161,161,48,0]]
                elif fmt=='RGBA8':
                    e=0xff030303;z=blank;u=0xffffffff
                    mark=[[e,u,e,z,e,u,e],[e,u,e,z,e,u,e],[z,e,u,u,u,e,z],[z,z,e,e,e,z,z]]
                else:mark=[[0x3fff,blank,blank,blank,0x3fff],[0x6fff,0x1fff,blank,0x1fff,0x6fff],[blank,0x4fff,0x6fff,0x4fff,blank]]
            elif r['donor']:
                _,donor=crop(aa,r0[l0(ord(r['donor']))],fmt)
                if r['rect'].startswith('alpha:'):
                    donor=donor[int(r['rect'][6:]):]
                    coords=[(xx,yy) for yy,z in enumerate(donor) for xx,val in enumerate(z) if val&0x8000 or val&0x7000]
                    X,Y=min(x for x,y in coords),min(y for x,y in coords);X2,Y2=max(x for x,y in coords)+1,max(y for x,y in coords)+1
                else:X,Y,X2,Y2=map(int,r['rect'].split())
                mark=[z[X:X2] for z in donor[Y:Y2]]
            if mark:
                mh,mw=len(mark),len(mark[0]);left=(gw-mw)//2
                bands=[[blank]*left+z+[blank]*(gw-left-mw) for z in mark]
            if mode=='overlay':
                assert by==oby and gh==oh and all(v==blank for z in old[oy:oy+mh] for v in z)
                assert got==old[:oy]+bands+old[oy+mh:]
            elif mode=='erase':
                assert by==oby and gh==oh and got==[[blank]*gw for _ in range(trim)]+old[trim:]
            elif mode=='trim':assert by==(oby+trim)&255 and got==old[trim:]
            elif mode=='above':assert by==(oby-mh-1)&255 and got==bands+[[blank]*gw]+old
            elif mode=='below':assert by==oby and got==old+bands
            else:raise AssertionError(mode)
            assert any(v!=blank for z in got for v in z)
            print(name,r['TR'],'native GID',gid,'bearing',bx,by,'size',gw,gh)
        assert all(pixel(ab[-1],x,y,fmt)==blank for y in range(h) for x in range(w) if (x,y) not in used)
    print('NATIVE MORE FONT HATA 0: 4 pairs, 24 real Unicode glyphs,',pages,'old chunks, 860 old metrics, 1024 old lookup exact;',total,'B')
    return targets,total
