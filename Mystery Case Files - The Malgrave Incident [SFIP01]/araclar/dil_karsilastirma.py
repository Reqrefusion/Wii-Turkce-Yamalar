"""SFIP01 actual source language comparison, MSBT UTF8 and legacy fixture corpus."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess,xml.etree.ElementTree as ET
from dogrula import read,signature,LANGS
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/SFIP01/locale_audit"
BANK=ROOT/"files/Scripts/common/UI"
WBFS=Path(r"E:\wbfs\Mystery Case Files - The Malgrave Incident [SFIP01]\SFIP01.wbfs")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";LEG=G/"ceviri/dil_karsilastirma_legacy.csv"
TOKEN=re.compile(r"\\n|\\(?!n)|[@~*]|XX|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(v):return json.dumps(v,ensure_ascii=False,separators=(",",":"))
def u(b,p):return struct.unpack_from(">I",b,p)[0]

def msbt(data):
    sections,names,vals=read(data)
    rawtxt=sections[b"TXT2"][1];n=u(rawtxt,0)
    offsets=[u(rawtxt,4+i*4) for i in range(n)]+[len(rawtxt)]
    table=struct.pack(">I",n)+struct.pack(f">{n}I",*offsets[:-1])
    payload=table+b"".join(v.encode("utf-8")+bytes(1) for v in vals)
    assert payload==rawtxt
    # Whole-file byte-exact proof: preserve section native headers/padding and TXT2 reconstruction.
    end=32;out=bytearray(data[:32]);text_base=None
    for tag,(raw,body) in sections.items():
        if tag==b"TXT2":
            text_base=end+16
            out+=raw[:16]+payload+raw[16+len(body):]
        else:out+=raw
        end+=len(raw)
    assert bytes(out)==data and text_base is not None
    info=[]
    for i,v in enumerate(vals):
        a,z=offsets[i:i+2]
        assert data[text_base+a:text_base+z]==v.encode("utf-8")+bytes(1)
        controls=[[len(v[:m.start()].encode("utf-8")),m.group().encode("utf-8").hex()] for m in TOKEN.finditer(v)]
        info.append((v,text_base+a,z-a,j(controls)))
    return names,info,{k.decode("ascii"):sha(v[0]) for k,v in sections.items()}

def csv_bytes(fields,rows):
    o=io.StringIO(newline="");w=csv.DictWriter(o,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return o.getvalue().encode("utf-8-sig")

def create():
    m={"game":"SFIP01","main_format":"MSBT UTF8","identity":"same unique ASCII LBL1 names and TXT2 index vector across all 10 locale banks","legacy":"separate test/example string corpus, not merged with gameplay; XML/STR IDs independent; XMB schema only","missing_main_locales":["Chinese","Korean","Portuguese"],"files":{}}
    corp={}
    def add(p,b,end):
        m["files"][f"/Scripts/common/UI/{p.name}"]={"sha256":sha(b),"size":len(b),**end}
    for lang in LANGS:
        p=BANK/f"Strings_{lang}.msbt";data=p.read_bytes();names,rows,sec=msbt(data)
        corp[lang]=(names,rows)
        add(p,data,{"records":len(rows),"nonempty":sum(bool(r[0]) for r in rows),"section_SHA":sec})
    en=corp["US_English"];assert all(v[0]==en[0] for v in corp.values())
    canon=list(csv.DictReader((G/"ceviri/msbt/Strings.csv").open(encoding="utf-8-sig",newline="")))
    assert len(canon)==2425
    rows=[]
    for i,r in enumerate(canon):
        assert r["anahtar"]==en[0][i] and r["EN"]==en[1][i][0]
        row={"native_index":i,"native_LBL1":r["anahtar"],"EN":r["EN"],"TR":r["TR"]}
        for lang,(names,values) in corp.items():
            value,off,length,ctrl=values[i]
            row.update({lang:value,lang+"_state":"active" if value else "active_empty",lang+"_offset":off,lang+"_length":length,lang+"_controls_utf8":ctrl})
        rows.append(row)
    table=csv_bytes(list(rows[0]),rows)
    legacy=[]
    for p in sorted(BANK.glob("*.str")):
        b=p.read_bytes();magic,lang,unknown_a,unknown_b,n=struct.unpack_from(">5I",b)
        assert magic==0xe762375a and n in (0,3)
        base=24+8*n;assert u(b,20+8*n)==len(b)-base
        refs=list(struct.iter_unpack(">II",b[20:20+8*n]))
        offsets=sorted(x[1] for x in refs);assert not offsets or offsets[0]==0
        spans={}
        for off,z in zip(offsets,offsets[1:]+[len(b)-base]):
            raw=b[base+off:base+z];assert raw[-1:]==bytes(1) and bytes(1) not in raw[:-1]
            text=raw[:-1].decode("utf-8");assert text.encode("utf-8")+bytes(1)==raw
            spans[off]=(text,raw)
        assert b[:base]+b"".join(spans[x][1] for x in offsets)==b
        add(p,b,{"format":"legacy STR","language_id":lang,"ids":[f"{k:08x}" for k,_ in refs],"empty_bank":not bool(n),"raw_hex":b.hex()})
        for i,(k,off) in enumerate(refs):
            val,raw=spans[off]
            legacy.append({"format":"STR","file":p.name,"locale":p.stem.removeprefix("Strings_"),"native_ID":f"{k:08x}","index":i,"state":"active" if val else "active_empty","source_text":val,"offset":base+off,"length":len(raw),"raw_utf8_hex":raw.hex()})
        if not refs:legacy.append({"format":"STR","file":p.name,"locale":p.stem.removeprefix("Strings_"),"native_ID":"","index":"","state":"empty_bank","source_text":"","offset":"","length":"","raw_utf8_hex":""})
    p=BANK/"Strings.xml";b=p.read_bytes();root=ET.fromstring(b)
    assert root.tag=="StringTable"
    add(p,b,{"format":"legacy XML","raw_hex":b.hex()})
    for i,entry in enumerate(root):
        assert entry.tag=="String" and "ID" in entry.attrib
        for element in entry:
            text=element.text or ""
            legacy.append({"format":"XML","file":p.name,"locale":element.tag,"native_ID":entry.attrib["ID"],"index":i,"state":"active" if text else "active_empty","source_text":text,"offset":"","length":"","raw_utf8_hex":text.encode("utf-8").hex()})
    p=BANK/"Strings.xmb";b=p.read_bytes();n=struct.unpack_from("<I",b)[0]
    strings=b[4:4+n].split(bytes(1))
    assert all(x.decode("ascii") for x in strings if x)
    add(p,b,{"format":"legacy XMB schema","raw_hex":b.hex(),"schema_names":[x.decode("ascii") for x in strings if x]})
    assert len(m["files"])==17
    m["counts"]={"native_labels":len(rows),"physical_main":len(rows)*len(corp),"filled":sum(v["nonempty"] for v in m["files"].values() if "nonempty" in v),"legacy_rows":len(legacy)}
    return table,csv_bytes(list(legacy[0]),legacy),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        table,legacy,manifest=create();files=((OUT,table),(LEG,legacy),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0",json.loads(manifest)["counts"],"10 MSBT whole-file byte-exact +7 original legacy fixture source files")
if __name__=="__main__":main()