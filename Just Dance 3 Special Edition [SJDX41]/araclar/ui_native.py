# -*- coding: utf-8 -*-
"""Source-guarded UI redaction; only seven localisation members may change."""
import csv, hashlib, json, re, struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASECSV=HERE.parent/'ceviri/localisation.csv'
CSV=HERE.parent/'ceviri/ui_redaksiyon.csv'
META=json.loads((HERE/'ui_baseline.json').read_text(encoding='utf-8'))
def sha(b): return hashlib.sha256(b).hexdigest()
TOK=re.compile(r'//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|[\u221a\u2248\u25ca\u03c0\u2021\u2030\u00a4\u00b0\u00a9\u2019]|\\.|#(?:[A-Z]{3})+')
def load():
    assert sha(BASECSV.read_bytes())==META['csv_sha'],'source CSV changed'
    with BASECSV.open(encoding='utf-8-sig',newline='') as f: rows={int(x['ID'],16):x for x in csv.DictReader(f)}
    with CSV.open(encoding='utf-8-sig',newline='') as f: fixes=list(csv.DictReader(f))
    d={}
    for x in fixes:
        t=int(x['ID'],16);r=rows[t]
        assert t not in d and r['BOLUM']==x['BOLUM'] and x['BOLUM'] in ('0','3','4','5','6')
        assert sha(r['EN'].encode())==x['EN_SHA'] and r['TR']==x['ESKI']
        assert x['YENI']!=x['ESKI'] and x['YENI'] and '\0' not in x['YENI']
        assert TOK.findall(x['ESKI'])==TOK.findall(x['YENI'])
        assert x['ESKI'].count('\n')==x['YENI'].count('\n')==r['EN'].count('\n')
        d[t]=x['YENI']
    return rows,d
def effective_updates(rows,fix):
    # All protected original values are source-identical across the seven tables.
    # Restore inherited mistranslated credit records from exact original EN CSV.
    audit=json.loads((HERE/'protected_source.json').read_text(encoding='utf8'))
    protected={k:r['EN'] for k,r in rows.items() if int(r['BOLUM']) in audit['protected_sections']}
    # Source section-2 unused tag is a native empty-pointer sentinel.
    assert protected[0xe0802094]=='';protected[0xe0802094]=None
    restore={k:v for k,v in protected.items() if rows[k]['BOLUM']=='8' and rows[k]['TR']!=v}
    assert len(protected)==audit['protected_count']==2264 and len(restore)==audit['restored_credits']==284
    assert set(protected).isdisjoint(fix) and set(audit['tables'])==set(META['entries'])
    assert all(sha(json.dumps(protected,sort_keys=True,ensure_ascii=False).encode())==t['protected_sha256'] for t in audit['tables'].values())
    assert all(rows[k]['TR']==(v or '') for k,v in protected.items() if k not in restore)
    return {**fix,**restore}

def recover(data,BigFile):
    n=META['size']
    assert len(data)>=n
    base=bytearray(data[:n])
    for v in META['entries'].values():
        base[v['rec']:v['rec']+200]=bytes.fromhex(v['record'])
    base=bytes(base)
    assert sha(base)==META['sha'],'font-bearing baseline BF hash mismatch'
    return base
def verify(data,BigFile,loc_sec_parse,loc_strings):
    from font_dogrula import verify_snapshot
    rows,ui=load();fix=effective_updates(rows,ui);base=recover(data,BigFile)
    verify_snapshot(base,BigFile)
    ob=BigFile(base);nb=BigFile(data)
    assert len(ob.files)==len(nb.files)==2021
    om={e['nm']:e for e in ob.files};nm={e['nm']:e for e in nb.files}
    cursor=len(base);changes=0
    for a,b in zip(ob.files,nb.files):
        assert a['nm']==b['nm'] and a['rec']==b['rec']
        name=a['nm'];o=a['rec']
        if name not in META['entries']:
            assert a==b and base[o:o+200]==data[o:o+200]
            assert base[a['off']:a['off']+a['encap']]==data[b['off']:b['off']+b['encap']]
        else:
            assert sha(ob.read(a))==META['entries'][name]['sha']
            r1=base[o:o+200];r2=data[o:o+200]
            for lo,hi in [(0,0x58),(0x5c,0x68),(0x70,0x74),(0x78,200)]:
                assert r1[lo:hi]==r2[lo:hi]
            align=(-cursor)%4
            assert data[cursor:cursor+align]==b'\0'*align
            cursor+=align
            assert b['off']==cursor and b['encap']==32+b['size']
            assert struct.unpack_from('<4I',data,cursor)==(b['size'],b['size'],0,2)
            assert data[cursor+16:cursor+32]==b'\xaa'*12+b'\xff'*4
            cursor+=b['encap']
            old=loc_strings(loc_sec_parse(ob.read(a)));new=loc_strings(loc_sec_parse(nb.read(b)))
            assert old.keys()==new.keys()==rows.keys()
            assert all((old[t] or '')==r['TR'] for t,r in rows.items())
            assert all(new[t]==fix.get(t,old[t]) for t in old)
            assert sum(old[t]!=new[t] for t in old)==len(fix)
            changes+=len(fix)
    assert cursor==len(data)
    print(f'UI HATA 0: {len(ui)} verified UI corrections, {7*len(ui)} physical UI occurrences; {len(fix)-len(ui)} source-exact credits restored, {7*(len(fix)-len(ui))} physical; 2014 other BF records exact; original font-bearing BF recovered by SHA')
    return base
def patch(data,BigFile,loc_sec_parse,loc_strings,loc_rebuild):
    rows,ui=load();fix=effective_updates(rows,ui)
    assert sha(data)==META['sha']
    bf=BigFile(data);out=bytearray(data)
    for e in bf.files:
        if e['nm'] not in META['entries']:continue
        d=bf.read(e);assert sha(d)==META['entries'][e['nm']]['sha']
        new=loc_rebuild(d,fix)
        while len(out)%4:out.append(0)
        off=len(out);payload=struct.pack('<4I',len(new),len(new),0,2)+b'\xaa'*12+b'\xff'*4+new
        out.extend(payload);rec=e['rec']
        struct.pack_into('<I',out,rec+0x58,len(payload))
        struct.pack_into('<II',out,rec+0x68,off>>32,off&0xffffffff)
        struct.pack_into('<I',out,rec+0x74,len(new))
    data=bytes(out);verify(data,BigFile,loc_sec_parse,loc_strings)
    return data
def apply(path,BigFile,loc_sec_parse,loc_strings,loc_rebuild):
    data=path.read_bytes()
    if sha(data)!=META['sha']:
        base=recover(data,BigFile)
        regenerated=patch(base,BigFile,loc_sec_parse,loc_strings,loc_rebuild)
        assert sha(regenerated)==sha(data),'existing redaction does not match deterministic build'
        return
    out=patch(data,BigFile,loc_sec_parse,loc_strings,loc_rebuild)
    tmp=path.with_suffix('.bf.tmp');assert not tmp.exists()
    tmp.write_bytes(out);assert sha(tmp.read_bytes())==sha(out)
    tmp.replace(path)
    print('UI patched:',len(out),sha(out))
if __name__=='__main__':
    from yama_uret import BigFile,loc_sec_parse,loc_strings,loc_rebuild
    path=HERE.parent/'yama/riivolution/SJDX41/files/JD3.bf'
    if '--build' in __import__('sys').argv:apply(path,BigFile,loc_sec_parse,loc_strings,loc_rebuild)
    else:verify(path.read_bytes(),BigFile,loc_sec_parse,loc_strings)
