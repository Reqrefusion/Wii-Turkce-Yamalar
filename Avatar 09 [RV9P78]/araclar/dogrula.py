"""Independently reconstruct each sparse patch and validate native resources."""
import csv,xml.etree.ElementTree as ET,re,sys
from avatar_codec import *
from metin_parcala import extract,tokens
from font_native import FONT_NAMES,validate_font,parse,crop,decode,alpha
import home
from collections import defaultdict
ID='RV9P78'
def main():
    from flying_font_dogrula import validate_flying
    validate_flying()
    if '--flying-font-only' in sys.argv:return
    from strap_dogrula import validate
    recovered=validate()
    if '--strap-only' in sys.argv:return
    root=GAME/'yama/riivolution';tree=ET.parse(root/(ID+'.xml'));assert tree.find('id').attrib==dict(game='RV9P',developer='78')
    patches=defaultdict(list);size=0
    for x in tree.findall('./patch/file'):
        path=x.get('disc');assert path.startswith('/') and not path.startswith('/files/')
        source=SOURCE/path[1:];assert source.is_file()
        external=(root/x.get('external')).resolve();assert external.is_relative_to((root/ID).resolve())
        b=external.read_bytes();size+=len(b)
        o=int(x.get('offset'),0) if x.get('offset') else None
        assert o is None or (o%4==0 and len(b)==int(x.get('length'),0))
        patches[path].append((o,b,x.get('resize')))
    patches.pop('/Data/boot.pak')
    patches.update(recovered)
    src=extract();rows=[]
    for p in ((GAME/'ceviri')/'metin.csv',):
        rows+=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    tr={};assert len(src)==len(rows)
    for i,(a,b) in enumerate(zip(src,rows)):
        assert int(b['id'])==i and all(str(v)==b[k] for k,v in a.items() if k!='TR')
        en,val=b['EN'],b['TR'];assert val or not en
        assert tokens(en)==tokens(val) and (a['scope']!='original' or en==val)
        tr[en]=val
    subtitles=defaultdict(list)
    for r in csv.DictReader((GAME/'ceviri/altyazi.csv').open(encoding='utf-8-sig',newline='')):subtitles[r['dosya']].append(r)
    physical=changed=fontcopies=subcount=subtitlechanged=total_members=relocated=0;seen=set()
    expected={'/Data/'+p.name for p in (SOURCE/'Data').glob('*_en_*.pak')}|{'/Homebutton2/'+n for n in ('home.csv','home_nosave.csv','homeBtn_ENG.arc')}
    assert set(patches)==expected
    for path,parts in patches.items():
        old=(SOURCE/path[1:]).read_bytes()
        if path.startswith('/Data/'):
            assert len(parts)==2 and parts[0][0]==0 and parts[0][2]=='false' and parts[1][0]==len(old) and parts[1][2]=='true'
            rr=pak(old);assert len(parts[0][1])==min(x[2] for x in rr)
            new=parts[0][1]+old[len(parts[0][1]):]+parts[1][1];nr=pak(new)
            assert len(rr)==len(nr);total_members+=len(rr);ranges=[]
            header=bytearray(parts[0][1])
            for a,b in zip(rr,nr):
                name,at,off,raw,c,codec=a;assert name==b[0] and at==b[1] and codec==b[5]
                editable=name.endswith(('.str','.sub')) or name in FONT_NAMES
                if not editable:
                    assert a==b and old[off:off+c]==new[off:off+c];continue
                if a!=b:
                    assert b[2]>=len(old) and b[2]+b[4]<=len(new) and b[2]%2048==0
                    ranges.append((b[2],b[2]+b[4]));relocated+=1
                    header[at:at+12]=old[at:at+12]
                aa,bb=data(old,a),data(new,b)
                if name.endswith('.str'):
                    x,xa,xe=strtab(aa);y,ya,ye=strtab(bb);assert len(x)==len(y) and aa[xe:]==bb[ye:] and xa==ya
                    assert aa[:12]==bb[:12]
                    for r,t in zip(x,y):
                        assert r[0]==t[0] and r[2]==t[2] and tokens(r[3])==tokens(t[3]) and tr[r[3]]==t[3]
                        physical+=1;changed+=r[3]!=t[3];seen.add(r[3])
                elif name.endswith('.sub'):
                    xx=aa.decode('utf8').splitlines(keepends=True);yy=bb.decode('utf8').splitlines(keepends=True)
                    assert len(xx)==len(yy)==len(subtitles[name])
                    for j,(x,y,r) in enumerate(zip(xx,yy,subtitles[name])):
                        assert x.endswith('\r\n') and y.endswith('\r\n')
                        a0,a1,en=x[:-2].split(' ',2);b0,b1,val=y[:-2].split(' ',2)
                        assert (a0,a1)==(b0,b1)==(r['baslangic'],r['sure']) and en==r['EN'] and val==r['TR'] and int(r['id'])==j
                        assert not re.fullmatch(r'\d+-\d+',en) or en==val
                        subcount+=1;subtitlechanged+=en!=val
                else:
                    assert validate_font(aa,bb)==12
                    fa,fb=parse(aa),parse(bb)
                    # Every prior glyph record native bytes and all original atlas
                    # pixel data are preserved, including both pages.
                    assert fa['atlas0']==fb['atlas0']
                    assert aa[fa['i']:fa['e']]==bb[fb['i']:fb['i']+44*fa['n']]
                    fontcopies+=1
            assert bytes(header)==old[:len(header)]
            ranges.sort();assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
        else:
            assert len(parts)==1 and parts[0][0] is None
            new=parts[0][1];name=Path(path).name
            if name.endswith('.csv'):
                oo,nn=home.rows(old),home.rows(new);rr=[r for r in csv.DictReader((GAME/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')) if r['dosya']==name]
                assert len(oo)==len(nn)==len(rr)==4
                for x,y,r in zip(oo,nn,rr):assert tuple(x)==tuple(r[k] for k in home.COLS) and y[1]==r['TR'] and x[:1]+x[2:]==y[:1]+y[2:]
            else:
                def u8(d):
                    root=home.u32(d,4);cnt=home.u32(d,root+8);names=root+12*cnt;out={}
                    for i in range(1,cnt):
                        t,o,n=s.unpack_from('>III',d,root+i*12)
                        if t>>24:continue
                        p=names+(t&0xffffff);nm=d[p:d.index(0,p)].decode();assert nm not in out
                        out[nm]=d[o:o+n]
                    return out
                aa,bb=u8(old),u8(new);assert aa.keys()==bb.keys()
                labels={r['dosya']:r['TR'] for r in csv.DictReader((GAME/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))};got=set()
                for x,v in aa.items():
                    w=bb[x]
                    if x in labels:assert v!=w and home.decode(w).getbbox();got.add(x)
                    elif v.startswith(b'RFNT'):
                        oldc,_=home.cmap_correct(v);newc,_=home.cmap_correct(w);assert all(newc[k]==gid for k,gid in oldc.items())
                        of,nf=home.gfx.Font(v),home.gfx.Font(w);assert all(of.matris(gid)==nf.matris(gid) and of.metrik(gid)==nf.metrik(gid) for gid in set(oldc.values()))
                        needed=set(''.join(r['TR'] for r in csv.DictReader((GAME/'ceviri/home.csv').open(encoding='utf-8-sig',newline=''))))-set('\r\n')
                        assert needed<=set(map(chr,newc))
                    else:assert v==w
                assert got==labels.keys()
    assert seen==set(tr)
    print(f'HATA 0; {len(seen)} tekil/{physical} fiziksel/{changed} değişen STR; {subcount} altyazı/{subtitlechanged} değişen; {fontcopies} font kopyası × 12 Türkçe glif; {total_members} PAK üyesi/{relocated} taşınan; 8 HOME uyarı + 14 görsel etiket; {len(tree.findall("./patch/file"))} parça/{size} bayt')
if __name__=='__main__':main()
