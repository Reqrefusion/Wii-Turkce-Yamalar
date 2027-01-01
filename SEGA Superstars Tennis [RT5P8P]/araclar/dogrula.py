"""Validate sparse PAC overlay and every English runtime text/font independently of the producer."""
from format import *
import home_native_dogrula as homecheck
import native_extra_dogrula as extrac
import scene_ui_dogrula as scenecheck
import font,hashlib,io,json,argparse,xml.etree.ElementTree as ET
TOK=re.compile(r'\{[^}]+\}|%[a-zA-Z][a-zA-Z0-9]*|[\r\n¶\xa0\ue000-\uf8ff]|<[A-Z]>')
def sha(x):return hashlib.sha256(x).hexdigest()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--out',type=Path,default=GAME/'yama')
    a=ap.parse_args();mf=json.loads((a.out/'manifest.json').read_text(encoding='utf8'))
    xml=ET.parse(a.out/'riivolution/RT5P8P.xml').getroot()
    assert xml.find('id').attrib=={'game':'RT5P','developer':'8P'}
    patches=xml.findall('./patch/file');assert len(patches)==2
    idx,tail=[(a.out/'riivolution'/p.attrib['external']).read_bytes() for p in patches]
    assert all(p.attrib['disc']=='/RESOURCE.PAC' for p in patches)
    assert patches[0].attrib['resize']=='false' and patches[1].attrib['resize']=='true'
    assert int(patches[0].attrib['offset'],0)==0 and int(patches[0].attrib['length'],0)==len(idx)
    start=int(patches[1].attrib['offset'],0)
    assert start==mf['tail_offset'] and start%2048==0 and len(tail)==mf['tail_size']==int(patches[1].attrib['length'],0)
    assert sha(idx)==mf['index_sha'] and sha(tail)==mf['tail_sha']
    tmap={};hashes={};counts={}
    for f in [GAME/'ceviri/metin.csv']:
        raw=f.read_bytes();hashes[f.name]=sha(raw)
        for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            en,tr=row['EN'],row['TR'];assert en not in tmap
            assert (not en or tr) and (row['scope']!='original' or tr==en)
            assert TOK.findall(en)==TOK.findall(tr),(f.name,row['id'])
            tmap[en]=tr;counts[en]=int(row['adet'])
    assert hashes==mf['csv_sha']
    assert sha((GAME/'ceviri/native_warning.csv').read_bytes())==mf['native_warning_csv_sha']
    assert sha((GAME/'ceviri/scene_ui.csv').read_bytes())==mf['scene_ui_csv_sha']
    assert {n:sha((GAME/'ceviri'/n).read_bytes()) for n in ('home.csv','home_labels.csv')}==mf['home_csv_sha']
    manifest={int(r['hash'],16):r for r in mf['entries']}
    native_counts=collections.Counter();runtime=changed=addedglyphs=0;seen=set();tseen=set();homecounts=[0]*5;homeseen=set();warnseen=set();wc=collections.Counter();physical=collections.Counter();extra_seen=False;scene_seen=set();scene_count=0
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        assert len(b)==mf['source_size'] and sha(b)==mf['source_sha']
        head,old=entries(b);assert head==len(idx) and idx[:16]==b[:16]
        assert idx[16+len(old)*16:]==b[16+len(old)*16:head]
        assert tail[:len(b)-start]==b[start:]
        virtual_end=start+len(tail);last_new=len(b)
        for h,(o,s,z,i) in old.items():
            nh,no,ns,nz=struct.unpack_from('>4I',idx,i);assert nh==h and ns==nz
            if h not in manifest:
                assert (no,ns,nz)==(o,s,z)
                if h not in TARGETS and h not in FONT_ONLY and h!=extrac.EXTRA_TEXT and h not in extrac.WARN_IDS and h not in scenecheck.IDS:continue
                data=b[o:o+s]
            else:
                m=manifest[h]
                assert (no,ns)==(m['new_offset'],m['size']) and no>=len(b) and no%2048==0 and no+ns<=virtual_end
                data=tail[no-start:no-start+ns];assert sha(data)==m['sha256']
                seen.add(h)
            if h in homecheck.HOME_IDS:
                assert h in manifest and manifest[h].get('home') and h not in TARGETS|FONT_ONLY
                homecounts=[a+b for a,b in zip(homecounts,homecheck.verify(h,b[o:o+s],data,GAME))];homeseen.add(h)
            elif h in scenecheck.IDS:
                assert h in manifest and manifest[h].get('scene_ui')
                scene_count+=scenecheck.verify(h,b[o:o+s],data);scene_seen.add(h)
            elif h in extrac.WARN_IDS:
                assert h in manifest and manifest[h].get('warning')
                fmt,n,regions=extrac.verify(h,b[o:o+s],data)
                warnseen.add(h);wc[fmt]+=n;physical['regions']+=regions
                canonical=extrac.WARN_CANON[h]
                if h!=canonical:
                    co,cs,*_=old[canonical];assert b[co:co+cs]==b[o:o+s]
                    mm=manifest[canonical];assert tail[mm['new_offset']-start:mm['new_offset']-start+mm['size']]==data
            elif h in TARGETS or h in FONT_ONLY or h==extrac.EXTRA_TEXT:
                oc=list(chunks(b[o:o+s]));nc=list(chunks(data))
                assert [m for m,p,d in oc]==[m for m,p,d in nc]
                od={m:d for m,p,d in oc};nd={m:d for m,p,d in nc}
                if h in TARGETS or h==extrac.EXTRA_TEXT:
                    if h==extrac.EXTRA_TEXT:
                        assert h in manifest and manifest[h].get('extra_text')
                        co,cs,*_=old[0x7544ca86]
                        assert od[b'TEXT']==next(d for m,p,d in chunks(b[co:co+cs]) if m==b'TEXT')
                        extra_seen=True
                    x,y=texts(od[b'TEXT']),texts(nd[b'TEXT'])
                    assert len(x)==len(y)
                    for (k,en,ptr),(kk,tr,ptr2) in zip(x,y):
                        assert k==kk and tr==tmap[en],(h,k,en,tr)
                        runtime+=1;changed+=en!=tr;tseen.add(en);native_counts[en]+=1
                else:assert od[b'TEXT']==nd[b'TEXT']
                if b'FONT' in od:
                    tex0,tex1=font.parse_tex(od[b'PTEX']),font.parse_tex(nd[b'PTEX'])
                    for k,(r,raw) in tex0.items():
                        rr,rrraw=tex1[k]
                        assert r[:6]+r[7:]==rr[:6]+rr[7:] and raw==rrraw,(h,k)
                    from native_varliklari import verify_game_fonts
                    native_asset_count=verify_game_fonts(h,od[b'PTEX'],nd[b'PTEX'],od[b'FONT'],nd[b'FONT'])
                    before_asset_glyphs=addedglyphs
                    fonts0,fonts1=font.parse_font(od[b'FONT']),font.parse_font(nd[b'FONT'])
                    assert fonts0.keys()==fonts1.keys()
                    new_pages=set(tex1)-set(tex0)
                    rendered={}
                    for k,(r,rows) in fonts0.items():
                        rr,newrows=fonts1[k];assert r[0]==rr[0] and r[2]==rr[2] and r[5:]==rr[5:]
                        oldcodes={g[1] for g in rows};newcodes={g[1] for g in newrows}
                        assert [g for g in newrows if g[1] in oldcodes]==rows,(h,k)
                        if newcodes!=oldcodes:
                            assert set(map(ord,font.TURKISH))<=newcodes,(h,k)
                        for g in newrows:
                            if g[1] in oldcodes:continue
                            assert g[0] in new_pages and g[4] and g[5]
                            tr,raw=tex1[g[0]];assert g[2]+g[4]<=tr[4] and g[3]+g[5]<=tr[5]
                            if g[0] not in rendered:rendered[g[0]]=font.decode_atlas(tr,raw)
                            im=rendered[g[0]].crop((g[2],g[3],g[2]+g[4],g[3]+g[5]))
                            assert im.getchannel('A').getbbox(),(h,k,g[1])
                            addedglyphs+=1
                    assert addedglyphs-before_asset_glyphs==native_asset_count
                for mag in od.keys()-{b'PTEX',b'FONT',b'TEXT'}:assert od[mag]==nd[mag]
        for m in sorted(manifest.values(),key=lambda x:x['new_offset']):
            no=m['new_offset'];assert no>=last_new and not any(tail[last_new-start:no-start]);last_new=no+m['size']
        assert not any(tail[last_new-start:])
        from native_varliklari import verify_provenance
        print("Source donor proofs",verify_provenance(b,old),"HATA 0")
    assert seen==manifest.keys() and tseen==tmap.keys()
    assert native_counts==collections.Counter(counts)
    assert warnseen==extrac.WARN_IDS and physical['regions']==24 and extra_seen
    assert scene_seen==scenecheck.IDS and scene_count==3
    print('Native scene UI 2 entries / 3 labels: source texture metadata and other chunks unchanged')
    print('Native warning 6 entries / 12 textures / 24 regions, RGBA8 pixels',wc[3],'CMPR 4x4 blocks',wc[0])

    assert (runtime,changed,addedglyphs)==(mf['runtime'],mf['changed'],mf['glyphs'])
    assert homeseen==homecheck.HOME_IDS and homecounts==[16,29,8,26,172]
    print('HOME prompts, labels, icons preserved, glyphs, other archive members:',homecounts)
    print('runtime',runtime,'changed',changed,'unique',len(tseen),'glyphs',addedglyphs,'entries',len(seen),'HATA 0')
if __name__=='__main__':main()
