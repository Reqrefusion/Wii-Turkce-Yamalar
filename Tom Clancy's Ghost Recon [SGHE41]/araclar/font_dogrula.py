"""Independent SGHE41 RES/NLG/GX IA8 validator; no producer parsing or pixel-writing routines."""
import struct,re
import numpy as np

TR='çÇğĞıİöÖşŞüÜ'
GLYPH=re.compile(r'Glyph (\S+) Width (\d+) (\d+) (-?\d+)')
def deblock(b,off,n):
    yy,xx=np.indices((n,n));base=((yy//4)*(n//4)+xx//4)*32+(yy%4)*8+(xx%4)*2+off
    data=np.frombuffer(b,dtype=np.uint8)
    return np.stack((data[base],data[base+1]),axis=-1)

def read_res(b):
    start,count=struct.unpack_from('>II',b)
    assert start==32 and count>1
    directory=[]
    for j in range(count):
        h,o,z=struct.unpack_from('>3I',b,start+j*12)
        pos=o<<5;assert pos+z<=len(b);directory.append((h,pos,z))
    assert b[start+12*count:directory[0][1]]==bytes(directory[0][1]-start-12*count)
    for j,(h,pos,z) in enumerate(directory):
        end=directory[j+1][1] if j+1<count else len(b)
        assert end==(pos+z+31)&~31 and b[pos+z:end]==bytes(end-pos-z)
    fp=directory[-1][1];footer=b[fp:fp+directory[-1][2]]
    assert footer.startswith(b'NLG Font')
    text=footer.decode('latin1')
    ps,pc=map(int,re.search(r'PageSize (\d+) PageCount (\d+)',text).groups())
    rh=int(re.search(r'RenderHeight (\d+)',text)[1])
    assert pc==count-1
    matches=list(re.finditer(r'(?m)^Glyph (\S+) Width (\d+) (\d+) (-?\d+)\r$',text))
    assert matches
    records={};order=[];page=y=x=0
    for m in matches:
        tok=m[1];c=ord(tok) if len(tok)==1 else int(tok);adv,w,off=map(int,m.groups()[1:])
        assert c not in records and w>0
        if x+w>ps:x=0;y+=rh
        if y+rh>ps:x=0;y=0;page+=1
        assert page<pc and x+w<=ps
        records[c]=((adv,w,off),(page,x,y,w,rh),m[0][:-1]);order.append(c)
        x+=w
    end=matches[-1].end()+1
    assert text[end:].startswith('Kern ')
    assert all(matches[j].end()+1==matches[j+1].start() for j in range(len(matches)-1))
    levels=[];pix=[]
    for sig,pos,z in directory[:-1]:
        assert b[pos+8:pos+12]==b'WII\0' and b[pos+20:pos+24]==b'USH\x02'
        assert struct.unpack_from('>HH',b,pos+14)==(ps,ps)
        mips=b[pos+24];assert mips==b[pos+25] and mips>0
        q=pos+112;a=[];images=[]
        for j in range(mips):
            side=ps>>j;assert side>=4
            a.append((q,side));images.append(deblock(b,q,side));q+=2*side*side
        assert q==pos+z
        levels.append(a);pix.append(images)
    oldcells=np.zeros((pc,ps,ps),bool)
    for metrics,(page,x,y,w,h),line in records.values():oldcells[page,y:y+h,x:x+w]=True
    for pg,images in enumerate(pix):assert not np.any(images[0][~oldcells[pg]])
    return directory,fp,footer,end,ps,pc,rh,records,order,levels,pix,oldcells

def glyph_bitmap(parsed,c):
    r=parsed[7][c];pg,x,y,w,h=r[1]
    return parsed[10][pg][0][y:y+h,x:x+w]
def verify_source(b):
    p=read_res(b)
    coverage=''.join(c for c in TR if ord(c) in p[7] and np.any(glyph_bitmap(p,ord(c))[:,:,0]))
    return coverage

def verify_pair(a,b,entries,strip):
    A=read_res(a);B=read_res(b)
    da,fp,footer,insert,ps,pc,rh,R,order,levels,pix,occ=A
    db,FP,F,_,PS,PC,RH,Q,neworder,newlevels,newpix,allcells=B
    assert (fp,ps,pc,rh,levels)==(FP,PS,PC,RH,newlevels)
    assert da[:-1]==db[:-1] and da[-1][:2]==db[-1][:2]
    assert all(Q[c]==v for c,v in R.items()) and neworder[:len(order)]==order
    if entries is None:
        assert a==b and strip is None
        complete=verify_source(a);assert len(complete)==12
        return len(R),0,complete,0,0
    added=[ord(e['target']) for e in entries];assert added==neworder[len(order):] and len(set(added))==len(added)
    assert set(Q)==set(R)|set(added)
    expected_lines=('\r\n'.join(e['target_line'] for e in entries)+'\r\n').encode('latin1')
    assert F==footer[:insert]+expected_lines+footer[insert:]
    assert db[-1][2]==da[-1][2]+len(expected_lines)
    assert strip.shape[0]==rh and strip.ndim==3 and strip.shape[2]==2
    changed_mask=np.zeros_like(occ);seen=np.zeros(strip.shape[:2],bool)
    for e in entries:
        c=ord(e['target']);d=ord(e['donor'])
        om,op,ol=R[d];nm,np_,nl=Q[c]
        assert ol==e['source_line'] and nl==e['target_line']
        assert list(op)==e['source_rect'] and list(np_)==e['target_rect']
        assert nm[0]==om[0] and nm[2]==om[2] and nm[1]==e['width']<=om[1]
        donor=glyph_bitmap(A,d)
        assert not np.any(donor[:,nm[1]:,:]),'cropped native ink'
        pg,x,y,w,h=np_;base=pix[pg][0][y:y+h,x:x+w];target=newpix[pg][0][y:y+h,x:x+w]
        assert not np.any(base) and not occ[pg,y:y+h,x:x+w].any() and not changed_mask[pg,y:y+h,x:x+w].any()
        changed_mask[pg,y:y+h,x:x+w]=True
        sx=e['strip_x'];assert not seen[:,sx:sx+w].any();seen[:,sx:sx+w]=True
        assert np.array_equal(target,strip[:,sx:sx+w]) and np.any(target[:,:,0])
        old=donor[:,:w]
        if e['target']=='ı':
            ink=np.any(target!=0,axis=2)
            assert np.array_equal(target[ink],old[ink]) and np.any(target!=old)
        else:
            ink=np.any(old!=0,axis=2)
            assert np.array_equal(target[ink],old[ink]) and np.any(target!=old)
    assert not np.any(strip[~seen])
    expected=bytearray(a[:fp]);struct.pack_into('>I',expected,32+12*(len(da)-1)+8,len(F))
    # Re-read texture pixels by independent GX tile addresses. Guard all source pixels.
    basecount=mipcount=0
    for pg,ls in enumerate(levels):
        for j,(off,side) in enumerate(ls):
            old=pix[pg][j];new=newpix[pg][j]
            diff=np.any(old!=new,axis=2)
            if j==0:
                assert not np.any(diff&~changed_mask[pg])
                basecount+=int(diff.sum())
            else:
                f=1<<j
                # Independent block occupancy and integer box filter.
                for yy,xx in zip(*np.nonzero(diff)):
                    assert not np.any(old[yy,xx])
                    mask=changed_mask[pg,yy*f:(yy+1)*f,xx*f:(xx+1)*f]
                    assert mask.all()
                for yy in range(side):
                    for xx in range(side):
                        if np.any(old[yy,xx]):assert np.array_equal(old[yy,xx],new[yy,xx]);continue
                        mask=changed_mask[pg,yy*f:(yy+1)*f,xx*f:(xx+1)*f]
                        if mask.all():
                            block=newpix[pg][0][yy*f:(yy+1)*f,xx*f:(xx+1)*f]
                            v=(block.astype(np.uint32).sum(axis=(0,1))+f*f//2)//(f*f)
                            assert np.array_equal(v,new[yy,xx])
                        else:assert np.array_equal(old[yy,xx],new[yy,xx])
                mipcount+=int(diff.sum())
            expected[off:off+2*side*side]=b[off:off+2*side*side]
    assert bytes(expected)==b[:FP],'native metadata outside texture ROI changed'
    coverage=verify_source(b)
    assert set(coverage)==set(TR)&set(map(chr,Q))
    return len(R),len(added),coverage,basecount,mipcount
