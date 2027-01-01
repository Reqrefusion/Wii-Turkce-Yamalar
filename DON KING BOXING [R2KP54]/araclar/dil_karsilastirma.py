"""Don King Boxing source locale comparison; real UTF16BE keyed banks and separate XML namespaces."""
from pathlib import Path
import argparse,csv,json,hashlib,re,collections
from dogrula import ROOT,SRC,DST,PAT,TOK,REV
BASE=SRC.parent.parent/'char_audit/files/_Res/Language'
# SRC is .../kaynak/files; sibling char_audit is directly under game temp.
BASE=SRC.parents[1]/'char_audit/files/_Res/Language'
C=ROOT/'ceviri';W=C/'dil_karsilastirma.csv';P=C/'dil_karsilastirma_fiziksel.csv';X=C/'dil_xml_fiziksel.csv';J=C/'dil_kaynaklari.json'
LIST=ROOT.parent/'raporlar/dosya-listeleri/R2KP54.txt'
LOCS=('English','French','German','Italian','Mexican','Spanish')
XMLS=(('GP_Data/sections/fightgame/data/English-Ingame.xml','BANK'),('GP_Data/sections/global/data/MasterCommentary.xml','BUCKET'))
MARK=re.compile(r'<<[^>]*>>|\[[A-Za-z0-9_]+\]|\{[^}]*\}|%(?:\d+|[-+0# .\d]*[sdifuxXc%])|\\[nrt]|\r\n|[\x01-\x1f\x7f-\x9f\u200b\ue000-\uf8ff]')
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def markers(s,encoding,off,pattern=MARK):
    out=[]
    for m in pattern.finditer(s):
        q=len(s[:m.start()].encode(encoding));v=m.group().encode(encoding)
        out.append({'byte_offset':q,'absolute_byte_offset':off+q,'hex':v.hex()})
    return j(out)
def parse_bank(b):
    count=int.from_bytes(b[:2],'big');assert count==2353 and len(b)%2==0
    q=2;rows=[]
    for i in range(count):
        begin=q;fields=[];rawfields=[];offs=[]
        for _ in range(4):
            off=q
            while b[q:q+2]!=b'\0\0':q+=2;assert q<len(b)
            q+=2;raw=b[off:q];s=raw[:-2].decode('utf-16-be')
            fields.append(s);rawfields.append(raw.hex());offs.append(off)
        key,num,text,last=fields
        assert key.startswith('#') and num.isdecimal() and last==''
        rows.append({'index':i,'native_key':key,'native_numeric_field':num,'source':text,'fourth_field':last,
            'record_byte_offset':begin,'record_byte_length':q-begin,'raw_record_hex':b[begin:q].hex(),
            'field_byte_offsets':j(offs),'field_raw_hex':j(rawfields),'markers':markers(text,'utf-16-be',offs[2]),'blank':int(not text)})
    assert b[q:]==b'\0\0' and len({r['native_key'] for r in rows})==count
    meta={'sha256':sha(b),'size':len(b),'count':count,'header_hex':b[:2].hex(),'trailing_hex':b[q:].hex(),'encoding':'utf-16-be'}
    assert rebuild_bank(rows,meta)==b
    return rows,meta
def rebuild_bank(rows,m):
    out=bytearray(bytes.fromhex(m['header_hex']))
    for i,r in enumerate(rows):
        assert int(r['index'])==i and int(r['record_byte_offset'])==len(out)
        raw=bytes.fromhex(r['raw_record_hex']);assert len(raw)==int(r['record_byte_length'])
        assert raw==b''.join(bytes.fromhex(x) for x in json.loads(r['field_raw_hex']))
        out+=raw
    return bytes(out)+bytes.fromhex(m['trailing_hex'])
def xmlrows(rel,tag,canon):
    raw=(SRC/rel).read_bytes();s=raw.decode('cp1252');out=(DST/rel).read_bytes().decode('cp1252')
    assert PAT.sub('TOKEN',s)==PAT.sub('TOKEN',out)
    matches=list(PAT.finditer(s));pm=list(PAT.finditer(out));assert len(matches)==len(pm)==len(canon)
    bankpat=re.compile(r'<'+tag+r'>(.*?)</'+tag+r'>',re.S|re.I);linepat=re.compile(r'<LINE>(.*?)</LINE>',re.S|re.I);idpat=re.compile(r'<ID>(.*?)</ID>',re.S|re.I)
    identity={}
    for bi,b in enumerate(bankpat.finditer(s)):
        lines=list(linepat.finditer(b[1]));prefix=b[1][:lines[0].start()] if lines else b[1]
        bid=idpat.search(prefix);assert bid;bid=bid[1]
        for li,l in enumerate(lines):
            lid=idpat.search(l[1]);assert lid
            for t in PAT.finditer(l[1]):
                k=b.start(1)+l.start(1)+t.start();assert k not in identity
                identity[k]=(bi,bid,li,lid[1])
    assert set(identity)=={m.start() for m in matches}
    rows=[];gaps=[];q=0
    for i,(m,p,r) in enumerate(zip(matches,pm,canon)):
        assert int(r['index'])==i and r['tag']==m[1] and r['EN']==m[2]
        tr=p[2].translate(REV);assert tr==(r['TR'] or r['EN']) and TOK.findall(m[2])==TOK.findall(tr)
        bi,bid,li,lid=identity[m.start()]
        begin,end=m.start(2),m.end(2);gaps.append({'start':q,'end':begin,'sha256':sha(raw[q:begin])});q=end
        rows.append({'file':rel,'index':i,'native_bank_kind':tag,'bank_index':bi,'bank_id':bid,'line_index':li,'line_id':lid,'tag':m[1],
            'text_byte_offset':begin,'text_byte_length':end-begin,'raw_cp1252_hex':raw[begin:end].hex(),'source':m[2],
            'markers':markers(m[2],'cp1252',begin,TOK),'TR_actual':tr,'locale_alignment':'independent_English_XML'})
    gaps.append({'start':q,'end':len(raw),'sha256':sha(raw[q:])})
    assert len(rows)==len({(r['bank_index'],r['line_id']) for r in rows})
    meta={'sha256':sha(raw),'size':len(raw),'encoding':'cp1252','records':len(rows),'bank_count':len({r['bank_index'] for r in rows}),
          'distinct_bank_ids':len({r['bank_id'] for r in rows}),'source_wrapper_gaps':gaps,'patch_sha':sha((DST/rel).read_bytes())}
    assert rebuild_xml(rows,meta,raw)==raw
    return rows,meta
