"""S7DP52 XGSL source locale comparison, native column IDs and source-only EULA."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess,unicodedata
from dogrula import xlc
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/S7DP52/kaynak"
BANK=ROOT/"files/Data/localization"
WBFS=Path(r"E:\wbfs\Angry Birds Star Wars [S7DP52]\S7DP52.wbfs")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";LEGAL=G/"ceviri/dil_karsilastirma_eula.csv"
LOCS=(("EN",0),("FR",1),("DE",2),("IT",3),("ES",4),("PT",13),("AR",11),("RU",10))
TOKEN=re.compile(r"\{[^{}]+\}|%[0-9]*[a-zA-Z]|<[^<>]+>|\[[^\]]+\]|\]GNISSIM\[|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")
def parse(data):
    meta,columns=xlc(data);assert len(set(columns[0]))==len(columns[0])
    assert [struct.unpack_from("<I",data,36+8*i)[0] for i in range(8)]==[id for _,id in LOCS]
    offsets=[];pos=96;out=bytearray(data[:96])
    for col in columns:
        rr=[]
        for value in col:
            raw=value.encode("utf-16-le")+bytes(2);assert raw==data[pos:pos+len(raw)]
            controls=[[len(value[:m.start()].encode("utf-16-le")),m.group().encode("utf-16-le").hex()] for m in TOKEN.finditer(value)]
            rr.append((value,pos,len(raw),j(controls)));pos+=len(raw);out+=raw
        offsets.append(rr)
    assert bytes(out)==data
    return columns[0],offsets,sha(meta)
def state(value):
    if value in ("[MISSING]","]GNISSIM["):return "missing_marker"
    return "active" if value else "active_empty"
def create():
    m={"game":"S7DP52","format":"XGSL/native UTF16LE","identity":"unique native key column + exact native language ID, no orthography normalization (Arabic presentation forms retained)","language_ids":dict(LOCS),"missing_game_languages":["NL","JP"],"files":{}}
    rows=[];counts={}
    for stem in ("text_game","text_embedded"):
        p=BANK/(stem+".xlc");b=p.read_bytes();keys,data,meta=parse(b)
        canon=list(csv.DictReader((G/"ceviri"/(stem+".csv")).open(encoding="utf-8-sig",newline="")))
        assert keys==[r["KEY"] for r in canon] and len(keys)==len(canon)
        info={}
        for i,(r,key) in enumerate(zip(canon,keys)):
            assert r["EN"]==data[1][i][0]
            row={"bank":stem,"native_index":i,"native_key":key,"native_key_offset":data[0][i][1],"native_key_length":data[0][i][2],
                 "EN":r["EN"],"TR":r["TR"],"NL_state":"missing_locale","JP_state":"missing_locale"}
            for j0,(lang,langid) in enumerate(LOCS):
                v,off,length,ctrl=data[j0+1][i]
                row.update({lang:v,lang+"_ID":langid,lang+"_state":state(v),lang+"_offset":off,lang+"_length":length,lang+"_controls_utf16le":ctrl})
                c=info.setdefault(lang,{"active":0,"active_empty":0,"missing_marker":0})
                c[state(v)]+=1
            rows.append(row)
        counts[stem]=info
        # The two non-Latin source columns actually contain Arabic and Russian language values.
        if stem=="text_game":
            idx=keys.index("YES");ar=data[7][idx][0];ru=data[8][idx][0]
            assert any("ARABIC" in unicodedata.name(ch,"") for ch in ar) and any("CYRILLIC" in unicodedata.name(ch,"") for ch in ru)
        m["files"][f"/Data/localization/{p.name}"]={"sha256":sha(b),"bytes":len(b),"header_metadata_SHA256":meta,"source_rows":len(keys),"language_ids":dict(LOCS),"states":info}
    assert len(rows)==535
    legal=[]
    for lang,code in (("EN","en"),("FR","fr"),("DE","ge"),("IT","it"),("ES","sp")):
        p=BANK/f"eula_wii_{code}.txt";b=p.read_bytes()
        assert b.startswith(b"\xef\xbb\xbf");text=b.decode("utf-8-sig");assert b"\xef\xbb\xbf"+text.encode("utf-8")==b
        legal.append({"source_language":lang,"fst":f"/Data/localization/{p.name}","codec":"utf-8-sig","BOM":True,"CRLF":b.count(b"\r\n"),"LF":b.count(b"\n"),"bytes":len(b),"source_text":text,"SHA256":sha(b),"state":"source_only_legal"})
        m["files"][f"/Data/localization/{p.name}"]={"sha256":sha(b),"bytes":len(b),"codec":"utf-8-sig","source_only":True}
    m["counts"]={"native_keys":535,"physical_game_cells":535*8,"eula_sources":len(legal),"states":counts}
    return csv_bytes(list(rows[0]),rows),csv_bytes(list(legal[0]),legal),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        table,legal,manifest=create();files=((OUT,table),(LEGAL,legal),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0",json.loads(manifest)["counts"],"native XGSL/EULA byte exact")
if __name__=="__main__":main()