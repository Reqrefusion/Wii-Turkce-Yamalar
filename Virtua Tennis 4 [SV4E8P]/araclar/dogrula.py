"""Independent verifier: check virtual patched disc tail, index, runtime XML2 trees and SFO glyphs."""
from format import *
import font,grafik,home,strap_native as strap,strap_dogrula
import hashlib,json,io,xml.etree.ElementTree as ET, argparse
TOK=re.compile(r'\$c(?:\[[0-9a-fA-F]+\])?|\$[nQ]|%[1-4]|<NTD>|[\r\n]')
def sha(data):return hashlib.sha256(data).hexdigest()
def main():
    import sys,motionplus_dogrula
    if "--motionplus-only" in sys.argv:
        motionplus_dogrula.verify();return
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--out',type=Path,default=GAME/'yama');a=ap.parse_args()
    mf=json.loads((a.out/'manifest.json').read_text(encoding='utf8'))
    root=ET.parse(a.out/'riivolution/SV4E8P.xml').getroot();assert root.find('id').attrib=={'game':'SV4E','developer':'8P'}
    patches=root.findall('./patch/file');assert len(patches)==6;patch=next(e.attrib for e in patches if e.get("disc")=="/resource.bin")
    motionplus_dogrula.verify(a.out,guard_tail=False)
    assert patch['disc']=='/resource.bin' and patch['resize']=='true'
    start=int(patch['offset'],0);length=int(patch['length'],0)
    tail=(a.out/'riivolution'/patch['external']).read_bytes()
    assert start==mf['tail_offset'] and length==len(tail)==mf['tail_size'] and sha(tail)==mf['tail_sha']
    assert start%0x8000==0
    lookup={};actual_csv={}
    for csvfile in sorted((GAME/'ceviri').glob('metin.csv')):
        raw=csvfile.read_bytes();actual_csv[csvfile.name]=sha(raw)
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            en,tr=r['EN'],r['TR'];assert en not in lookup
            assert (not en or tr) and (r['scope']!='original' or tr==en)
            assert TOK.findall(en)==TOK.findall(tr),(csvfile.name,r['id'],en,tr)
            lookup[en]=tr
    assert actual_csv==mf['csv_sha']
    assert mf["home_csv_sha"]=={n:sha((GAME/"ceviri"/n).read_bytes()) for n in ("home.csv","home_grafik.csv")}
    assert mf["strap_csv_sha"]==sha((GAME/"ceviri/strap.csv").read_bytes())
    old_total=new_total=0;runtime_ids=set();checked=set();strap_checked=set();strap_blocks=0
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        assert len(b)==mf['source_size'] and sha(b)==mf['source_sha']
        off,index,rec=entries(b);assert tail[:off-start]==b[start:off]
        idxoff=struct.unpack_from('>I',tail,len(tail)-4)[0];assert idxoff==mf['index_offset']
        idx=unpack(tail[idxoff-start:-4]);pos=4;newrec={}
        assert struct.unpack_from('>I',idx)[0]==len(rec)
        for _ in rec:
            o,s,z,fl=struct.unpack_from('>IIIB',idx,pos);end=idx.index(0,pos+13);name=idx[pos+13:end].decode('ascii')
            assert name not in newrec
            newrec[name]=(o,s,z,fl,pos);pos=end+1
        assert pos==len(idx) and list(newrec)==list(rec)
        new_manifest={r['path']:r for r in mf['entries']}
        for name,old in rec.items():
            new=newrec[name]
            if new==old:
                assert name not in new_manifest
                if not(name.startswith('Frontend/text/ENG/') and name.endswith('.sto')):continue
                # unchanged English table also checked for translation completeness.
                data=payload(b,old);old_data=data
            else:
                assert name in new_manifest
                assert old[3:]==new[3:] and old[1]&0x80000000==new[1]&0x80000000
                assert off<=new[0]<idxoff and new[0]+(new[1]&0x7fffffff)<=idxoff
                raw=tail[new[0]-start:new[0]-start+(new[1]&0x7fffffff)]
                if new[1]&0x80000000:assert struct.unpack_from('>I',raw)[0]==new[2]
                else:assert new[1]==new[2]
                data=unpack(raw);old_data=payload(b,old);m=new_manifest[name]
                assert sha(data)==m['sha256'] and len(data)==m['runtime_size'] and new[0]==m['new_offset']
                checked.add(name)
            if name.startswith('Frontend/text/ENG/') and name.endswith('.sto'):
                common=name.endswith('TR_COMMON.sto')
                x,y=xml2(old_data),xml2(data)
                assert len(x)==len(y)
                for q,v in zip(x,y):
                    assert q[:2]==v[:2] and q[3]==v[3] and q[2].keys()==v[2].keys()
                    for k,z in q[2].items():
                        en=z[0];tr=v[2][k][0]
                        if (q[1]=='L' or common and q[1]=='D') and k=='v':
                            assert en in lookup and tr==lookup[en]
                            runtime_ids.add(en);old_total+=1;new_total+=en!=tr
                        else:assert en==tr
            elif name.startswith('Frontend/text/ENG/') and name.endswith('.xml'):
                old_labels=re.findall(rb'<L v="([^"]*)"',old_data)
                new_labels=re.findall(rb'<L v="([^"]*)"',data)
                assert len(old_labels)==len(new_labels)
                for en,tr in zip(old_labels,new_labels):assert lookup[en.decode('utf8')]==tr.decode('utf8')
                assert re.sub(rb'<L v="[^"]*"',b'<L v=""',old_data)==re.sub(rb'<L v="[^"]*"',b'<L v=""',data)
            elif name.startswith('font/') and name.split('/')[-1] in font.ACTIVE:
                h,g,e,p=font.parse(old_data);hh,gg,ee,pp=font.parse(data)
                assert h==hh and e==ee and pp[:len(p)]==p
                from font_varliklari import verify_sfo
                assert verify_sfo(old_data,data)==len(set(gg)-set(g))
                assert all(gg[k]==v for k,v in g.items())
                assert set(gg)-set(g)=={ord(c) for c in font.PATTERN if ord(c) not in g}
                for c in font.PATTERN:
                    _,x,y,pg,w,hg,ox,oy,adv=gg[ord(c)]
                    if ord(c) not in g:assert font.decode_i4(pp[pg][64:],1<<ee).crop((x,y,x+w,y+hg)).getbbox()
            elif name in grafik.PATHS:
                assert len(data)==len(old_data) and data[:64]==old_data[:64]
                assert grafik.decode(data).getchannel("A").getbbox()
                assert lookup[grafik.PATHS[name]]!=grafik.PATHS[name]
                from font_varliklari import apply_rgb5a3
                assert apply_rgb5a3(name,old_data,lookup[grafik.PATHS[name]])==data
            elif name in ("Wii/HomeButton2/home.csv","Wii/HomeButton2/home_nosave.csv"):
                a=list(csv.reader(io.StringIO(old_data[2:].decode("utf-16be"),newline=""),delimiter="\t"));c=list(csv.reader(io.StringIO(data[2:].decode("utf-16be"),newline=""),delimiter="\t"))
                assert len(a)==len(c)==4
                rows=[r for r in csv.DictReader((GAME/"ceviri/home.csv").open(encoding="utf-8-sig",newline="")) if r["dosya"]==name]
                for x,y,z in zip(a,c,rows):assert x[:1]+x[2:]==y[:1]+y[2:] and y[1]==z["TR"] and x[1]==z["EN"]
            elif name=="Wii/HomeButton2/homeBtn_ENG.arc":
                def members(d):
                    p=struct.unpack_from(">I",d,4)[0];cnt=struct.unpack_from(">I",d,p+8)[0];pool=p+12*cnt;out={}
                    for i in range(1,cnt):
                        t,o,n=struct.unpack_from(">III",d,p+i*12)
                        if not t>>24:
                            st=pool+(t&0xffffff);fn=d[st:d.index(0,st)].decode("ascii");out[fn]=d[o:o+n]
                    return out
                x,y=members(old_data),members(data);assert x.keys()==y.keys()
                labels={r["dosya"]:r["TR"] for r in csv.DictReader((GAME/"ceviri/home_grafik.csv").open(encoding="utf-8-sig"))}
                for fn,raw in x.items():
                    if fn in labels:
                        from font_varliklari import apply_home_label
                        assert raw[:64]==y[fn][:64] and home.decode(y[fn]).getbbox() and raw!=y[fn] and apply_home_label(raw,labels[fn])==y[fn]
                    elif raw[:4]==b"RFNT":
                        from font_varliklari import rfnt_verify
                        assert rfnt_verify(raw,y[fn],"HOME")==4
                        orig,_=home.cmap_correct(raw);newmap,_=home.cmap_correct(y[fn]);assert all(newmap[k]==v for k,v in orig.items()) and all(ord(c) in newmap for c in "öğış")
                    else:assert raw==y[fn]
            elif name in strap.PATHS:
                assert new!=old;strap_blocks+=strap_dogrula.verify(name,old_data,data);strap_checked.add(name)
            elif new!=old:raise AssertionError(name)
        assert checked==new_manifest.keys()
        assert strap_checked==set(strap.PATHS);print('STRAP SUMMARY HATA 0',len(strap_checked),'records / 8 physical textures /',strap_blocks,'changed CMPR blocks')
        assert runtime_ids==lookup.keys(),(len(runtime_ids),len(lookup))
    print('Runtime kayıt',old_total,'Türkçeleştirilen',new_total,'tekil',len(runtime_ids),'yama girdisi',len(checked),'HATA 0')
if __name__=='__main__':main()
