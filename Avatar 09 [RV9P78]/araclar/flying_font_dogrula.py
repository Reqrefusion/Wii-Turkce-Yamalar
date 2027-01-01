"""Independent large flying font and source PAK proof."""
import hashlib,struct,xml.etree.ElementTree as ET
from flying_font import GAME,SOURCE,ROOT,ID,MEMBER,rows,rel
from avatar_codec import align
from strap_dogrula import parse as pak_read,payload
def sha(x):return hashlib.sha256(x).hexdigest()
def font_read(d):
    assert d[:4]==b'g4rc' and int.from_bytes(d[4:8],'big')==13
    e=16+int.from_bytes(d[12:16],'big')
    n=int.from_bytes(d[32:36],'big');at=d.index(b'glyh')+4;assert at+44*n==e
    glyphs={}
    for i in range(n):
        g=d[at+44*i:at+44*(i+1)];cp=int.from_bytes(g[:4],'big');assert cp not in glyphs;glyphs[cp]=g
    refs=[];p=48
    while p<at-4:
        magic,kind,ident,size=struct.unpack_from('>4sIII',d,p);assert magic==b'g4rc' and kind==7
        flags=struct.unpack_from('>I',d,p+16)[0]
        refs.append((ident,flags,d[p:p+16+size]));p+=16+size
    assert p==at-4 and d[e:e+4]==b'g4rc' and struct.unpack_from('>I',d,e+4)[0]==18
    ng,nt=struct.unpack_from('>II',d,e+16);groups=[struct.unpack_from('>III',d,e+24+12*j) for j in range(ng)]
    pos=e+24+12*ng;descs=[struct.unpack_from('>4I',d,pos+16*j) for j in range(nt)]
    st=pos+16*nt;assert st+sum(x[2] for x in groups)==len(d)
    payloads={}
    for ident,grp,off,l in descs:
        a=st+sum(x[2] for x in groups[:grp])+off
        assert (ident,grp) not in payloads and a+l<=len(d)
        payloads[ident,grp]=d[a:a+l]
    return glyphs,refs,groups,descs,payloads
def verify_font(old,new,r):
    aa,ar,ag,ad,ap=font_read(old);bb,br,bg,bd,bp=font_read(new)
    assert len(aa)==int(r['original_glyphs']) and len(bb)==len(aa)+6
    assert all(bb[k]==v for k,v in aa.items()) and set(bb)-set(aa)==set(map(ord,r['glyphs']))
    assert len(ar)==len(br) and [x[0] for x in ar]==[x[0] for x in br]
    ident,flags,ref=ar[1];nf=br[1][1];w=(flags&1023)+1;h=((flags>>10)&1023)+1
    assert flags>>20==5 and (w,h)==(256,128) and nf==(flags&~(1023<<10))|((2*h-1)<<10)
    assert ref[:16]+ref[20:]==br[1][2][:16]+br[1][2][20:]
    assert all(a==b for i,(a,b) in enumerate(zip(ar,br)) if i!=1)
    assert len(ag)==len(bg) and bg[0][:2]==ag[0][:2] and bg[0][2]-ag[0][2]==w*h*2 and ag[1:]==bg[1:]
    assert len(ad)==len(bd) and set(ap)==set(bp)
    assert bp[ident,0][-w*h*2:]==ap[ident,0] and len(bp[ident,0])==2*len(ap[ident,0])
    assert all(bp[k]==v for k,v in ap.items() if k!=(ident,0))
    for j,(i,g,o,l) in enumerate(ad):
        assert bd[j]==(i,g,o+(w*h*2 if g==0 and j else 0),l+(w*h*2 if j==0 else 0))
    used=set()
    for cp in map(ord,r['glyphs']):
        g=bb[cp];tex=struct.unpack_from('>I',g,16)[0];assert tex==1
        x,y,gw,gh=map(int,struct.unpack_from('>4f',g,20))
        assert x>=0 and y>=h and x+gw<=w and y+gh<=2*h and gw>0 and gh>0
        count=0
        for yy in range(2*h-y-gh,2*h-y):
            for xx in range(x,x+gw):
                o=((yy//4)*(w//4)+xx//4)*32+((yy%4)*4+xx%4)*2
                assert o not in used;used.add(o)
                c=int.from_bytes(bp[ident,0][o:o+2],'big')
                count+=bool(c&0x8000 or (c>>12)&7)
        assert count>0
    assert set(map(ord,'ÇĞİÖŞÜçğıöşü'))<=set(bb)
    return len(aa),len(bb)
def validate_flying():
    tree=ET.parse(ROOT/(ID+'.xml'));nodes={x.get('external'):x.attrib for x in tree.findall('./patch/file')}
    bytes_added=0
    for r in rows():
        n=r['pak'];d=(SOURCE/'Data'/f'{n}.pak').read_bytes();assert sha(d)==r['source_sha256'];src=pak_read(d);s=src[MEMBER]
        h=(ROOT/rel(n,'index')).read_bytes();a=(ROOT/rel(n,'append')).read_bytes()
        for label,b,off,resize in (('index',h,0,'false'),('append',a,len(d),'true')):
            x=nodes[rel(n,label)];assert (x['disc'],int(x['offset'],0),int(x['length'],0),x['resize'])==(f'/Data/{n}.pak',off,len(b),resize)
        restored=bytearray(h);restored[s[0]:s[0]+12]=d[s[0]:s[0]+12]
        prev=a[:int(r['base_append_size'])]
        assert sha(restored)==r['base_index_sha256'] and sha(prev)==r['base_append_sha256']
        old=bytes(restored)+d[len(h):]+prev;new=h+d[len(h):]+a
        aa,bb=pak_read(old),pak_read(new);assert aa.keys()==bb.keys();q=bb[MEMBER];assert aa[MEMBER]==s
        for k,v in aa.items():
            if k==MEMBER:continue
            assert v==bb[k] and old[v[1]:v[1]+v[3]]==new[v[1]:v[1]+v[3]]
        assert q[1]==align(len(old)) and q[0]==s[0] and q[4:]==s[4:]
        assert not any(new[len(old):q[1]]) and len(new)==align(q[1]+q[3]) and not any(new[q[1]+q[3]:])
        ob,nb=payload(old,s),payload(new,q);assert sha(ob)==r['source_font_sha256']
        before,after=verify_font(ob,nb,r);bytes_added+=len(a)-len(prev)
        print(n, 'HATA 0:',before,'->',after,'glyphs; old atlas pages, icon payloads and previous PAK members exact')
    print('FLYING FONT HATA 0: 2 native font copies, 12 added glyph mappings;',bytes_added,'added sparse bytes; all previous four part hashes recover exactly')
if __name__=='__main__':validate_flying()
