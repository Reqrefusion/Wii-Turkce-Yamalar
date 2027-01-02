"""Independently verify sparse Riivolution reconstruction and all native XTB/font rows."""
import csv,hashlib,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path
from london_codec import cpk,read,xtb,u8
from metin_parcala import GAME,SOURCE,load,tokens
sys.path.insert(0,str(GAME.parent/'araclar'))
import brfnt_tr as BT
import home
import surfride_ci8 as surf
import kayis
from surfride_dogrula import verify as verify_surf
ID='SIIP8P'
class Patched:
    def __init__(self,source,parts):
        self.f=source;self.parts=parts;self.pos=0;self.f.seek(0,2)
        self.size=max(self.f.tell(),*(p+len(d) for p,d in parts))
    def seek(self,p,whence=0):self.pos=p if whence==0 else self.pos+p if whence==1 else self.size+p
    def tell(self):return self.pos
    def read(self,n):
        n=min(n,self.size-self.pos);l=self.pos;r=l+n
        self.f.seek(l);out=bytearray(self.f.read(n));out+=bytes(n-len(out))
        for a,b in self.parts:
            x=max(l,a);y=min(r,a+len(b))
            if x<y:out[x-l:y-l]=b[x-a:y-a]
        self.pos=r;return bytes(out)
