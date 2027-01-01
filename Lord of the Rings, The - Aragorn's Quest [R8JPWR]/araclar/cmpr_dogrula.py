"""Independent CMPR+I4 native font source and additive Unicode validation."""
import csv,struct,re,hashlib
from dogrula import SRC,ROOT
from rgba8_dogrula import fnc
def atlas(a):
    assert a[:4]==b'FTBG' and struct.unpack_from('<I',a,4)[0]+8==len(a)
    i=12;out=[];pages={}
    for j in range(struct.unpack_from('<I',a,8)[0]):
        assert a[i:i+4]==b'DXTG';l=struct.unpack_from('<I',a,i+4)[0];c=a[i:i+8+l];i+=8+l;out.append(c)
        name=c[8:40].split(b'\0')[0].decode();mt=re.search(r'(\d+)(_alpha)?$',name);idx=int(mt[1]);ia=bool(mt[2]);w,h=struct.unpack_from('>II',c,40)
        assert len(c)==152+(w*h if ia and c[62:64]==b'8I' else w*h//2) and w%8==h%8==0
        assert c[62:64] in (b'4I',b'8I') if ia else c[60:64]==b'1TXD'
        if ia and c[62:64]==b'8I':
            image=[[0]*w for _ in range(h)];q=152
            for y in range(0,h,4):
                for x in range(0,w,8):
                    for yy in range(4):image[y+yy][x:x+8]=c[q:q+8];q+=8
        elif ia:
            image=[[0]*w for _ in range(h)];q=152
            for y in range(0,h,8):
                for x in range(0,w,8):
                    for yy in range(8):
                        for xx,v in enumerate(c[q:q+4]):image[y+yy][x+2*xx]=v>>4;image[y+yy][x+2*xx+1]=v&15
                        q+=4
        else:
            image={};q=152
            for y in range(0,h,8):
                for x in range(0,w,8):
                    for yy in (0,4):
                        for xx in (0,4):image[(x+xx,y+yy)]=c[q:q+8];q+=8
        assert q==len(c);pages[idx,ia]=(c,w,h,image)
    assert i==len(a);return out,pages
def signed(v):return v if v<128 else v-256
def layers(r):
    assert len(r[3])>=8*r[1];return [(p,x,y,signed(bx),signed(by),w,h) for p,x,y,bx,by,w,h in struct.iter_unpack('<H6B',r[3][:8*r[1]])]
def mark(pg,l,start):
    p,x,y,_,_,w,h=l;y+=start;h-=start;im=pg[p,True][3]
    coords=[(xx,yy) for yy in range(h) for xx in range(w) if im[y+yy][x+xx]]
    x0=min(a for a,b in coords);x1=max(a for a,b in coords)+1;y0=min(b for a,b in coords);y1=max(b for a,b in coords)+1
    return p,x+x0,y+y0,x1-x0,y1-y0
def validate_cmpr(xml,fpaths,preview=False):
    src=SRC/'files/Data/font';dst=ROOT/'yama/riivolution/R8JPWR/files/Data/font';rows=list(csv.DictReader((ROOT/'ceviri/cmpr_glifler.csv').open(encoding='utf-8',newline='')));assert len(rows)==42
    total=metrics=oldchunks=blocks=alphapx=0
    for font in ('subtitles','Techno_HB','Chisel_CN_L','Chisel_CN_O','valhallabold','Debugging','valhalla'):
        fp=font+'0.fnc';ap=font+'.btf';n,old,s0,l0=fnc((src/fp).read_bytes());n1,new,s1,l1=fnc((dst/fp).read_bytes())
        assert (n1==n+1 or (font=='Debugging' and n1==n==7)) and len(old)==215 and len(new)==221 and not any(s0) and s1[1]==2 and sum(s1)==2
        assert all(old[x]==new[x] for x in old) and all(l0(x)==l1(x) for x in range(32,256))
        a,pa=atlas((src/ap).read_bytes());b,pb=atlas((dst/ap).read_bytes());assert len(b)==2*n1 and a==b[:-2]
        page=len(a)//2;assert page==n or (font=='Debugging' and page==6 and n==7 and max(z[0] for v in old.values() for z in layers(v))==5)
        for ia in (False,True):
            oldc=pa[0,ia][0];newc=pb[page,ia][0];assert newc[:8]==oldc[:8] and newc[40:152]==oldc[40:152]
        rr=[r for r in rows if r['font']==font];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        chars={ord(r['TR']) for r in rr};assert all(l1(c)==32 for c in range(256,512) if c not in chars)
        usedblocks=set();usedpx=set()
        def verify_fragment(source,dest):
            nonlocal blocks,alphapx
            sp,sx,sy,sbx,sby,sw,sh=source;dp,dx,dy,dbx,dby,dw,dh=dest
            assert dp==page and (dw,dh)==(sw,sh) and (dbx,dby)==(sbx,sby) and sx%4==dx%4 and sy%4==dy%4
            srcblocks=pa[sp,False][3];dstblocks=pb[dp,False][3]
            for yy in range(sy//4*4,(sy+sh+3)//4*4,4):
                for xx in range(sx//4*4,(sx+sw+3)//4*4,4):
                    key=dx+xx-sx,dy+yy-sy;assert key not in usedblocks;usedblocks.add(key)
                    assert srcblocks[xx,yy]==dstblocks[key];blocks+=1
            srcalpha=pa[sp,True][3];dstalpha=pb[dp,True][3]
            for yy in range(sh):
                for xx in range(sw):
                    key=(dx+xx,dy+yy);assert key not in usedpx;usedpx.add(key)
                    assert srcalpha[sy+yy][sx+xx]==dstalpha[dy+yy][dx+xx];alphapx+=1
        for j,r in enumerate(rr):
            ch=r['TR'];gid=l1(ord(ch));assert gid==247+j and new[gid][2]==0
            br=old[l0(ord(r['base']))];bl=layers(br)[0];p,x,y,bx,by,w,h=bl;trim=int(r['trim']);bl=(p,x,y+trim,bx,by+trim,w,h-trim)
            assert new[gid][0]==br[0];dstl=layers(new[gid]);assert len(dstl)==(2 if r['donor'] else 1)
            verify_fragment(bl,dstl[0])
            if r['donor']:
                p,x,y,mw,mh=mark(pa,layers(old[l0(ord(r['donor']))])[0],int(r['start']))
                mx=bx+(w-mw)//2;gap=int(r['gap']);my=by+trim-mh-gap if ch in 'Ğğİ' else by+h+gap
                verify_fragment((p,x,y,mx,my,mw,mh),dstl[1])
            if preview:
                # Composite decoded color-intensity times I4 alpha, preserving multi-layer bearings.
                bounds=(min(z[3] for z in dstl),min(z[4] for z in dstl),max(z[3]+z[5] for z in dstl),max(z[4]+z[6] for z in dstl));canvas=[[0]*(bounds[2]-bounds[0]) for _ in range(bounds[3]-bounds[1])]
                def rgb565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
                for p,x,y,bx,by,w,h in dstl:
                    for yy in range(h):
                        for xx in range(w):
                            u,v=x+xx,y+yy;d=pb[p,False][3][u//4*4,v//4*4];c0,c1,bits=struct.unpack('>HHI',d);p0,p1=rgb565(c0),rgb565(c1)
                            palette=(p0,p1,tuple((2*x+y)//3 for x,y in zip(p0,p1)),tuple((x+2*y)//3 for x,y in zip(p0,p1))) if c0>c1 else (p0,p1,tuple((x+y)//2 for x,y in zip(p0,p1)),(0,0,0))
                            rgb=palette[(bits>>(30-2*((v%4)*4+u%4)))&3];alpha=pb[p,True][3][v][u]
                            canvas[by-bounds[1]+yy][bx-bounds[0]+xx]=sum(rgb)*alpha//(765 if font=='valhalla' else 45)
                print(font,ch)
                for z in canvas:print(''.join(' .:+#'[min(4,v*5//256)] for v in z))
        assert all(v==bytes(8) for k,v in pb[page,False][3].items() if k not in usedblocks)
        assert all(v==0 for yy,z in enumerate(pb[page,True][3]) for xx,v in enumerate(z) if (xx,yy) not in usedpx)
        # Source game runtime loop reads n layers and advances descriptor pointer by 8 each draw.
        dol=(SRC.parent/'pal_audit/sys/main.dol').read_bytes();assert hashlib.sha256(dol).hexdigest()=='02afc045f267273cbbe06ce76409f351d6403af0d555c5147ab5f70acede305b'
        assert dol[0x8045c1c8-0x80003fe0:0x8045c1d8-0x80003fe0].hex()=='3bff00083b9c00017c1ce8404082ffe4' or dol[0x8045c1c8-0x80003fe0:0x8045c1d8-0x80003fe0].hex().startswith('3bff00083b9c0001')
        for name in (fp,ap):
            key='/Data/font/'+name;assert key in fpaths and (src/name).stat().st_size==fpaths[key]
            nodes=[node for node in xml.findall('.//file') if node.attrib['disc']==key];assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+key;total+=(dst/name).stat().st_size
        metrics+=len(old);oldchunks+=len(a);print(font,'6 real Unicode glyphs,',len(a),'old CMPR+'+('I8' if font=='valhalla' else 'I4')+' atlas chunks exact')
    print('CMPR+I4/I8 FONT HATA 0 | 42 true Unicode glyphs,',metrics,'old metrics,',oldchunks,'old chunks;',blocks,'copied original compressed blocks,',alphapx,'exact source alpha pixels;',total,'B')
    return total
