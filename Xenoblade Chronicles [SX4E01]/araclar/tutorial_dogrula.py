"""Independent audit of source-fixed CMPR tutorial overlays.

Parse native U8 archives separately from the producer; validate every changed
4x4 native block, immutable bytes, physical duplicates, visible differences,
and all selected source SHA/regions. The main menu validator additionally
checks every byte of all unselected archive members.
"""
import csv,collections,hashlib,struct,re
from menu_audit import decode_tpl,TARGET
def sha(b):return hashlib.sha256(b).hexdigest()
def read_rows(root):
    rows=list(csv.DictReader((root/'ceviri/tutorial_labels.csv').open(encoding='utf8',newline='')))
    gs=collections.defaultdict(list)
    for r in rows:
        roi=tuple(map(int,r['roi'].split(',')))
        assert r['EN'] and r['TR'] and r['EN']!=r['TR']
        assert len(roi)==4 and all(v%4==0 for v in roi)
        assert 0<=roi[0]<roi[2]<=640 and 0<=roi[1]<roi[3]<=308
        gs[r['sha256']].append((r,roi))
    return gs
def native_members(d):
    for x in range(0,len(d),2048):
        if d[x:x+4]!=b'\x55\xaa\x38\x2d':continue
        tab=int.from_bytes(d[x+4:x+8],'big');count=int.from_bytes(d[x+tab+8:x+tab+12],'big')
        base=x+tab+count*12;dirs=[(count,'')]
        for i in range(1,count):
            t,o,l=struct.unpack_from('>III',d,x+tab+12*i)
            while i>=dirs[-1][0]:dirs.pop()
            st=base+(t&0xffffff);name=dirs[-1][1]+'/'+d[st:d.index(0,st)].decode('utf8')
            if t>>24:dirs.append((l,name))
            elif re.fullmatch(r'/arc/timg/[rc]ttrl_i\d{3}_\d{2}\.tpl',name):yield name,x+o,l
def verify_tutorial(root,source,outputs):
    d=(source/TARGET).read_bytes();q=outputs[TARGET];assert len(d)==len(q)
    from grafik_varliklari import plan,key,tutorial_expected
    assets=plan("tutorial");assert assets["source_archive_sha256"]==sha(d)
    refs=collections.defaultdict(list)
    gs=read_rows(root);count=collections.Counter();names=collections.defaultdict(list)
    selected=[];blockchanges=0;physical_regions=0;cache={}
    for name,o,l in native_members(d):
        a=d[o:o+l];s=sha(a)
        if s not in gs:continue
        b=q[o:o+l];assert a!=b and len(a)==len(b)
        rs=gs[s];count[s]+=1;names[s].append(name);physical_regions+=len(rs)
        assert struct.unpack_from('>III',a)==struct.unpack_from('>III',b)
        magic,num,tbl=struct.unpack_from('>III',a);assert magic==0x20af30 and num==1
        ih,pa=struct.unpack_from('>II',a,tbl);assert pa==0
        h,w,fmt,data=struct.unpack_from('>HHII',a,ih);assert (w,h,fmt)==(640,308,14)
        assert a[:data]==b[:data]
        p=data;changed=0;regions=[z for r,z in rs]
        for yy in range(0,h,8):
            for xx in range(0,w,8):
                for k in range(4):
                    px=xx+(k%2)*4;py=yy+(k//2)*4
                    diff=a[p:p+8]!=b[p:p+8]
                    if diff:
                        assert any(u<=px and py>=v and px+4<=U and py+4<=V for u,v,U,V in regions),(name,px,py)
                        changed+=1
                        # New CMPR blocks must be in opaque four-colour mode.
                        assert int.from_bytes(b[p:p+2],'big')>int.from_bytes(b[p+2:p+4],'big')
                    p+=8
        assert a[p:]==b[p:] and changed>0
        old=decode_tpl(a);new=decode_tpl(b)
        for box in regions:
            assert old.crop(box).tobytes()!=new.crop(box).tobytes(),(name,box)
        for r,z in rs:refs[key(r)].append(o)
        if s in cache:assert b==cache[s]
        else:
            for r,z in rs:tutorial_expected(a,b,r,old)
            cache[s]=b
        blockchanges+=changed;selected.append((o,o+l))
    assert set(count)==set(gs)
    assert refs.keys()==assets["rows"].keys()
    assert all(sorted(v)==sorted(assets["rows"][k]["physical_references"]) for k,v in refs.items())
    for s,rs in gs.items():
        assert all(int(r['count'])==count[s] and sorted(r['members'].split('|'))==sorted(names[s]) for r,z in rs)
    return selected,dict(tutorial_unique=len(gs),tutorial_physical=sum(count.values()),tutorial_regions=physical_regions,tutorial_blocks=blockchanges)
if __name__=='__main__':
    from menu_audit import SOURCE
    from tutorial_labels import ROOT,overlay_tutorials
    original=(SOURCE/TARGET).read_bytes()
    changed=overlay_tutorials(ROOT,SOURCE,original)
    spans,metrics=verify_tutorial(ROOT,SOURCE,{TARGET:changed})
    cursor=0
    for a,b in sorted(spans):
        assert cursor<=a and original[cursor:a]==changed[cursor:a]
        cursor=b
    assert original[cursor:]==changed[cursor:]
    print('TUTORIAL HATA 0',metrics,sha(changed))