def main(root=None,tr_override=None):
    root=GAME/'yama'/'riivolution' if root is None else root;tree=ET.parse(root/(ID+'.xml'))
    assert tree.getroot().tag=='wiidisc' and tree.find('id').attrib=={'game':'SIIP','developer':'8P'}
    parts=[]
    for p in tree.findall('./patch/file'):
        assert p.get('disc')=='/William.cpk'
        o=int(p.get('offset'),0);q=(root/p.get('external')).resolve();assert q.is_relative_to((root/ID).resolve())
        b=q.read_bytes();assert int(p.get('length'),0)==len(b) and o%4==0
        parts.append((o,b,p.get('resize')))
    assert len(parts)==2 and parts[0][0]==0 and parts[0][2]=='false' and parts[1][2]=='true'
    if tr_override is not None:tr=tr_override
    else:
        rows=[]
        for p in [GAME/'ceviri/metin.csv']:
            with p.open(encoding='utf-8-sig',newline='') as f:rows+=list(csv.DictReader(f))
        orig=load();assert len(orig)==len(rows)
        tr={}
        for i,(source,row) in enumerate(zip(orig,rows)):
            en=row['EN'];val=row['TR'];assert int(row['id'])==i
            assert all(str(v)==row[k] for k,v in source.items() if k!='TR')
            assert val or not en
            assert tokens(en)==tokens(val)
            assert source['scope']!='original' or val==en
            tr[en]=val
    with SOURCE.open('rb') as f:
        h,rs=cpk(f);f.seek(0,2);size=f.tell()
        assert len(parts[0][1])==h['ContentOffset'] and parts[1][0]>=size
        overlay=Patched(f,[(o,b) for o,b,_ in parts]);nh,nrs=cpk(overlay)
        assert len(rs)==len(nrs) and h['ContentOffset']==nh['ContentOffset']
        assert {k:v for k,v in h.items() if k not in ('ContentSize','EnabledPackedSize','EnabledDataSize')}=={k:v for k,v in nh.items() if k not in ('ContentSize','EnabledPackedSize','EnabledDataSize')}
        physical=changed=fontcount=targets=relocated=dp=de=0;seen=set();ranges=[]
        graphics=surf.table(); graphics_seen=set(); graphic_labels=pixels=0
        for a,b in zip(rs,nrs):
            editable=a['DirName']=='Text/English' and a['FileName'].endswith('.xtb')
            font=a['DirName']=='Font' and a['FileName']=='font.brfnt'
            ishome=a['DirName']=='hbm' and a['FileName'] in ('home.csv','homeBtn_ENG.arc')
            k=a['DirName']+'/'+a['FileName'];isgraphics=k in graphics;isstrap=k in kayis.ARSIVLER
            if not (editable or font or ishome or isgraphics or isstrap):
                assert a==b # original data ranges outside both overlays unchanged
                assert a['offset']>=len(parts[0][1]) and a['offset']+a['FileSize']<=size
                continue
            targets+=1
            assert {k:v for k,v in a.items() if k not in ('offset','FileOffset','FileSize','ExtractSize')}=={k:v for k,v in b.items() if k not in ('offset','FileOffset','FileSize','ExtractSize')}
            old,new=read(f,a),read(overlay,b)
            if b!=a:
                assert b['offset']>=parts[1][0] and b['offset']+b['FileSize']<=overlay.size
                assert b['FileSize']==b['ExtractSize'];relocated+=1;ranges.append((b['offset'],b['offset']+b['FileSize']))
            dp+=b['FileSize']-a['FileSize'];de+=b['ExtractSize']-a['ExtractSize']
            if isstrap:
                assert new==kayis.uygula(k,old) and new!=old
                continue
            if editable:
                rr,nn=xtb(old),xtb(new);assert len(rr)==len(nn)
                # Compare all native non-string bytes by retaining the original spans
                # (styles, group/key metadata and trailing bytes).
                def skeleton(d,rows):
                    out=bytearray();last=0
                    for *_,at,end in rows:out+=d[last:at];last=end
                    return bytes(out)+d[last:]
                assert skeleton(old,rr)==skeleton(new,nn)
                for x,y in zip(rr,nn):
                    assert x[:4]==y[:4] and tr[x[4]]==y[4] and tokens(x[4])==tokens(y[4])
                    physical+=1;changed+=x[4]!=y[4];seen.add(x[4])
            elif isgraphics:
                labels1,pixels1=verify_surf(old,new,graphics[k]);graphics_seen.add(k);graphic_labels+=labels1;pixels+=pixels1
            elif ishome:
                if a['FileName']=='home.csv':
                    oo,nn=home.rows(old),home.rows(new)
                    expected=list(csv.DictReader((GAME/'ceviri'/'home.csv').open(encoding='utf-8-sig',newline='')))
                    assert len(oo)==len(nn)==len(expected)==4
                    for x,y,r in zip(oo,nn,expected):
                        assert x[1]==r['EN'] and y[1]==r['TR'] and x[:1]+x[2:]==y[:1]+y[2:]
                else:
                    aa={x:old[o:o+n] for x,o,n,_ in u8(old)};bb={x:new[o:o+n] for x,o,n,_ in u8(new)}
                    assert aa.keys()==bb.keys()
                    labels={r['dosya']:r['TR'] for r in csv.DictReader((GAME/'ceviri'/'home_grafik.csv').open(encoding='utf-8-sig'))};seenlabels=set()
                    for x,v in aa.items():
                        name=Path(x).name;w=bb[x]
                        if name in labels:
                            assert v!=w and home.decode(w).getbbox();seenlabels.add(name)
                            import os
                            if os.environ.get("SIIP8P_FONT_MODE")!="generated":
                                from font_home_work import label_mask
                                assert home.decode(w).tobytes()==label_mask(v,labels[name]).tobytes()
                        elif v[:4]==b'RFNT':
                            oldc,_=home.cmap_correct(v);newc,_=home.cmap_correct(w)
                            import os
                            if os.environ.get("SIIP8P_FONT_MODE")!="generated":
                                from font_home_work import validate
                                validate(v,w,"home")
                            assert all(newc[k]==gid for k,gid in oldc.items())
                            of,nf=BT.Font(v),BT.Font(w)
                            assert all(of.matris(gid)==nf.matris(gid) and of.metrik(gid)==nf.metrik(gid) for gid in set(oldc.values()))
                            needed=set(''.join(r['TR'] for r in csv.DictReader((GAME/'ceviri'/'home.csv').open(encoding='utf-8-sig',newline=''))))-set('\r\n')
                            assert set(map(chr,newc))>=needed
                        else:assert v==w
                    assert seenlabels==labels.keys()
            else:
                of,nf=BT.Font(old),BT.Font(new)
                import os
                if os.environ.get("SIIP8P_FONT_MODE")!="generated":
                    from font_home_work import validate
                    validate(old,new,"game")
                assert all(nf.cmap[k]==v and nf.metrik(v)==of.metrik(v) for k,v in of.cmap.items())
                # Original pixel planes should remain identical for every existing glyph.
                for gid in set(of.cmap.values()):
                    assert of.matris(gid)==nf.matris(gid),(gid,'original pixels')
                for c in 'ÇĞİÖŞÜçğıöşü':
                    gid=nf.cmap[ord(c)];assert any(max(row) for row in nf.matris(gid))
                    fontcount+=1
        assert graphics_seen==set(graphics) and graphic_labels==sum(len(rows) for members in graphics.values() for rows in members.values())
        ranges.sort();assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
        assert seen==set(tr) and nh['EnabledPackedSize']==h['EnabledPackedSize']+dp and nh['EnabledDataSize']==h['EnabledDataSize']+de
        assert nh['ContentSize']==overlay.size-h['ContentOffset']
        print(f'HATA 0; {len(rs)} CPK rows, {len(seen)} distinct, {physical} physical, {changed} changed, {targets} targets, {relocated} relocated, {fontcount} glyphs, {graphic_labels} SurfRide labels / {pixels} changed CI8 indices / {len(graphics_seen)} archives, {sum(len(d) for _,d,_ in parts)} bytes')
if __name__=='__main__':main()
