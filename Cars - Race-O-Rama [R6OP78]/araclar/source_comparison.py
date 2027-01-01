"""R6OP78 source-only localization data. No game/archive writes; compact original LOC/BIN inputs."""
from pathlib import Path
import argparse,csv,hashlib,io,json,mmap,re,struct,collections
G=Path(__file__).resolve().parents[1];D=G/'varliklar/source_comparison';INPUT=D/'native_inputs'
TMP=Path.home()/'AppData/Local/Temp/opencode/wii/R6OP78'
LANG={'E':'en','F':'fr','I':'it','S':'es'}
TOK=re.compile(r'\{\{[^{}]*\}\}|%[sdif]|%%')
def sha(b):return hashlib.sha256(b).hexdigest()
def u8members(b):
    assert b[:4]==bytes.fromhex('55aa382d')
    ro,hs,do=struct.unpack_from('>III',b,4);n=struct.unpack_from('>I',b,ro+8)[0];names=b[ro+12*n:ro+hs];stack=[(n,'')];out={}
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        x,o,z=struct.unpack_from('>III',b,ro+12*i);q=x&0xffffff;name=names[q:names.index(0,q)].decode('utf8');path=stack[-1][1]+'/'+name
        if x>>24:stack.append((z,path))
        else:
            assert o>=do and o+z<=len(b);out[path]=(i,o,z)
    return out
