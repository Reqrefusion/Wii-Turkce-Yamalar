"""Independent source-vs-overlaid native CPK validation; no full image is generated."""
import csv,io,re,sys,hashlib,xml.etree.ElementTree as ET
from pathlib import Path
from colours_codec import cpk,read,u8,xtb,layla
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SNCP8P\source\files\sonic2010_0.cpk')
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as BT
import riivolution_xml as RX
import sonic_ui_verify as UIV
class Overlay:
    def __init__(self,old,patches):
        self.old=old;self.patches=patches;self.pos=0;old.seek(0,2);self.size=max(old.tell(),max(a+len(d) for a,d in patches))
    def seek(self,pos,whence=0):
        self.pos=pos if whence==0 else self.pos+pos if whence==1 else self.size+pos
        return self.pos
    def tell(self):return self.pos
    def read(self,n):
        n=max(0,min(n,self.size-self.pos));start=self.pos;end=start+n
        self.old.seek(start);v=bytearray(self.old.read(n));v+=bytes(n-len(v))
        for a,d in self.patches:
            lo=max(start,a);hi=min(end,a+len(d))
            if lo<hi:v[lo-start:hi-start]=d[lo-a:hi-a]
        self.pos=end;return bytes(v)
def check():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution');folder=ap.parse_args().hedef;tree=ET.parse(folder/'SNCP8P.xml')
    assert tree.getroot().find('id').attrib=={'game':'SNCP','developer':'8P'}
    from generated_parts import verify_files,inventory,manifest
    current=inventory(folder);verify_files(folder,current)
    if manifest(folder).is_file():
        import json
        assert json.loads(manifest(folder).read_text('utf-8'))==current
    patches=[]
    for p in tree.findall('.//file'):
        assert p.get('disc')==RX.disk_envanteri('SNCP8P')['/sonic2010_0.cpk']== '/sonic2010_0.cpk'
        file=(folder/p.get('external')).resolve();assert file.is_relative_to(folder.resolve())
        d=file.read_bytes();a=int(p.get('offset'),0);assert len(d)==int(p.get('length'),0) and a%4==0
        patches.append((a,d))
    assert len(patches)==len(set(a for a,d in patches))
    patches.sort();assert all(a+len(d)<=b for (a,d),(b,_) in zip(patches,patches[1:]))
    ui=UIV.rows(ROOT);ui_count=ui_arcs=0
    translations={};canonical={}
    for p in sorted((ROOT/'ceviri').glob('metin.csv')):
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            assert r['EN'] not in translations and r['TR'];translations[r['EN']]=r['TR'];canonical[r['ID']]=r
    with (ROOT/'ceviri/hint_stg_x.csv').open(encoding='utf-8-sig',newline='') as f:
        vr=list(csv.DictReader(f))
    variant={(r['GROUP'],int(r['INDEX']),r['KEY']):r for r in vr};assert len(vr)==len(variant)==170
    x_copies=x_physical=x_changed=0
    with SOURCE.open('rb') as f:
        h,old=cpk(f);f.seek(0,2);size=f.tell();ov=Overlay(f,patches);h2,new=cpk(ov)
        assert len(old)==len(new)==3180
        assert h2['TocOffset']==h['TocOffset'] and h2['GtocOffset']==h['GtocOffset'] and h2['ContentOffset']==h['ContentOffset']
        # Check every byte of group linkage table and entire index other than changed fields.
        f.seek(0);source_meta=f.read(h['ContentOffset']);ov.seek(0);changed_meta=ov.read(h['ContentOffset'])
        expected=bytearray(source_meta)
        for k in ('ContentSize','EnabledPackedSize','EnabledDataSize'):
            a,t=h['_offsets'][k];expected[a:a+8]=changed_meta[a:a+8]
        used=set();physical=modified=arc_count=font_count=0;deltaP=deltaE=0
        for a,b in zip(old,new):
            assert a['FileName']==b['FileName'] and a['ID']==b['ID'] and a['DirName']==b['DirName']
            target=bool(re.fullmatch(r'ev\d+_seq\.arc|warning\.arc|hint_stg_[ex]\.arc|font\.brfnt|strap_e\.arc',a['FileName'])) or a['FileName'] in ui
            if not target:
                assert a==b
                for o,d in patches:assert o+len(d)<=a['offset'] or o>=a['offset']+a['FileSize'],a['FileName']
                continue
            for k in ('FileSize','ExtractSize','FileOffset'):
                off,t=a['_offsets'][k];n=8 if t==6 else 4;expected[off:off+n]=changed_meta[off:off+n]
            deltaP+=b['FileSize']-a['FileSize'];deltaE+=b['ExtractSize']-a['ExtractSize']
            first=read(f,a);second=read(ov,b)
            if a['FileName']=='strap_e.arc':
                import kayis;assert second==kayis.uygula(first)!=first;continue
            if a['FileName'] in ui:
                ui_count+=UIV.check(first,second,a['FileName'],ui);ui_arcs+=1;continue
            if a['FileName']=='font.brfnt':
                orig=BT.Font(first);fin=BT.Font(second);font_count+=1
                assert all(fin.cmap[k]==v for k,v in orig.cmap.items())
                for c in 'ÇçĞğİıÖöŞşÜü':
                    gid=fin.cmap[ord(c)];mat=fin.matris(gid);assert any(any(x) for x in mat),c
                    if ord(c) not in orig.cmap:assert gid not in orig.cmap.values()
                continue
            m1=u8(first);m2=u8(second);assert [r[0] for r in m1]==[r[0] for r in m2]
            arc_count+=1
            for (n,o,l,_),(_,o2,l2,_) in zip(m1,m2):
                d1,d2=first[o:o+l],second[o2:o2+l2]
                if not (n.endswith('_e.xtb') or n=='/arc/hint_stg.xtb'):
                    assert d1==d2,(a['FileName'],n);continue
                v1,v2=xtb(d1),xtb(d2);assert len(v1)==len(v2)
                assert d1[:v1[0][5]]==d2[:v2[0][5]],a['FileName']
                is_x=a['FileName']=='hint_stg_x.arc';is_e=a['FileName']=='hint_stg_e.arc'
                if is_x:
                    assert n=='/arc/hint_stg.xtb' and len(v1)==len(variant);x_copies+=1
                seen_x=set()
                for rr,ss in zip(v1,v2):
                    assert rr[:4]==ss[:4]
                    en=rr[4];tr=ss[4]
                    if is_x:
                        k=rr[:3];r=variant[k];c=canonical[r['CANONICAL_ID']]
                        assert k not in seen_x;seen_x.add(k)
                        assert rr[3]==r['STYLE'] and en==r['EN_X'] and c['EN']==r['EN_BASE'] and tr==c['TR']
                        assert hashlib.sha256(d1).hexdigest()==r['X_BANK_SHA256'] and rr[5]==int(r['X_RECORD_OFFSET']) and hashlib.sha256(d1[rr[5]:rr[6]]).hexdigest()==r['X_RECORD_SHA256']
                        assert bool(en)==bool(tr) and en
                        x_physical+=1;x_changed+=tr!=en
                    else:
                        if is_e:
                            k=rr[:3];r=variant[k];assert k not in seen_x;seen_x.add(k)
                            assert rr[3]==r['STYLE'] and en==r['EN_BASE'] and hashlib.sha256(d1).hexdigest()==r['E_BANK_SHA256'] and rr[5]==int(r['E_RECORD_OFFSET']) and hashlib.sha256(d1[rr[5]:rr[6]]).hexdigest()==r['E_RECORD_SHA256']
                        assert tr==translations.get(en,en),(a['FileName'],rr[:4])
                        if en:used.add(en)
                    assert re.findall(r'[\r\n]',tr)==re.findall(r'[\r\n]',en)
                    assert re.findall(r'@@c#[0-9A-Fa-f]+\||@@',tr)==re.findall(r'@@c#[0-9A-Fa-f]+\||@@',en)
                    physical+=1;modified+=tr!=en
                if is_x or is_e:assert seen_x==set(variant)
        assert (x_copies,x_physical)==(28,4760) and x_changed==28*sum(canonical[r["CANONICAL_ID"]]["TR"]!=r["EN_X"] for r in vr)
        assert expected==changed_meta,'unexpected index/group metadata modification'
        assert used==set(translations)
        assert h2['EnabledPackedSize']-h['EnabledPackedSize']==deltaP and h2['EnabledDataSize']-h['EnabledDataSize']==deltaE
        assert font_count==1
        for r in new:assert r['offset']+r['FileSize']<=ov.size
        # Target blobs never overlap each other, including appended payload.
        ordered=sorted(new,key=lambda r:r['offset'])
        assert all(a['offset']+a['FileSize']<=b['offset'] for a,b in zip(ordered,ordered[1:]))
        print('HATA 0','distinct',len(used),'physical',physical,'changed',modified,'x_copies',x_copies,'x_physical',x_physical,'x_changed',x_changed,'arc',arc_count,'font',font_count,'ui_labels',ui_count,'ui_arcs',ui_arcs,'patches',len(patches),'bytes',sum(len(d) for _,d in patches))
if __name__=='__main__':check()
