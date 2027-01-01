"""SOME01 USA native BMG IDs and separate auxiliary HOME source text evidence."""
from pathlib import Path
import argparse,csv,io,json,hashlib,struct,collections
import yama_uret as Y
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison'
TMP=Path.home()/'AppData/Local/Temp/opencode/wii/SOME01/locale-audit/DATA'
def sha(b):return hashlib.sha256(b).hexdigest()
def csvdata(rows,fields):
    s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode('utf8')
def fst_inventory(b):
    n=struct.unpack_from('>I',b,8)[0];stack=[(n,'')];out={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        x,o,z=struct.unpack_from('>III',b,12*i);p=12*n+(x&0xffffff);name=b[p:b.index(0,p)].decode('utf8');path=stack[-1][1]+'/'+name
        if x>>24:stack.append((z,path))
        else:out[path]=z
    return out
def native(b):
    assert b[:8]==b'MESGbmg1' and struct.unpack_from('>I',b,8)[0]==len(b)
    assert b[32:36]==b'INF1';inf,count,esz=struct.unpack_from('>IHH',b,36);dat=32+inf
    assert b[dat:dat+4]==b'DAT1' and dat%32==0
    ds=struct.unpack_from('>I',b,dat+4)[0];mid=dat+ds;assert b[mid:mid+4]==b'MID1' and mid%32==0
    ms,n=struct.unpack_from('>IH',b,mid+4);assert n==count and mid+ms==len(b) and esz==8
    ids=struct.unpack_from('>'+'I'*count,b,mid+16);assert len(set(ids))==count
    assert not any(b[mid+16+4*count:])
    rows=[]
    for i,midid in enumerate(ids):
        p=48+esz*i;o=struct.unpack_from('>I',b,p)[0];s=dat+8+o;pos=s;words=bytearray();parts=[];esc=[]
        while pos+2<=mid:
            c=b[pos:pos+2]
            if c==b'\0\0':break
            if c==b'\0\x1a':
                if words:parts.append(words.decode('utf-16-be'));words.clear()
                z=b[pos+2];assert z>=4 and pos+z<=mid;parts.append(f'[[{len(esc)}]]');esc.append(b[pos:pos+z].hex());pos+=z
            else:words+=c;pos+=2
        assert pos+2<=mid and b[pos:pos+2]==b'\0\0'
        if words:parts.append(words.decode('utf-16-be'))
        v=''.join(parts);rows.append({'native_ordinal':i,'mid_id':midid,'mid_id_hex':f'{midid:08x}','inf_metadata_hex':b[p+4:p+esz].hex(),'dat_pool_offset':o,'raw_offset':s,'raw_utf16be_bytes':pos+2-s,'raw_sha256':sha(b[s:pos+2]),'text':v,'escape_bytes_json':json.dumps(esc),'control_chars_json':json.dumps([f'U+{ord(c):04X}' for c in v if ord(c)<32 or ord(c)==127])})
    return rows,{'count':count,'entry_width':esz,'inf_sha256':sha(b[32:dat]),'dat_sha256':sha(b[dat:mid]),'mid_sha256':sha(b[mid:]),'member_sha256':sha(b),'mid_ids_unique':True}
def inventory():
    fst=(TMP/'sys/fst.bin').read_bytes();paths=fst_inventory(fst);top=collections.Counter(p.split('/')[1] for p in paths)
    mainpath='/EN/content2/message/riq_E.szs';messages=[p for p in paths if '/message/' in p or p.lower().endswith(('.bmg','.msbt','.msbf'))]
    assert messages==[mainpath] and set(top)=={'EN','opening.bnr'}
    arc=(Y.KAYNAK/'DATA/files'/mainpath[1:]).read_bytes();assert len(arc)==paths[mainpath]
    data=Y.yaz0_ac(arc);assert data[:4]==bytes.fromhex('55aa382d')
    canonical={r['anahtar']:r for r in csv.DictReader((G/'ceviri/msbt/SOME01.csv').open(encoding='utf-8-sig',newline=''))};assert len(canonical)==1817
    main=[];unmatched=[];meta={};seen=set()
    for typ,name,o,z in Y.u8_oku(data):
        if typ:continue
        assert name.endswith('_E.bmg')
        r,info=native(data[o:o+z]);meta[name]={'u8_offset':o,'u8_size':z,**info}
        for x in r:
            key=name[:-4]+'_'+str(x['native_ordinal']);record={'member':name,'canonical_key':key,'locale':'en','status':'aligned' if key in canonical else 'source_only_unaligned',**x}
            if key in canonical:
                assert key not in seen and canonical[key]['EN']==x['text'];seen.add(key);main.append(record)
            else:unmatched.append(record)
    assert seen==set(canonical)
    auxiliary=[];auxmeta={}
    locs=('ja','en','de','fr','es','it','nl','zh-Hans','en_duplicate_unlabelled','ko')
    for p,z in sorted(paths.items()):
        if not p.startswith('/EN/hbm/') or not p.endswith(('.csv','config.txt')):continue
        b=(TMP/'files'/p[1:]).read_bytes();assert len(b)==z
        auxmeta[p]={'source_sha256':sha(b),'size':z}
        if p.endswith('config.txt'):
            auxmeta[p]['configuration_ascii']=b.decode('ascii');continue
        assert b[:2]==b'\xfe\xff';rs=list(csv.reader(io.StringIO(b[2:].decode('utf-16-be'),newline=''),delimiter='\t'))
        assert all(len(r)==(7 if p.endswith('network.csv') else 10) for r in rs)
        for i,r in enumerate(rs):
            if len(r)==10:assert r[8]==r[1]
            for j,v in enumerate(r):auxiliary.append({'source_path':p,'physical_row':i,'physical_column':j,'locale_by_actual_source_text':locs[j],'status':'source_only_auxiliary_not_aligned_to_riq','text':v,'source_text_sha256':sha(v.encode('utf-16-be')),'control_chars_json':json.dumps([f'U+{ord(c):04X}' for c in v if ord(c)<32 or ord(c)==127 or c in '①②③④'],ensure_ascii=False)})
        auxmeta[p]['rows']=len(rs);auxmeta[p]['columns']=len(rs[0])
    f={'native_main.csv':csvdata(main,tuple(main[0])),'native_unaligned.csv':csvdata(unmatched,tuple(main[0])),'home_source_only.csv':csvdata(auxiliary,tuple(auxiliary[0]))}
    m={'title_id':'SOME01','region':'USA','source_fst_sha256':sha(fst),'fst_files':len(paths),'fst_top_dirs':dict(top),'actual_main_bank_paths':messages,'main_archive_sha256':sha(arc),'main_decompressed_sha256':sha(data),'main_locale':['en'],'bmg_members':meta,'aligned_main_records':len(main),'unaligned_main_records':len(unmatched),'main_escape_count':sum(len(json.loads(r['escape_bytes_json'])) for r in main),'source_only_home_fields':len(auxiliary),'home_locales':dict(collections.Counter(r['locale_by_actual_source_text'] for r in auxiliary)),'home_members':auxmeta,'csv_sha256':{k:sha(v) for k,v in f.items()}}
    return f,m
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args();f,m=inventory()
    if a.export:
        assert not (D/'manifest.json').exists()
        for k,v in f.items():(D/k).write_bytes(v)
        (D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all((D/k).read_bytes()==v for k,v in f.items()) and json.loads((D/'manifest.json').read_text(encoding='utf8'))==m
    print('SOURCE COMPARISON HATA 0', {k:v for k,v in m.items() if k not in ('bmg_members','home_members','csv_sha256')})
if __name__=='__main__':main()
