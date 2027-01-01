"""Local, sparse Riivolution overlays for R3MP01 world PAKs.
Default same-slot only; append is experimental (not Wii/Dolphin tested).
Existing compact patch is never touched. Source disk is read-only.
"""
import argparse,csv,hashlib,json,mmap,struct,subprocess,collections,zlib,lzo
from pathlib import Path
import xml.etree.ElementTree as ET
import pak_codec as pc
import font_native as fn
ROOT=pc.ROOT
TMP=pc.S.parent.parent/'worldscan'
WIT=ROOT.parent/'araclar/wit/wit.exe'
DISC=Path(r'E:\wbfs\Metroid Prime Trilogy [R3MP01]\R3MP01.wbfs')
MAN=ROOT/'ceviri/world_manifest.json'
STAGE=ROOT/'calisma/world_overlay/riivolution'

def digest(data):
    h=hashlib.sha256()
    for o in range(0,len(data),1<<20):h.update(data[o:o+(1<<20)])
    return h.hexdigest()

def index(data,check=True):
    if data[:4]==b'\0\3\0\5':
        n=pc.u(data,8);o=12;names={}
        for _ in range(n):
            typ,key,l=struct.unpack_from('>4sII',data,o)
            names[(typ,key)]=data[o+12:o+12+l].decode('ascii',errors='replace');o+=12+l
        n=pc.u(data,o);idx=o+4
        rows=[struct.unpack_from('>I4sIII',data,idx+20*i) for i in range(n)]
        ver,start,al=1,0,32
    else:
        assert data[:8]==b'\0\0\0\2\0\0\0@'
        assert data[64:72]==b'\0\0\0\3STRG' and data[76:80]==b'RSHD' and data[84:88]==b'DATA'
        sz,rh,ds=struct.unpack_from('>I4xI4xI',data,72);h=128+sz;start=h+rh
        assert len(data)==start+ds
        n=pc.u(data,128);o=132;names={}
        for _ in range(n):
            e=data.find(b'\0',o);assert e>=o
            typ,key=struct.unpack_from('>4sQ',data,e+1);names[(typ,key)]=data[o:e].decode('ascii',errors='replace');o=e+13
        n=pc.u(data,h);idx=h+4
        rows=[struct.unpack_from('>I4sQII',data,idx+24*i) for i in range(n)]
        ver,al=3,64
        if check:
            md=hashlib.md5()
            for o in range(64,len(data),1<<20):md.update(data[o:o+(1<<20)])
            assert md.digest()==data[8:24]
    assert rows and all(0<=start+r[4]<len(data) and r[3]>0 and start+r[4]+r[3]<=len(data) for r in rows)
    if check:assert all(x[4]+x[3]==y[4] for x,y in zip(rows,rows[1:])) and start+rows[-1][4]+rows[-1][3]==len(data)
    return ver,idx,start,al,rows,names

def legacy_catalog_hash():
    # Version 1 stages fingerprinted all compact CSV files, including records
    # which are not referenced by any world archive.
    h=hashlib.sha256()
    for f in sorted([MAN,ROOT/'ceviri/metin.csv',ROOT/'ceviri/world.csv']):
        h.update(f.name.encode('utf8'));h.update(f.read_bytes())
    return h.hexdigest()

