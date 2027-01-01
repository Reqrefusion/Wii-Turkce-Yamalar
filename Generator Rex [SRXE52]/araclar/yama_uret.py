# Compact Data.dat append + Data.pak index patch, native GFX fonts and HOME.
from pathlib import Path
import csv,hashlib,json,struct,collections,re,os,tempfile
from xml.etree.ElementTree import Element,SubElement,indent,tostring
from format import GAME,SOURCE,index,asset,loc,locpack,packstream
from gfxfont import Fonts,TR
import home
import strap
ID='SRXE52';ROOT=GAME/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():
    lookup={};rows=[]
    for p in [GAME/'ceviri/metin.csv']:
        for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
            assert int(r['id'])==len(rows) and r['EN'] not in lookup
            assert r['TR'] or not r['EN'] and r['scope']=='original'
            assert r['scope']!='original' or r['EN']==r['TR']
            lookup[r['EN']]=r['TR'];rows.append(r)
    assert len(rows)==1672 and sum(int(r['adet']) for r in rows)==4792
    return lookup,rows
def assetpack(d,row,binnew):
    name,typ,o,flag,h,c,s,at=row;raw,end=asset(d,row)
    assert len(raw)==2
    # XML stream stays byte-for-byte original. Only binary sizes and binary stream change.
    pre=bytearray(d[o:o+h+4+c]);packed=packstream(binnew)
    struct.pack_into('<II',pre,h+4-8,len(packed),len(binnew))
    out=bytes(pre)+packed
    test=list(row);test[2]=0
    assert asset(out,test)==([raw[0],binnew],len(out))
    return out
def main():
    import sys
    if "--gfx-ui-only" in sys.argv:
        import gfx_ui;gfx_ui.apply();return
    inputs={p:sha(p.read_bytes()) for p in sorted((GAME/'ceviri').glob('*.csv'))}
    lookup,rows=load();srcidx=(SOURCE/'Data.pak').read_bytes();dat=(SOURCE/'Data.dat').read_bytes()
    assert sha(srcidx)=='51d828812d5500f24e4590c8cc10e50bd50314aab9a262bcf1bf6989580034b1'
    assert sha(dat)=='b46ffccb016502b3c8dd2c9bffa19d04292ec48853edee438d9825beb66165ad'
    idx=index(srcidx);lib=Fonts(dat,idx);newidx=bytearray(srcidx)
    # Patch begins just inside source EOF (not an untested zero-length append).
    base=len(dat)&~31;tail=bytearray(dat[base:]);records=[];rt=ch=ng=nfonts=0;counter=collections.Counter()
    needed=''.join(sorted(set(''.join(v for k,v in lookup.items() if k!=v))))
    for r in idx:
        name,typ,o,flag,h,c,s,at=r
        if typ=='ResourceLoc' and ('english_usa' in name or 'english_1' in name):
            raw=asset(dat,r)[0][1];rr=loc(raw);counter.update(v for p,v in rr.values())
            n=len(rr);k=sum(lookup[v]!=v for p,v in rr.values());rt+=n;ch+=k
            new=locpack(raw,lookup);g=f=0
        elif typ=='Flash_Resource':
            raw=asset(dat,r)[0][1];new,g,f=lib.patch(raw,needed,name);ng+=g;nfonts+=f;n=k=0
        else:continue
        if new==raw:continue
        target=base+len(tail);blob=assetpack(dat,r,new);struct.pack_into('<I',newidx,at,target)
        tail+=blob;records.append(dict(name=name,kind=typ,source_offset=o,offset=target,size=len(blob),source_binary=sha(raw),binary=sha(new),runtime=n,changed=k,glyphs=g,fonts=f))
    assert rt==4792 and len(counter)==1672 and all(counter[r['EN']]==int(r['adet']) for r in rows)
    cfg=Element('wiidisc',version='1',root='/riivolution');SubElement(cfg,'id',game='SRXE',developer='52')
    opts=SubElement(cfg,'options');sec=SubElement(opts,'section',name='Generator Rex');opt=SubElement(sec,'option',name='Türkçe',id='tr',default='1');choice=SubElement(opt,'choice',name='Etkin');SubElement(choice,'patch',id='tr')
    pa=SubElement(cfg,'patch',id='tr')
    files={'Data.pak':bytes(newidx),'Data.dat.tail':bytes(tail),'hbm/message':home.csv_patch('message',(SOURCE/'hbm/message').read_bytes()),'hbm/layout/ENG':home.archive((SOURCE/'hbm/layout/ENG').read_bytes())}
    # DVDRead açılışta en az özgün mesaj uzunluğunu bekler.
    files['hbm/message']=files['hbm/message'].ljust((SOURCE/'hbm/message').stat().st_size,b'\0')
    files[strap.PATH]=strap.build(GAME,SOURCE)
    SubElement(pa,'file',disc='/'+strap.PATH,external=ID+'/files/'+strap.PATH,resize='false')
    SubElement(pa,'file',disc='/Data.pak',external=ID+'/files/Data.pak',resize='false')
    SubElement(pa,'file',disc='/Data.dat',external=ID+'/files/Data.dat.tail',offset=hex(base),length=hex(len(tail)),resize='true')
    for name in ('hbm/message','hbm/layout/ENG'):SubElement(pa,'file',disc='/'+name,external=ID+'/files/'+name,resize='true')
    (GAME/'calisma').mkdir(exist_ok=True);stage=tempfile.TemporaryDirectory(prefix='SRXE52-',dir=GAME/'calisma');st=Path(stage.name)
    try:
        for name,b in files.items():
            q=st/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
        assert all(sha(p.read_bytes())==v for p,v in inputs.items())
        mf=GAME/'yama/manifest.json';dst=ROOT/ID/'files';dst.mkdir(parents=True,exist_ok=True)
        if mf.exists():
            prior=json.loads(mf.read_text(encoding='utf8'))
            from gfx_ui_dogrula import recover_base
            base_i,base_t,_=recover_base()
            for name,x in prior['files'].items():
                q=dst/name;assert q.resolve().is_relative_to(dst.resolve()) and q.is_file()
                data=base_i if name=='Data.pak' else base_t if name=='Data.dat.tail' else q.read_bytes()
                assert sha(data)==x['sha'],q
        else:assert not any(q.is_file() for q in dst.rglob('*'))
        for name in files:
            q=dst/name;q.parent.mkdir(parents=True,exist_ok=True);os.replace(st/name,q)
        indent(cfg,space='  ');(ROOT/(ID+'.xml')).write_bytes(b'<?xml version="1.0" encoding="utf-8"?>\n'+tostring(cfg,encoding='utf-8')+b'\n')
        mf.write_text(json.dumps({'id':ID,'source_dat':sha(dat),'source_index':sha(srcidx),'base':base,'runtime':rt,'changed':ch,'unique':len(rows),'glyphs':ng,'fonts':nfonts,'assets':records,'files':{k:dict(sha=sha(v),size=len(v)) for k,v in files.items()}},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        import gfx_ui;gfx_ui.apply()
        print('runtime',rt,'changed',ch,'unique',len(rows),'glyphs',ng,'fonts',nfonts,'assets',len(records),'files',len(files),'bytes',sum(map(len,files.values())))
    finally:
        assert st.resolve().is_relative_to((GAME/'calisma').resolve()) and st.name.startswith('SRXE52-');stage.cleanup()
if __name__=='__main__':main()