def rebuild_xml(rows,m,original):
    out=bytearray();gaps=m['source_wrapper_gaps'];assert len(gaps)==len(rows)+1
    for i,r in enumerate(rows):
        g=gaps[i];v=original[g['start']:g['end']];assert len(out)==g['start'] and sha(v)==g['sha256'];out+=v
        b=bytes.fromhex(r['raw_cp1252_hex']);assert len(out)==int(r['text_byte_offset']) and len(b)==int(r['text_byte_length']);out+=b
    g=gaps[-1];v=original[g['start']:g['end']];assert len(out)==g['start'] and sha(v)==g['sha256'];out+=v
    assert len(out)==m['size'] and sha(out)==m['sha256'];return bytes(out)
def collect():
    inventory={s.strip() for s in LIST.read_text(encoding='utf-8-sig').splitlines()}
    files={f'./files/_Res/Language/{l}.txt' for l in LOCS};missing='./files/_Res/Language/ChineseNames.txt'
    assert {s for s in inventory if s.startswith('./files/_Res/Language/') and s.endswith('.txt')}==files|{missing}
    meta={'source_inventory_sha':sha(LIST.read_bytes()),'language_files':{},'xml_files':{},
        'unavailable_source_files':[{'disc_path':'/_Res/Language/ChineseNames.txt','status':'missing_from_local_extracted_sources','role':'auxiliary_name_bank_unverified','not_assumed_locale':True}]}
    bank={};physical=[]
    for l in LOCS:
        path=BASE/(l+'.txt');r,m=parse_bank(path.read_bytes());meta['language_files'][l]={**m,'disc_path':'/_Res/Language/'+path.name}
        bank[l]={x['native_key']:x for x in r}
        for x in r:physical.append({'locale':l,'disc_path':'/_Res/Language/'+path.name,**x})
    keys=set(bank['English']);assert all(set(x)==keys for x in bank.values())
    wide=[];sourceonly=0
    for key,e in bank['English'].items():
        assert all(bank[l][key]['native_numeric_field']==e['native_numeric_field'] for l in LOCS)
        w={'native_key':key,'native_numeric_field':e['native_numeric_field'],'source_only_nonempty_vs_EN':j([l for l in LOCS if bank[l][key]['source'] and not e['source']]),'canonical_XML_alignment':'independent_namespace_no_verified_match'}
        sourceonly+=len(json.loads(w['source_only_nonempty_vs_EN']))
        for l in LOCS:w[l]=bank[l][key]['source'];w[l+'_markers']=bank[l][key]['markers']
        wide.append(w)
    canon=collections.defaultdict(list)
    for r in read(C/'boxing.csv'):canon[r['dosya']].append(r)
    xml=[]
    for rel,tag in XMLS:
        assert './files/'+rel in inventory
        rr,m=xmlrows(rel,tag,canon[rel]);xml+=rr;meta['xml_files'][rel]=m
    assert len(xml)==3214
    meta['stats']={'locale_banks':6,'native_keys':len(wide),'locale_physical_records':len(physical),'locale_blank_records':sum(r['blank'] for r in physical),
        'source_only_nonempty_vs_EN':sourceonly,'locale_marker_occurrences':sum(len(json.loads(r['markers'])) for r in physical),
        'independent_XML_records':len(xml),'XML_marker_occurrences':sum(len(json.loads(r['markers'])) for r in xml),'missing_local_source_files':1}
    return wide,physical,xml,meta
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def verify(w,r,x,m):
    for p,rows in ((W,w),(P,r),(X,x)):
        assert read(p)==[{k:str(v) for k,v in row.items()} for row in rows]
    assert json.loads(J.read_text(encoding='utf8'))==m
    bank=collections.defaultdict(list);xml=collections.defaultdict(list)
    for r in read(P):bank[r['locale']].append(r)
    for r in read(X):xml[r['file']].append(r)
    for l,rr in bank.items():
        b=rebuild_bank(rr,m['language_files'][l]);assert b==(BASE/(l+'.txt')).read_bytes() and sha(b)==m['language_files'][l]['sha256']
    for rel,rr in xml.items():assert rebuild_xml(rr,m['xml_files'][rel],(SRC/rel).read_bytes())==(SRC/rel).read_bytes()
    print('DIL HATA0',m['stats'],'six original language banks and two independent XML sources byte-exact')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.export or a.check
    w,r,x,m=collect()
    if a.export:
        write(W,w);write(P,r);write(X,x);J.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    if a.check:verify(w,r,x,m)