def catalog_hash():
    # Version 2: fingerprint the actual closed dependency set for world
    # generation: every world row, each reused compact row, the world reference
    # and archive manifest, and the original source archive hashes.
    manifest,rows,_=inputs()
    sources=json.loads((ROOT/'ceviri/world_source_hashes.json').read_text(encoding='utf8'))
    payload=json.dumps({'manifest':manifest,'rows':rows,'source_sha256':sources},
                       ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf8')
    return hashlib.sha256(b'R3MP01-world-catalog-v2\0'+payload).hexdigest()

def check_catalog_snapshot(stage,snapshot=None):
    expected=snapshot or catalog_hash()
    stored=(stage/'catalog.sha256').read_text(encoding='ascii')
    # A legacy stamp is valid only if every legacy input byte still matches;
    # otherwise it needs a separately proved migration or a native rebuild.
    assert stored==expected or stored==legacy_catalog_hash(), 'CSV catalog changed; rebuild frozen world snapshot'
    return expected

def inputs():
    m=json.loads(MAN.read_text(encoding='utf8'))
    compact={int(r['id']):r for f in [ROOT/'ceviri/metin.csv'] for r in csv.DictReader(f.open(encoding='utf-8-sig',newline=''))}
    world={int(r['id']):r for f in [ROOT/'ceviri/world.csv'] for r in csv.DictReader(f.open(encoding='utf-8-sig',newline=''))}
    assert set(world)==set(range(m['new_rows']))
    rows={}
    for old in m['reuse']:
        r=compact[old['compact_id']];assert old['EN']==r['EN']
        rows['compact:'+r['id']]=r
    for i,r in world.items():
        ref=m['refs']['world:'+str(i)]
        assert (r['pak'],int(r['member']),r['asset'],int(r['index']))==tuple(ref[0])
        assert int(r['occ'])==len(ref)
        rows['world:'+str(i)]=r
    bypath=collections.defaultdict(dict)
    for k,refs in m['refs'].items():
        r=rows[k];tr=r['TR'] or r['EN'];assert pc.controls(tr)==pc.controls(r['EN']),k
        for path,i,key,j in refs:
            assert (i,j) not in bypath[path]
            bypath[path][(i,j)]=(key,r['EN'],tr,k)
    assert sum(len(x) for x in bypath.values())==m['new_uses']+m['reuse_uses']
    return m,rows,bypath

def acquire(path,expected):
    dest=(TMP/'DATA/files').resolve();raw=(dest/path).resolve()
    assert raw.is_relative_to(dest) and '/'+path in pc.fst_paths()
    if not raw.exists():
        proc=subprocess.run([str(WIT),'extract',str(DISC),str(TMP),'--overwrite','--files','+/files/'+path],capture_output=True)
        assert proc.returncode==0,proc.stderr
    assert raw.stat().st_size==expected
    return raw

def chunks(d):
    out=bytearray()
    for o in range(0,len(d),16384):
        s=d[o:o+16384];z=lzo.compress(s,9,False)
        if len(z)<len(s):out+=struct.pack('>h',len(z))+z
        else:out+=struct.pack('>h',-len(s))+s
    return bytes(out)

def source_algorithm(b,info):
    ver,_,start,_,rows,_=info
    if ver==3:return 'cmpd'
    kinds=set()
    for r in rows:
        if r[0]:
            d=b[start+r[4]+4:start+r[4]+6]
            kinds.add('zlib' if d[0]==0x78 and ((d[0]<<8)|d[1])%31==0 else 'lzo')
    return next(iter(kinds)) if len(kinds)==1 else None

def encode(d,ver,algorithm,align):
    options=[(0,d)]
    if algorithm=='zlib':z=struct.pack('>I',len(d))+zlib.compress(d,9)
    elif algorithm=='lzo':z=struct.pack('>I',len(d))+chunks(d)
    elif algorithm=='cmpd':
        c=chunks(d)
        if len(c)<len(d):z=b'CMPD'+struct.pack('>III',1,0xA0000000|len(c),len(d))+c
        else:z=None
    else:z=None
    if z is not None:
        assert pc.decompress(z,ver)==d
        options.append((1,z))
    flag,s=min(options,key=lambda x:len(x[1]))
    return flag,s+b'\xff'*(-len(s)%align)

def compact_strg(d,mapping):
    v,n,c,h,langs=pc.parse_strg(d)
    if v!=3:return pc.strg_patch(d,mapping)
    out=bytearray(d[:h]);pool={};head=h-(c+1)*4*n
    for j,(lang,ss,_) in enumerate(langs):
        q=head+j*(c+1)*4;total=0
        for i,s in enumerate(ss):
            if lang=='ENGL':s=mapping.get(s,s)
            enc=s.encode('utf-8')+b'\0';total+=len(enc)
            if enc not in pool:pool[enc]=len(out)-h;out+=struct.pack('>I',len(enc))+enc
            pc.put(out,q+4+i*4,pool[enc])
        pc.put(out,q,total)
    assert {lang:([mapping.get(s,s) for s in ss] if lang=='ENGL' else ss) for lang,ss,_ in langs}=={lang:ss for lang,ss,_ in pc.parse_strg(out)[4]}
    return bytes(out)

def verify_pair(old,ot,new,nt):
    p,fmt,rows,tail,aid,W,H=fn.parse(old,ot)
    P,FMT,nrows,TAIL,AID,NW,NH=fn.parse(new,nt[:52+W*struct.unpack_from('>H',nt,6)[0]//2])
    assert (p,fmt,tail,aid,W)==(P,FMT,TAIL,AID,NW) and NH>=H
    assert ot[:6]==nt[:6] and ot[8:]==nt[8:len(ot)]
    a={r[0]:r for r in rows};z={r[0]:r for r in nrows};assert a.keys()<=z.keys() and set(map(ord,fn.TARGET))<=z.keys()
    total=0
    for cp,r in a.items():
        if cp in map(ord,fn.TARGET) and not fn.has_real(ot,W,H,fmt,r):continue
        rr=z[cp];assert r[5:]==rr[5:] and fn.bounds(r,W,H)==fn.bounds(rr,W,NH)
        assert fn.plane(ot,W,H,fmt,r)==fn.plane(nt,W,NH,fmt,rr)
    for ch in fn.TARGET:
        cp=ord(ch);rr=z[cp];assert fn.has_real(nt,W,NH,fmt,rr)
        if cp not in a or not fn.has_real(ot,W,H,fmt,a[cp]):
            assert fn.bounds(rr,W,NH)[1]>=H and rr[5]==0;total+=1
    from font_varliklari import verify as verify_assets
    n=verify_assets(old,ot,new,nt)
    assert not n or n==total
    return total

_COMPACT_FONT_ATLASES=None
def known_font_atlases():
    global _COMPACT_FONT_ATLASES
    if _COMPACT_FONT_ATLASES is not None:return _COMPACT_FONT_ATLASES
    out=collections.defaultdict(set)
    for path in pc.paths():
        b=(pc.S/path).read_bytes();info=pc.package(b)
        for i,r in enumerate(info[4]):
            if r[1]!=b'FONT':continue
            f=pc.extract_member(b,info,i);t=pc.extract_member(b,info,i-1);*_,aid,W,H=fn.parse(f,t)
            assert info[4][i-1][1:3]==(b'TXTR',aid)
            out[digest(f)].add(digest(t))
    _COMPACT_FONT_ATLASES=out
    return out

def modifications(path,b,info,refs,archive,source_rows):
    ver,_,start,al,rows,names=info;algorithm=source_algorithm(b,info)
    actual=collections.Counter(r[1].decode('ascii',errors='replace') for r in rows);assert actual==archive['counts']
    groups=[];seen=set();glyphs=0;fontmeta={x['i']:x for x in archive['fonts']}
    for i,r in enumerate(rows):
        if r[1]==b'STRG':
            d=pc.extract_member(b,info,i);old=pc.parse_strg(d);ll={lang:ss for lang,ss,_ in old[4]}
            assert 'ENGL' in ll
            mapping={}
            for j,s in enumerate(ll['ENGL']):
                key,en,tr,k=refs[(i,j)];assert key==f'{r[2]:x}' and en==s;seen.add((i,j))
                row=source_rows[k]
                if k.startswith('world:') and (path,i,j)==(row['pak'],int(row['member']),int(row['index'])):
                    assert row['name']==names.get((r[1],r[2]),'')
                    assert row['FR']==ll.get('FREN',['']*len(ll['ENGL']))[j] and row['DE']==ll.get('GERM',['']*len(ll['ENGL']))[j]
                mapping[s]=tr
            t=pc.strg_patch(d,mapping)
            if t==d:continue
            flag,data=encode(t,ver,algorithm,al)
            # Preserve original foreign locales raw where possible. Use compacted
            # shared v3 pool only if normal representation overflows.
            if len(data)>r[3] and old[0]==3:
                q=compact_strg(d,mapping);fl,da=encode(q,ver,algorithm,al)
                if len(da)<len(data):t,flag,data=q,fl,da
            groups.append(({i:(flag,data,t)},0))
        elif r[1]==b'FONT':
            old=pc.extract_member(b,info,i);assert digest(old)==fontmeta[i]['hash']
            end=old.index(0,34);w={4:4,5:8}[pc.u(old,4)];aid=int.from_bytes(old[end+1:end+1+w],'big')
            texids=[j for j,q in enumerate(rows) if q[1:3]==(b'TXTR',aid)]
            if not texids:
                # The frontend and MP3 carry one unconverted MP2 FONT v4,
                # while the archive uses a remapped 64-bit TXTR ID. Accept
                # only the actual matching atlas proven by identical FONT and
                # TXTR payloads in the already-validated compact MP2 archives.
                assert pc.u(old,4)==4 and i>0 and rows[i-1][1]==b'TXTR',(path,i,hex(aid))
                donor=pc.extract_member(b,info,i-1)
                assert digest(donor) in known_font_atlases().get(digest(old),set()),(path,i,'unverified remapped atlas')
                texids=[j for j,q in enumerate(rows) if q[1:3]==rows[i-1][1:3]]
            # Duplicate resource IDs resolve by seek position; all copies must
            # receive the same verified atlas so no stale glyph texture remains.
            ot=pc.extract_member(b,info,texids[0])
            assert all(pc.extract_member(b,info,j)==ot for j in texids),(path,i,hex(aid))
            F,T,todo=fn.make(old,ot)
            if not todo:continue
            count=verify_pair(old,ot,F,T);assert count==len(todo)
            group={i:(*encode(F,ver,algorithm,al),F)}
            group.update({j:(*encode(T,ver,algorithm,al),T) for j in texids})
            # Shared TXTR atlas groups must be atomic, and all proposals identical.
            shared=[k for k,(g,_) in enumerate(groups) if set(g)&set(group)]
            for k in reversed(shared):
                g,n=groups.pop(k);assert all(g[j]==group[j] for j in set(g)&set(group)),(path,i,'shared font conflict')
                group.update(g);count+=n
            groups.append((group,count))
    assert seen==set(refs)
    return groups

def virtual_md5(b,header,segments,tail,first):
    h=hashlib.md5();h.update(header[64:]);pos=first
    for o,data in sorted(segments):
        assert o>=pos
        for k in range(pos,o,1<<20):h.update(b[k:min(o,k+(1<<20))])
        h.update(data);pos=o+len(data)
    for k in range(pos,len(b),1<<20):h.update(b[k:k+(1<<20)])
    h.update(tail);return h.digest()

def make_overlay(path,b,info,groups,mode):
    ver,idx,start,al,rows,names=info;first=start+rows[0][4];header=bytearray(b[:first]);tail=bytearray();segments=[];done={};overflow=[];glyphs=0
    fmt='>I4sIII' if ver==1 else '>I4sQII';step=20 if ver==1 else 24
    for group,count in groups:
        if mode=='inplace' and any(len(x[1])>rows[i][3] for i,x in group.items()):overflow.extend(group);continue
        glyphs+=count
        for i,(flag,data,expected) in group.items():
            r=rows[i]
            if len(data)<=r[3]:
                data+=b'\xff'*(r[3]-len(data));new=(flag,r[1],r[2],r[3],r[4]);segments.append((start+r[4],data))
            else:
                new=(flag,r[1],r[2],len(data),len(b)+len(tail)-start);tail+=data
            struct.pack_into(fmt,header,idx+step*i,*new);done[i]=expected
    if ver==3:
        pc.put(header,88,len(b)+len(tail)-start);header[8:24]=virtual_md5(b,header,segments,tail,first)
    out=[]
    if header!=b[:first]:out.append((0,bytes(header)))
    # Merge only directly adjacent changed slots, never include unrelated payload.
    for o,data in sorted(segments):
        if out and out[-1][0]+len(out[-1][1])==o:out[-1]=(out[-1][0],out[-1][1]+data)
        else:out.append((o,data))
    if tail:out.append((len(b),bytes(tail)))
    return out,done,overflow,glyphs

def build(mode,only=None):
    snapshot=catalog_hash();m,rows,refs=inputs();assert snapshot==catalog_hash();stage=STAGE.parent/(STAGE.name+'_'+mode)
    if only:stage=stage.parent/(stage.name+'_sample')
    stage.mkdir(parents=True,exist_ok=True)
    xml=ET.Element('wiidisc',version='1');ET.SubElement(ET.SubElement(xml,'id',game='R3M'),'region',type='P')
    opts=ET.SubElement(xml,'options');sec=ET.SubElement(opts,'section',name='Metroid dünya yaması')
    op=ET.SubElement(sec,'option',name='Dünya Türkçe ('+mode+')',id='r3mp01-world-'+mode,default='0')
    ET.SubElement(ET.SubElement(op,'choice',name='Etkin'),'patch',id='r3mp01-world-'+mode)
    patch=ET.SubElement(xml,'patch',id='r3mp01-world-'+mode)
    stats={}
    hashes_file=ROOT/'ceviri/world_source_hashes.json'
    hashes=json.loads(hashes_file.read_text(encoding='utf8')) if hashes_file.exists() else {}
    for path,a in m['archives'].items():
        if only and path not in only:continue
        if not (a['counts'].get('STRG',0) or a['fonts']):continue
        raw=acquire(path,a['size'])
        try:
            with raw.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
                info=index(b);assert info[0]==a['version'];sha=digest(b)
                if path in hashes:assert hashes[path]==sha
                else:hashes[path]=sha
                groups=modifications(path,b,info,refs.get(path,{}),a,rows)
                seg,done,overflow,glyphs=make_overlay(path,b,info,groups,mode)
                stored=[]
                for i,(o,data) in enumerate(seg):
                    rel='R3MP01_world_'+mode+'/'+path+'/'+f'{i:05}.bin';target=stage/rel
                    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
                    ET.SubElement(patch,'file',disc='/'+path,external='/riivolution/'+rel,offset=str(o),length=str(len(data)),resize='false')
                    stored.append({'offset':o,'size':len(data),'sha256':digest(data),'file':rel})
                stats[path]={'source_sha256':sha,'source_size':a['size'],'segments':stored,'modified':sorted(done),'overflow':sorted(overflow),'glyphs':glyphs,'append_bytes':sum(len(x) for o,x in seg if o>=len(b))}
                print(path,'members',len(done),'overflow',len(overflow),'patch bytes',sum(len(x) for _,x in seg),'fonts glyphs',glyphs,flush=True)
        finally:raw.unlink()
        hashes_file.write_text(json.dumps(hashes,sort_keys=True,indent=2),encoding='utf8')
    ET.indent(xml);ET.ElementTree(xml).write(stage/'R3MP01-world.xml',encoding='utf-8',xml_declaration=True)
    (stage/'manifest.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    (stage/'catalog.sha256').write_text(snapshot,encoding='ascii')
    # Remove only stale generated .bin files from this exact mode/stage path.
    live={x['file'] for d in stats.values() for x in d['segments']}
    gen=(stage/('R3MP01_world_'+mode)).resolve()
    if gen.exists():
        assert gen.is_relative_to(stage.resolve())
        for f in gen.rglob('*.bin'):
            assert f.resolve().is_relative_to(gen)
            if f.relative_to(stage).as_posix() not in live:f.unlink()
    if snapshot!=catalog_hash():print('WARNING: CSV catalog changed during build; freeze and rerun before final validation.',flush=True)
    print('staged',stage,'targets',len(stats),'patch bytes',sum(s['size'] for d in stats.values() for s in d['segments']),'overflow',sum(len(d['overflow']) for d in stats.values()),flush=True)
    return stage

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('inplace','append'),default='inplace');ap.add_argument('--sample',action='store_true')
    a=ap.parse_args();build(a.mode,('MP1/Metroid1.pak','MP2/Metroid2.pak','MP3/NoARAM.pak') if a.sample else None)
