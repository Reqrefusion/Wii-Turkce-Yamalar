"""Independent verification: static SWF text glyph indices, bounds, original prefix and all other bytes."""
import csv,struct,mmap
from gfx_ui_dogrula import G,SRC,sha,readrec
from dogrula import idx,resource,tags
def codes_for(body):
    flags=body[2];nmlen=body[4];n=int.from_bytes(body[5+nmlen:7+nmlen],'little')
    p=7+nmlen;w=4 if flags&8 else 2;cw=2 if flags&4 else 1
    off=p+int.from_bytes(body[p+w*n:p+w*(n+1)],'little')
    return [int.from_bytes(body[off+i*cw:off+(i+1)*cw],'little') for i in range(n)]
def text(body,codes):
    # RECT and MATRIX are source-bound by equality; parse the one text record independently.
    gb,ab=body[11:13];count=body[25];assert ab==10 and body[13]==143
    bits=''.join(f'{b:08b}' for b in body[26:-1]);assert body[-1]==0
    assert len(bits)>=count*(gb+ab) and '1' not in bits[count*(gb+ab):]
    chars=[];adv=[]
    for n in range(0,count*(gb+ab),gb+ab):
        chars.append(chr(codes[int(bits[n:n+gb],2)]))
        a=int(bits[n+gb:n+gb+ab],2);adv.append(a-(1<<ab) if a>>(ab-1) else a)
    return ''.join(chars),adv
def verify_static(pi,pt,ni,nt,u,m):
    x=u['static'];base=m['base']
    with (G/'ceviri/gfx_static.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert len(rows)==1
    r=rows[0];assert x['name']==r['asset'] and nt[:len(pt)]==pt and x['offset']==base+len(pt)
    a,b=idx(pi),idx(ni);old,new=a[x['name']],b[x['name']]
    assert old[0]==new[0]=='Flash_Resource' and old[:2]==new[:2] and old[2][1:]==new[2][1:]
    assert old[2][0]==x['prior_offset'] and new[2][0]==x['offset']
    orig=bytearray(ni);struct.pack_into('<I',orig,old[1],old[2][0]);assert bytes(orig)==pi
    with (SRC/'Data.dat').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        assert sha(d)==m['source_dat']
        source=idx((SRC/'Data.pak').read_bytes())[x['name']]
        z,_=resource(d,source);p,_=readrec(d,pt,base,old);q,end=readrec(d,nt,base,new)
    assert end==base+len(nt) and end-x['offset']==x['size']
    assert z[0]==p[0]==q[0] and sha(p[1])==x['prior_binary'] and sha(q[1])==x['binary']
    tt,tq,tz=tags(p[1]),tags(q[1]),tags(z[1]);assert [t for t,b in tt]==[t for t,b in tq]==[t for t,b in tz]
    assert p[1][:4]==q[1][:4]
    fid=int(r['font']);codes=next(codes_for(v) for t,v in tt if t==75 and int.from_bytes(v[:2],'little')==fid)
    hit=0
    for (t,v),(_,w),(_,zv) in zip(tt,tq,tz):
        if t!=11 or int.from_bytes(v[:2],'little')!=int(r['id']):assert v==w;continue
        assert v==zv and sha(v)==r['source_sha']
        assert v[:11]==w[:11] and v[12:25]==w[12:25] and int.from_bytes(v[14:16],'little')==fid
        en,ea=text(v,codes);tr,ta=text(w,codes)
        assert en==r['EN'] and tr==r['TR'] and en!=tr
        assert all(a>0 for a in ta) and sum(ta)<=sum(ea)
        donor=dict(zip(en,ea));donor[chr(304)]=donor['I'];assert all(donor[c]==a for c,a in zip(tr,ta) if c in donor)
        from native_inputs import verify_static_label
        verify_static_label(r,v,w,en,tr,ea,ta)
        hit+=1
    assert hit==1
    print('GFX-STATIC HATA 0: 1 native label; original source, glyph mapping, layout, prior tail, every unrelated tag and index record exact')
