"""SJTP41 original LyN BF source locale comparison, no archive or media writes."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
from dogrula import abe_tablo,abe_oku,loc_oku
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/SJTP41/kaynak/DATA"
SRC=ROOT/"files/JD3BESTOF.bf"
WBFS=Path(r"E:\wbfs\Just Dance Best Of [SJTP41]\SJTP41.wbfs")
LOC={"FR":"17300219","EN":"1730021a","EN_VARIANT_1B":"1730021b","DE":"1730021c","IT":"1730021d","ES":"1730021e","EN_VARIANT_1F":"1730021f"}
AUX={"AUX_20":"17300220","AUX_21":"17300221"}
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv";AUXOUT=G/"ceviri/dil_karsilastirma_yardimci.csv"
TOKEN=re.compile(r"//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|\\.|#(?:[A-Z]{3})+|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")
def parse(data):
    secs=loc_oku(data);total={};rebuilt=bytearray();details=[]
    for i,s in enumerate(secs):
        start=s["start"];h=s["h"];count=len(s["recs"]);base=start+h+count*28+4
        assert len(rebuilt)==start
        # Whole native section roundtrip including record metadata and full string pool, not just visible texts.
        rebuilt+=struct.pack("<"+"I"*(h//4),*s["hdr"])
        rebuilt+=b"".join(struct.pack("<II",tag,off)+extra for tag,off,extra in s["recs"])
        rebuilt+=struct.pack("<I",s["units"])
        pool={};cursor=0
        for text in s["segs"]:
            raw=text.encode("utf-16-le")+bytes(2)
            assert raw==data[base+cursor:base+cursor+len(raw)]
            pool[cursor//2]=(text,raw);cursor+=len(raw);rebuilt+=raw
        assert cursor==s["units"]*2
        assert len({r[0] for r in s["recs"]})==count
        offsets=set()
        for k,(tag,off,extra) in enumerate(s["recs"]):
            if off==0xffffffff:
                value="";length=0;absolute="";ctrl="[]";state="inactive_no_offset"
            else:
                value,raw=pool[off];length=len(raw);absolute=base+off*2;offsets.add(off)
                ctrl=j([[len(value[:m.start()].encode("utf-16-le")),m.group().encode("utf-16-le").hex()] for m in TOKEN.finditer(value)])
                state="active" if value else "active_empty"
            total[(i,tag)]={"section":i,"native_tag":f"{tag:08x}","native_index":k,"record_offset":start+h+28*k,"pool_offset_units":off if off!=0xffffffff else "","absolute_text_offset":absolute,"byte_length":length,"native_record_metadata_hex":extra.hex(),"text":value,"state":state,"controls_utf16le":ctrl}
        assert offsets==set(pool),"unreferenced source pool data"
        details.append({"section":i,"header_hex":data[start:start+h].hex(),"records":count,"pool_units":s["units"],"pool_offset":base})
    assert bytes(rebuilt)==data
    return total,details

def create():
    raw=SRC.read_bytes();entries={e["ad"]:e for e in abe_tablo(raw)}
    m={"game":"SJTP41","format":"ABE BF/LZO, LyN 28-byte keyed rows UTF16LE NUL","identity":"native section + unique 32-bit tag; 7 locale banks have identical key sets; two auxiliary tables kept separate","missing":["NL","JP"],"archive":{"fst":"/JD3BESTOF.bf","sha256":sha(raw),"bytes":len(raw)},"members":{}}
    banks={};auxrows=[];phys=[]
    for lang,name in {**LOC,**AUX}.items():
        e=entries[name+".bin"];data=abe_oku(raw,e);r,sec=parse(data)
        m["members"][name]={"locale":lang,"kind":"auxiliary_reference" if lang in AUX else "source_locale","sha256":sha(data),"bytes":len(data),"archive_offset":e["off"],"archive_size":e["depo"],"sections":sec}
        output=[{"locale":lang,"member":name+".bin",**rec} for rec in r.values()]
        if lang in AUX:auxrows+=output
        else:banks[lang]=r;phys+=output
    base=banks["EN"];assert len(base)==3227 and all(set(v)==set(base) for v in banks.values())
    canon={(int(r["BOLUM"]),int(r["ID"],16)):r for r in csv.DictReader((G/"ceviri/localisation.csv").open(encoding="utf-8-sig",newline=""))}
    assert set(canon)==set(base)
    extras={(r["Dosya"],int(r["BOLUM"]),int(r["ID"],16)):r for r in csv.DictReader((G/"ceviri/ek_dosyalar.csv").open(encoding="utf-8-sig",newline=""))}
    assert len(extras)==37
    rows=[]
    for k,r in canon.items():
        b=base[k];assert r["EN"]==b["text"]
        row={"section":k[0],"native_tag":f"{k[1]:08x}","EN":r["EN"],"TR":r["TR"],"NL_state":"missing_locale","JP_state":"missing_locale"}
        for lang,bank in banks.items():
            x=bank[k];row[lang]=x["text"]
            for a in ("state","native_index","pool_offset_units","absolute_text_offset","byte_length","native_record_metadata_hex","controls_utf16le"):row[lang+"_"+a]=x[a]
            if lang.startswith("EN_VARIANT"):
                extra=extras.get((LOC[lang],*k))
                if extra:assert extra["EN"]==x["text"]
                row[lang+"_canonical_override_TR"]=extra["TR"] if extra else ""
        rows.append(row)
    assert len(phys)==3227*7 and len(auxrows)==276
    m["counts"]={"native_keys":3227,"physical_source":len(phys),"physical_auxiliary":len(auxrows),"canonical_variant_overrides":37}
    return csv_bytes(list(rows[0]),rows),csv_bytes(list(phys[0]),phys),csv_bytes(list(auxrows[0]),auxrows),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe"
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA","--files","+/files/JD3BESTOF.bf"],check=True)
    if a.export or a.check:
        table,physical,aux,manifest=create();files=((OUT,table),(PHYS,physical),(AUXOUT,aux),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0",json.loads(manifest)["counts"],"7 source tables +2 auxiliary, entire native decoded tables exact")
if __name__=="__main__":main()