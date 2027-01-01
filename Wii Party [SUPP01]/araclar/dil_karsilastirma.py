"""SUPP01 native XMSG language comparison; does not regenerate or alter patches."""
from pathlib import Path
import argparse, csv, hashlib, io, json, re, struct, subprocess

GAME = Path(__file__).resolve().parents[1]
ROOT = Path.home() / "AppData/Local/Temp/opencode/wii/SUPP01/locale_audit"
WBFS = Path(r"E:\wbfs\Wii Party [SUPP01]\SUPP01.wbfs")
LOC = {"EN":"en_EU", "FR":"fr_EU", "DE":"ge_EU", "IT":"it_EU", "ES":"sp_EU", "NL":"du_EU"}
MANIFEST = GAME/"ceviri/dil_kaynaklari.json"
TABLE = GAME/"ceviri/dil_karsilastirma.csv"
TOKEN = re.compile(r"\\\[[^\\]*\\\]|\\\[|\\\]|\[c:#[0-9a-fA-F]{8}\]|\[/r\]|\[r:[^\]]*\]|%[0-9.]*[a-zA-Z]|\{[^}]*\}|[\x00-\x1f\x7f]")

def sha(b): return hashlib.sha256(b).hexdigest()

def path(locale): return f"files/locale/{locale}/mess.bin"

def read_source(data):
    magic,version,n=struct.unpack_from(">4sII",data)
    assert magic==b"XMSG" and n==4390
    records=[struct.unpack_from(">4I",data,12+16*i) for i in range(n)]
    start=min(r[1] for r in records)
    end=min(r[3] for r in records)
    assert start==0x1c430 and 12+16*n<=start<end<len(data)
    def ascii_field(p):
        assert 12+16*n<=p<start
        q=data.index(b"\0",p,start)
        v=data[p:q].decode("ascii")
        assert v.encode("ascii")+b"\0"==data[p:q+1]
        return v
    def text_field(p):
        assert start<=p<end and p%2==0
        q=p
        while q<end and data[q:q+2]!=b"\0\0": q+=2
        assert q<end
        v=data[p:q].decode("utf-16-be")
        raw=v.encode("utf-16-be")+b"\0\0"
        assert raw==data[p:q+2]
        controls=json.dumps([[len(v[:m.start()].encode("utf-16-be")),m.group().encode("utf-16-be").hex()] for m in TOKEN.finditer(v)], separators=(",",":"))
        return (v,len(raw),controls)
    texts={p:text_field(p) for p in sorted({r[1] for r in records})}
    p=start
    for off,(_,length,_) in texts.items():
        assert off==p
        p+=length
    assert data[p:end] in (b"",b"$$")
    keys=[(ascii_field(a),ascii_field(c)) for a,b,c,d in records]
    assert len(set(keys))==n and len(records)==n
    assert all(end<=r[3]<len(data) for r in records)
    aliases={p:i for i,p in enumerate(dict.fromkeys(r[1] for r in records))}
    return version,records,texts,keys,aliases,start,end

def sources():
    result={}
    manifest={}
    for lang,locale in LOC.items():
        p=ROOT/path(locale)
        data=p.read_bytes()
        parsed=read_source(data)
        result[lang]=parsed
        manifest[lang]={"fst":"/"+path(locale),"sha256":sha(data),"bytes":len(data),"version":parsed[0],"physical":len(parsed[1]),"unique_text_pointers":len(parsed[2]),"text_start":parsed[5],"blob_start":parsed[6],"text_pool_tail_hex":data[max(off+v[1] for off,v in parsed[2].items()):parsed[6]].hex()}
    return result,manifest

def build():
    src,manifest=sources()
    base=src["EN"]
    rows=list(csv.DictReader((GAME/"ceviri/mess.csv").open(encoding="utf-8-sig",newline="")))
    assert len(rows)==len(base[2])==3449
    for current in src.values():
        assert current[3]==base[3]
    fields=["record_index","native_name","native_key","canonical_ID","EN","TR"]
    for lang in (*LOC,"JP"):
        if lang!="EN": fields.append(lang)
        fields += [f"{lang}_{x}" for x in ("state","text_offset","text_length","alias_index","controls_utf16be","blob_offset")]
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    for i,key in enumerate(base[3]):
        idx=base[4][base[1][i][1]]
        canonical=rows[idx]
        assert int(canonical["ID"])==idx and canonical["EN"]==base[2][base[1][i][1]][0]
        row={"record_index":i,"native_name":key[0],"native_key":key[1],"canonical_ID":idx,"EN":canonical["EN"],"TR":canonical["TR"],"JP_state":"missing_locale"}
        for lang,parsed in src.items():
            rec=parsed[1][i]; off=rec[1]
            value,length,controls=parsed[2][off]
            row.update({lang:value,f"{lang}_state":"active" if value else "active_empty",f"{lang}_text_offset":off,f"{lang}_text_length":length,f"{lang}_alias_index":parsed[4][off],f"{lang}_controls_utf16be":controls,f"{lang}_blob_offset":rec[3]})
        writer.writerow(row)
    return out.getvalue().encode("utf-8-sig"), {"game":"SUPP01","format":"XMSG","missing":["JP"],"identity":"unique 4390 ordered native ASCII (name,key); EN canonical ID alias differs by source locale","sources":manifest}

def main():
    ap=argparse.ArgumentParser(__doc__)
    ap.add_argument("--extract",action="store_true")
    ap.add_argument("--export",action="store_true")
    ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    if not (args.extract or args.export or args.check): ap.error("select --extract/--export/--check")
    if args.extract:
        wit=GAME.parent/"araclar/wit/wit.exe"
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for locale in LOC.values() for v in ("--files","+"+"/"+path(locale))]],check=True)
    if args.export or args.check:
        table,manifest=build()
        encoded=(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
        if args.export:
            if MANIFEST.exists(): assert MANIFEST.read_bytes()==encoded, "Source file hash mismatch"
            TABLE.write_bytes(table)
            MANIFEST.write_bytes(encoded)
        if args.check:
            assert TABLE.read_bytes()==table,"Comparison table differs from proved native record content"
            assert MANIFEST.read_bytes()==encoded
        print("DIL HATA0: 4390 unique name/key records, 6 source languages, 26340 physical source records, JP missing; byte-exact UTF16BE/control/ruby; aliases preserved independently")
if __name__=="__main__": main()