def collect():
    assert not (D/'source_manifest.json').exists()
    sources={'C':TMP/'test/DATA/files/C.arc','E':TMP/'kaynak/DATA/files/E.arc',**{l:TMP/f'locale-source/DATA/files/{l}.arc' for l in 'FIS'}}
    result={}
    for l,p in sources.items():
        with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
            paths=u8members(b);members={}
            for path,(i,o,z) in paths.items():
                name=Path(path).name
                if not path.startswith('/Loc/') or not (name.endswith('.loc') if l=='C' else name.startswith(l+'_L_') and name.endswith('.bin')):continue
                raw=b[o:o+z];rel=f'{l}/{name}';out=INPUT/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
                members[name]={'path':path,'node':i,'offset':o,'size':z,'sha256':sha(raw),'input':rel}
            assert len(members)==15
            result[l]={'disc_path':f'/files/{l}.arc','archive_size':len(b),'archive_sha256':sha(b),'members':members}
    (D/'source_manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def loc(raw):
    n,z=struct.unpack_from('<II',raw);data=raw[8:8+z];assert data[-1:]==b'\0' and len(raw)==8+z+2*n
    keys=data[:-1].decode('ascii').split('\0');assert len(keys)==n and len(set(keys))==n
    return keys,list(struct.unpack_from('<'+'H'*n,raw,8+z))
def binrows(raw):
    end=struct.unpack_from('<I',raw)[0]+4;assert raw[4:6]==b'\xff\xfe' and end<=len(raw)
    strings=[];s=6
    for p in range(6,end,2):
        if raw[p:p+2]!=b'\0\0':continue
        q=raw[s:p];encoding='ascii_X_buffer' if q and set(q)=={88} else 'utf16le'
        text=q.decode('ascii' if encoding=='ascii_X_buffer' else 'utf-16-le')
        strings.append({'text':text,'encoding':encoding,'offset':s,'byte_length':len(q),'sha256':sha(q)});s=p+2
    assert s==end;p=end;si=0;out=[]
    while p<len(raw):
        start=p;dyn,n=raw[p:p+2];p+=2
        links=list(struct.unpack_from('<'+'I'*n,raw,p));p+=4*n
        pos=list(struct.unpack_from('<'+'H'*n,raw,p));p+=2*n
        m=raw[p];p+=1
        backward=list(struct.unpack_from('<'+'I'*m,raw,p));p+=4*m
        out.append({'value':strings[si],'copied':strings[si+1] if n else None,'dynamic':dyn,'appends':links,'at_positions':pos,'appended_to':backward,'record_offset':start,'record_bytes_sha256':sha(raw[start:p])});si+=1+bool(n)
    assert p==len(raw) and si==len(strings)
    for j,r in enumerate(out):
        for k in r['appends']:assert 0<=k<len(out) and j in out[k]['appended_to']
    return out
def valfields(prefix,x):
    if x is None:return {prefix+k:'' for k in ('text','encoding','offset','byte_length','sha256','markers_json','control_chars_json')}
    return {prefix+'text':x['text'],prefix+'encoding':x['encoding'],prefix+'offset':x['offset'],prefix+'byte_length':x['byte_length'],prefix+'sha256':x['sha256'],prefix+'markers_json':json.dumps(TOK.findall(x['text']),ensure_ascii=False),prefix+'control_chars_json':json.dumps([f'U+{ord(c):04X}' for c in x['text'] if ord(c)<32 or ord(c)==127 or 0xe000<=ord(c)<=0xf8ff],ensure_ascii=False)}
def csvdata(rows,fields):
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows);return out.getvalue().encode('utf8')
def inventory():
    m=json.loads((D/'source_manifest.json').read_text(encoding='utf8'))
    def member(a,n):
        r=m[a]['members'][n];b=(INPUT/r['input']).read_bytes();assert len(b)==r['size'] and sha(b)==r['sha256'];return b
    keys={name[:-4]:loc(member('C',name)) for name in m['C']['members']}
    canonical={(r['Dosya'],int(r['Sira'])):r for r in csv.DictReader((G/'ceviri/metinler.csv').open(encoding='utf-8-sig',newline=''))};assert len(canonical)==2591
    aligned=[];unaligned=[];summary={}
    for l,lang in LANG.items():
        c=collections.Counter();tablemeta={}
        for name,meta in m[l]['members'].items():
            table=name[4:-4];rows=binrows(member(l,name));kk,tail=keys.get(table,([],[]));canalign=len(kk)==len(rows)
            tablemeta[table]={'records':len(rows),'keys':len(kk),'status':'aligned' if canalign else 'source_only_unaligned','member_sha256':meta['sha256']}
            for j,r in enumerate(rows):
                v=r['value'];e=r['copied'];key=kk[j] if canalign else '';status='aligned' if canalign else 'source_only_unaligned';c[status]+=1;c['dynamic_slots']+=bool(r['dynamic']);c['copied_templates']+=e is not None;c['ascii_X_buffers']+=v['encoding']=='ascii_X_buffer';c['source_empty']+=not v['text']
                if l=='E' and canalign:
                    q=canonical[table,j];assert q['Anahtar']==key and q['EN']==v['text'] and q['EkEN']==(e['text'] if e else '')
                x={'locale':lang,'archive_prefix':l,'member':name,'table':table,'native_ordinal':j,'native_key':key,'key_table_u16':tail[j] if canalign else '', 'status':status,'record_offset':r['record_offset'],'record_bytes_sha256':r['record_bytes_sha256'],'is_dynamic':r['dynamic'],'appends_json':json.dumps(r['appends']),'positions_json':json.dumps(r['at_positions']),'appended_to_json':json.dumps(r['appended_to']),**valfields('value_',v),**valfields('copied_',e)}
                (aligned if canalign else unaligned).append(x)
            if not canalign:
                for j,key in enumerate(kk):
                    unaligned.append({'locale':lang,'archive_prefix':l,'member':name,'table':table,'native_ordinal':j,'native_key':key,'key_table_u16':tail[j],'status':'missing_aligned_value'})
        summary[lang]={'counts':dict(c),'tables':tablemeta}
    fields=tuple(aligned[0]);outputs={'native_aligned.csv':csvdata(aligned,fields),'native_unaligned.csv':csvdata(unaligned,fields)}
    return outputs,{'locales':summary,'aligned_rows':len(aligned),'unaligned_rows':len(unaligned),'source_data_sha256':sha((D/'source_manifest.json').read_bytes()),'output_sha256':{n:sha(v) for n,v in outputs.items()}}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');a=ap.parse_args()
    if a.export:collect()
    files,meta=inventory()
    if a.export:
        for n,v in files.items():(D/n).write_bytes(v)
        (D/'comparison_manifest.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all((D/n).read_bytes()==v for n,v in files.items()) and json.loads((D/'comparison_manifest.json').read_text(encoding='utf8'))==meta
    print('SOURCE COMPARISON HATA 0',meta['aligned_rows'],'aligned',meta['unaligned_rows'],'unaligned', {k:v['counts'] for k,v in meta['locales'].items()})
if __name__=='__main__':main()
