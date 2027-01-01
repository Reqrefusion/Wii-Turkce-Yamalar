"""Independent 12-character nottke2 native CMPR validator, no builder imports."""
import csv,struct
from dogrula import SRC,ROOT
from rgba8_dogrula import fnc
from cmpr_dogrula import layers
def atlas(a):
    assert a[:4]==b'FTBX' and struct.unpack_from('<I',a,4)[0]+8==len(a)
    i=12;out=[]
    for j in range(struct.unpack_from('<I',a,8)[0]):
        assert a[i:i+4]==b'TXET';l=struct.unpack_from('<I',a,i+4)[0];c=a[i:i+8+l];i+=8+l;w,h=struct.unpack_from('<II',c,24)
        assert c[40:44]==b'DXT1' and len(c)==100+w*h//2 and c[8:24].split(b'\0')[0]==('nottke2%d'%j).encode()
        q=100;blocks={}
        for y in range(0,h,8):
            for x in range(0,w,8):
                for yy in (0,4):
                    for xx in (0,4):blocks[(x+xx,y+yy)]=c[q:q+8];q+=8
        assert q==len(c);out.append((c,w,h,blocks))
    assert i==len(a);return out
def opacity(p,x,y):
    block=p[3][x//4*4,y//4*4];a,b,bits=struct.unpack('>HHI',block);idx=(bits>>(30-2*((y%4)*4+x%4)))&3
    return not(a<=b and idx==3)
def validate_nottke2(xml,fpaths,preview=False):
    src=SRC/'files/Data/font';dst=ROOT/'yama/riivolution/R8JPWR/files/Data/font';fp='nottke20.fnc';ap='nottke2.btf'
    n,old,s0,l0=fnc((src/fp).read_bytes());n1,new,s1,l1=fnc((dst/fp).read_bytes())
    assert n==6 and n1==7 and len(old)==215 and len(new)==227 and not any(s0) and s1[1]==2 and sum(s1)==2
    assert all(new[k]==v for k,v in old.items())
    fixes={ord(c) for c in 'ÇçÖöÜü'}
    assert all(l0(c)==l1(c) for c in range(32,256) if c not in fixes)
    a,b=atlas((src/ap).read_bytes()),atlas((dst/ap).read_bytes());assert len(a)==n and len(b)==n1 and a==b[:-1]
    assert b[-1][0][:8]==a[0][0][:8] and b[-1][0][24:100]==a[0][0][24:100]
    def mask(ch,source=True):
        fs,lookup,atlas=(old,l0,a) if source else (new,l1,b)
        p,x,y,bx,by,w,h=layers(fs[lookup(ord(ch))])[0]
        return tuple(tuple(opacity(atlas[p],xx,yy) for xx in range(x,x+w)) for yy in range(y,y+h))
    # All six actual source glyphs are the same empty box mask, not the displayed letters.
    placeholder=mask('¸');assert all(mask(ch)==placeholder for ch in 'ÇçÖöÜüéÀ')
    assert all(mask(ch)!=placeholder for ch in 'GgIiSsCcOoUu')
    rows=list(csv.DictReader((ROOT/'ceviri/nottke2_glifler.csv').open(encoding='utf-8',newline='')));assert [r['TR'] for r in rows]==list('ĞğİıŞşÇçÖöÜü')
    chars={ord(r['TR']) for r in rows};assert all(l1(c)==32 for c in range(256,512) if c not in chars)
    used=set();count=0
    def verify_fragment(source,dest):
        nonlocal count
        p,x,y,bx,by,w,h=source;dp,dx,dy,dbx,dby,dw,dh=dest
        assert dp==n and (dbx,dby,dw,dh)==(bx,by,w,h) and dx%4==x%4 and dy%4==y%4
        for yy in range(y//4*4,(y+h+3)//4*4,4):
            for xx in range(x//4*4,(x+w+3)//4*4,4):
                k=(dx+xx-x,dy+yy-y);assert k not in used;used.add(k);assert a[p][3][xx,yy]==b[dp][3][k];count+=1
    for j,r in enumerate(rows):
        ch=r['TR'];gid=l1(ord(ch));assert gid==247+j and new[gid][2]==0
        if ord(ch)<256:assert l0(ord(ch))!=gid
        br=old[l0(ord(r['base']))];bl=layers(br)[0];p,x,y,bx,by,w,h=bl;ls=layers(new[gid]);assert new[gid][0]==br[0]
        verify_fragment(bl,ls[0])
        if r['mark']:
            mp,mx,my,_,_,mw,mh=layers(old[l0(ord(r['mark']))])[0];trim=int(r['start']);my+=trim;mh-=trim
            coords=[(xx,yy) for yy in range(mh) for xx in range(mw) if opacity(a[mp],mx+xx,my+yy)]
            x0=min(x for x,y in coords);x1=max(x for x,y in coords)+1;y0=min(y for x,y in coords);y1=max(y for x,y in coords)+1
            mx+=x0;my+=y0;mw=x1-x0;mh=y1-y0
            if r['mode']=='double':
                assert len(ls)==3
                for k,mxx in enumerate((bx+1,bx+w-mw-1),1):verify_fragment((mp,mx,my,mxx,by-mh-1,mw,mh),ls[k])
            else:
                assert len(ls)==2;mb=by+h if r['mode']=='below' else by-mh-1
                verify_fragment((mp,mx,my,bx+(w-mw)//2,mb,mw,mh),ls[1])
        else:assert len(ls)==1
        # Native masks from distinct layers cannot overlap visible pixels; exact source marks.
        rendered=set()
        for dp,dx,dy,dbx,dby,dw,dh in ls:
            pix={(dbx+xx,dby+yy) for yy in range(dh) for xx in range(dw) if opacity(b[dp],dx+xx,dy+yy)}
            assert not rendered&pix;rendered|=pix
        if preview:
            print(ch)
            for yy in range(min(y for x,y in rendered),max(y for x,y in rendered)+1):print(''.join('#' if (xx,yy) in rendered else ' ' for xx in range(min(x for x,y in rendered),max(x for x,y in rendered)+1)))
    blank=b'\0\0\0\0\xff\xff\xff\xff';assert all(v==blank for k,v in b[-1][3].items() if k not in used)
    total=0
    for f in (fp,ap):
        key='/Data/font/'+f;assert key in fpaths and (src/f).stat().st_size==fpaths[key]
        nodes=[node for node in xml.findall('.//file') if node.attrib['disc']==key];assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+key;total+=(dst/f).stat().st_size
    print('NOTTKE2 CMPR FONT HATA 0 | 12 real glyphs, 6 original placeholder mappings repaired, 215 old metric records and 6 old atlas chunks exact;',count,'lossless source CMPR blocks;',total,'B')
    return total
