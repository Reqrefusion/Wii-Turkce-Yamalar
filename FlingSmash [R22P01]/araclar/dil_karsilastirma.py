"""R22P01 native UTF-8 locale CSV group comparison. No patch writes."""
import argparse,collections,csv,hashlib,io,json,re,subprocess
from pathlib import Path
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/R22P01/locale_audit"
WBFS=Path(r"E:\wbfs\FlingSmash [R22P01]\R22P01.wbfs")
LOC=("en","fr","ge","it","jp","sp","ue","uf","us")
CONTROL=re.compile(r"\{\{[^}]+\}\}")
MAN=G/"ceviri/dil_kaynaklari.json"
TABLE=G/"ceviri/dil_karsilastirma.csv"
PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv"

def sha(b):return hashlib.sha256(b).hexdigest()
def j(value):return json.dumps(value,ensure_ascii=False,separators=(",",":"))

def parse(data):
    bom=data.startswith(b"\xef\xbb\xbf")
    body=data[3:] if bom else data
    text=body.decode("utf-8")
    assert text.encode("utf-8")==body
    lines=text.splitlines(keepends=True)
    rows=list(csv.reader(io.StringIO(text,newline=""),strict=True))
    assert len(lines)==len(rows)
    records=[];groups=collections.defaultdict(list);last=None;offset=3 if bom else 0
    for i,(line,row) in enumerate(zip(lines,rows)):
        assert len(row)==2 and list(csv.reader([line],strict=True))==[row]
        raw=line.encode("utf-8");assert data[offset:offset+len(raw)]==raw
        key,value=row
        if key.isdecimal():last=key;state="explicit_group"
        elif key: last=None;state="source_comment"
        else:state="continuation" if last is not None else "unbound_source"
        record={"row_index":i,"byte_offset":offset,"byte_length":len(raw),"raw_line_hex":raw.hex(),"native_key":key,"group_id":last if last is not None else "","record_state":state,"source_text":value,"controls_utf8":j([[len(value[:m.start()].encode("utf-8")),m.group().encode("utf-8").hex()] for m in CONTROL.finditer(value)])}
        offset+=len(raw);records.append(record)
        if last is not None:groups[last].append(record)
    assert (b"\xef\xbb\xbf" if bom else b"")+b"".join(bytes.fromhex(r["raw_line_hex"]) for r in records)==data
    return records,groups,bom

def csv_bytes(fields,records):
    buf=io.StringIO(newline="");w=csv.DictWriter(buf,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(records)
    return buf.getvalue().encode("utf-8-sig")

def create():
    manifest={"game":"R22P01","format":"native UTF-8 CSV (with/without BOM)","identity":"bank path and explicit inherited numeric native group ID; preserve differently split rows, no ordinal translation alignment","missing_language":"nl","files":{}}
    banks=collections.defaultdict(dict);physical=[]
    for p in sorted((ROOT/"files").rglob("*.csv")):
        name,lang,_=p.name.rsplit(".",2)
        assert lang in LOC
        fst="/"+p.relative_to(ROOT/"files").as_posix();bank=fst.rsplit(".",2)[0]
        data=p.read_bytes();recs,groups,bom=parse(data)
        banks[bank][lang]=(recs,groups)
        manifest["files"][fst]={"sha256":sha(data),"size":len(data),"BOM_utf8":bom,"physical_rows":len(recs),"groups":len(groups)}
        physical.extend({"bank":bank,"locale":lang,"fst":fst,**r} for r in recs)
    assert len(manifest["files"])==107 and len(banks)==13 and len(physical)==7274
    canonical={}
    for p in (G/"ceviri/msbt").glob("*.en.csv"):
        name=p.name.rsplit(".",2)[0]
        key="/event/"+name
        recs,groups,_=parse(p.read_bytes())
        enrecs=banks[key]["en"][0]
        assert len(recs)==len(enrecs)==len(banks[key]["en"][0])
        assert all(a["native_key"]==b["native_key"] and a["group_id"]==b["group_id"] for a,b in zip(recs,enrecs))
        canonical[key]=groups
    assert len(canonical)==7
    rows=[]
    for bank,langs in sorted(banks.items()):
        all_groups=set().union(*(set(v[1]) for v in langs.values()))
        missing_locales=[loc for loc in LOC if loc not in langs]+["nl"]
        manifest.setdefault("banks",{})[bank]={"missing_locales":missing_locales,"group_union":len(all_groups)}
        for group in sorted(all_groups,key=int):
            tr=canonical.get(bank,{}).get(group)
            row={"bank":bank,"native_group_id":group,"TR":j([r["source_text"] for r in tr]) if tr is not None else "","TR_state":"canonical" if tr is not None else "not_in_canonical","nl_state":"missing_locale"}
            for lang in LOC:
                r=langs.get(lang)
                if r is None: state="missing_locale";part=None
                else:
                    part=r[1].get(group)
                    state="active" if part is not None else "missing_group"
                row[lang]=j([v["source_text"] for v in part]) if part is not None else ""
                row[lang+"_state"]=state
                row[lang+"_row_indices"]=j([v["row_index"] for v in part]) if part is not None else ""
            rows.append(row)
    assert sum(r["TR_state"]=="canonical" for r in rows)==63
    manifest["counts"]={"physical":len(physical),"group_occurrences":sum(v["groups"] for v in manifest["files"].values()),"group_union":len(rows),"canonical_unique_bank_ids":63,"canonical_explicit_group_rows":92,"canonical_physical_rows":166}
    return csv_bytes(list(rows[0]),rows),csv_bytes(list(physical[0]),physical),(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=json.loads(MAN.read_text(encoding="utf-8"))["files"]
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        groups,physical,manifest=create()
        files=((TABLE,groups),(PHYS,physical),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"native source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0:",json.loads(manifest)["counts"],"107 source CSV, 13 banks, UTF-8 BOM/CRLF/raw lines exact")
if __name__=="__main__":main()