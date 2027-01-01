"""Independent native world overlay verifier (no actual game/device launch)."""
import argparse,bisect,hashlib,json,mmap,struct,collections
import xml.etree.ElementTree as ET
import pak_codec as pc
import font_native as fn
import world_overlay as w

class View:
    def __init__(self,source,segments):
        self.source=source;self.segs=sorted(segments);self.starts=[s[0] for s in self.segs]
        self.size=max([len(source)]+[o+len(x) for o,x in self.segs]);last=0
        for o,d in self.segs:
            assert 0<=o<=self.size and len(d)>0 and o>=last
            last=o+len(d)
    def read(self,o,n):
        assert 0<=o and 0<=n and o+n<=self.size
        out=bytearray();end=o+n
        while o<end:
            j=bisect.bisect_right(self.starts,o)-1
            if j>=0 and o<self.segs[j][0]+len(self.segs[j][1]):
                a,d=self.segs[j];k=min(end,a+len(d));out+=d[o-a:k-a]
            else:
                k=min(end,self.starts[j+1] if j+1<len(self.starts) else end)
                assert k<=len(self.source)
                out+=self.source[o:k]
            o=k
        return bytes(out)

def check_stage(stage,mode):
    snapshot=w.check_catalog_snapshot(stage);m,rows,refs=w.inputs();stats=json.loads((stage/'manifest.json').read_text(encoding='utf8'))
    xml=ET.parse(stage/'R3MP01-world.xml');files=collections.defaultdict(list)
    for x in xml.findall('./patch/file'):
        a=x.attrib;assert a['resize']=='false' and a['disc'].startswith('/') and a['external'].startswith('/riivolution/')
        path=a['disc'][1:];rel=a['external'][13:];f=(stage/rel).resolve();assert f.is_relative_to(stage.resolve())
        data=f.read_bytes();o=int(a['offset']);assert len(data)==int(a['length'])
        files[path].append((o,data,rel))
    hashes=json.loads((w.ROOT/'ceviri/world_source_hashes.json').read_text(encoding='utf8'))
    counts=collections.Counter()
    for path,d in stats.items():
        archive=m['archives'][path];rawpath=w.acquire(path,archive['size'])
        try:
            with rawpath.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
                src=w.index(b);ver,idx,start,al,oldrows,names=src
                assert w.digest(b)==hashes[path]==d['source_sha256'] and len(b)==d['source_size']
                seg=files.pop(path,[]);assert len(seg)==len(d['segments'])
                for (o,data,rel),s in zip(seg,d['segments']):
                    assert (o,len(data),w.digest(data),rel)==(s['offset'],s['size'],s['sha256'],s['file'])
                v=View(b,[(o,z) for o,z,_ in seg]);assert v.size==len(b)+d['append_bytes']
                if mode=='inplace':assert v.size==len(b) and not d['append_bytes']
                first=start+oldrows[0][4];head=v.read(0,first);expected=bytearray(b[:first])
                fmt='>I4sIII' if ver==1 else '>I4sQII';step=20 if ver==1 else 24
                newrows=[struct.unpack_from(fmt,head,idx+step*i) for i in range(len(oldrows))]
                modified=set(d['modified']);overflow=set(d['overflow']);assert not modified&overflow
                assert all(oldrows[i][1] in (b'STRG',b'FONT',b'TXTR') for i in modified|overflow)
                if mode=='append':assert not overflow
                if ver==3:
                    pc.put(expected,88,v.size-start);h=hashlib.md5()
                    for p in range(64,v.size,1<<20):h.update(v.read(p,min(1<<20,v.size-p)))
                    assert h.digest()==head[8:24];expected[8:24]=h.digest()
                used_append=[];fonts=set();textures=set()
                for i,(r,q) in enumerate(zip(oldrows,newrows)):
                    assert q[1:3]==r[1:3];a=start+r[4];z=start+q[4]
                    if i not in modified:
                        assert r==q
                        # Compare every original unmodified resource directly.
                        assert v.read(a,r[3])==b[a:a+r[3]],(path,i,'non-target resource changed')
                    else:
                        assert q[0] in (0,1) and q[3]>0 and q[3]%al==0 and z%al==0
                        struct.pack_into(fmt,expected,idx+step*i,*q)
                        if z<len(b):assert z==a and q[3]==r[3]
                        else:used_append.append((z,q[3]))
                        if r[1]==b'FONT':fonts.add(i)
                        elif r[1]==b'TXTR':textures.add(i)
                    if r[1]==b'STRG':
                        old=pc.extract_member(b,src,i)
                        new=v.read(z,q[3]);new=pc.decompress(new,ver) if q[0] else new
                        A=pc.parse_strg(old);B=pc.parse_strg(new);assert A[:3]==B[:3]
                        for (lang,ss,raw),(lang2,ts,raw2) in zip(A[4],B[4]):
                            assert lang==lang2
                            if lang=='ENGL':
                                exp=[]
                                for j,s in enumerate(ss):
                                    key,en,tr,k=refs[path][(i,j)];assert key==f'{r[2]:x}' and s==en
                                    exp.append(tr if i in modified else s)
                                    if tr!=s:counts['requested_uses']+=1
                                    if tr!=s and i not in modified:assert i in overflow
                                assert exp==ts,(path,i,lang)
                                counts['english_uses']+=len(ss);counts['changed_uses']+=sum(s!=t for s,t in zip(ss,ts))
                            else:
                                assert ts==ss,(path,i,lang)
                                if A[0] in (0,1):assert raw==raw2
                        counts['strg']+=1
                assert bytes(expected)==head,(path,'unexpected header change')
                end=len(b)
                for o,n in sorted(used_append):assert o==end;end+=n
                assert end==v.size
                def member(i):
                    q=newrows[i];raw=v.read(start+q[4],q[3])
                    return pc.decompress(raw,ver) if q[0] else raw
                verified_tex=set();glyphs=0
                for i in fonts:
                    old=pc.extract_member(b,src,i);e=old.index(0,34);width={4:4,5:8}[pc.u(old,4)];aid=int.from_bytes(old[e+1:e+1+width],'big')
                    candidates=[j for j,q in enumerate(oldrows) if q[1:3]==(b'TXTR',aid)]
                    if not candidates:
                        assert pc.u(old,4)==4 and oldrows[i-1][1]==b'TXTR'
                        ot=pc.extract_member(b,src,i-1);assert w.digest(ot) in w.known_font_atlases().get(w.digest(old),set())
                        candidates=[j for j,q in enumerate(oldrows) if q[1:3]==oldrows[i-1][1:3]]
                    assert candidates and set(candidates)<=textures
                    for j in candidates:
                        ot=pc.extract_member(b,src,j);n=w.verify_pair(old,ot,member(i),member(j));verified_tex.add(j)
                    glyphs+=n
                assert verified_tex==textures and glyphs==d['glyphs']
                counts['glyphs']+=glyphs;counts['font_pairs']+=len(fonts);counts['modified']+=len(modified);counts['overflow']+=len(overflow);counts['patch_bytes']+=sum(len(z) for _,z,_ in seg)
                print(path,'HATA0',len(modified),'modified',len(overflow),'overflow',glyphs,'glyphs',flush=True)
        finally:rawpath.unlink()
    assert not files and snapshot==w.catalog_hash()
    print('WORLD HATA 0',dict(counts),flush=True)
    return counts

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('inplace','append'),default='inplace');ap.add_argument('--sample',action='store_true')
    a=ap.parse_args();stage=w.STAGE.parent/(w.STAGE.name+'_'+a.mode+('_sample' if a.sample else ''));check_stage(stage,a.mode)
