"""RB4P08 ordinary native MDT source language comparison, with non-UI structure only."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
import yama_uret as Y
import das_native as N
import das_dogrula as D
import extra_dogrula as E
G=Path(__file__).resolve().parents[1]
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv"
LOCS=("SLOT0_UNDECODED","EN","FR","DE","IT","ES")
ROWMAP={("core.das",6):{2,6,7,69,143,145,148,149,150,151,152,153,156,162,167,180},("core.das",23):set(range(10)),("core.das",24):set(range(14)),("memcard.das",1):set(range(61))}
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")
def native(slot,idx,decode):
    n=struct.unpack_from(">I",slot,4)[0];assert idx<n
    offsets=struct.unpack_from(">"+str(n)+"I",slot,8)
    a=offsets[idx];z=offsets[idx+1] if idx+1<n else len(slot);raw=slot[a:z]
    assert len(raw)%2==0
    words=list(struct.unpack(">"+str(len(raw)//2)+"H",raw));assert words[0]==0
    p=1;controls=[]
    while p<len(words) and words[p]!=1:
        v=words[p]
        if v in Y.CTRL:
            assert p+1<len(words);controls.append([p*2,raw[p*2:(p+2)*2].hex()]);p+=2
        else:
            if v<0x20:controls.append([p*2,raw[p*2:(p+1)*2].hex()])
            p+=1
    assert p<len(words) and words[p]==1 and not any(words[p+1:])
    assert struct.pack(">"+str(len(words))+"H",*words)==raw
    text=Y.metin_coz(slot[:4]+struct.pack(">II",1,12)+raw,0,1)[0] if decode else ""
    return {"row_index":idx,"slot_relative_offset":a,"byte_length":len(raw),"text_bytes_through_terminator":2*(p+1),"padding_bytes":len(raw)-2*(p+1),"raw_words_hex":raw.hex(),"raw_sha256":sha(raw),"controls_hex":j(controls),"text":text,"state":"active" if decode else "undecoded_native_glyphs"}
def slot_manifest(langs):
    return [{"slot":i,"label":LOCS[i],"bytes":len(s),"sha256":sha(s),"native_rows":struct.unpack_from(">I",s,4)[0]} for i,s in enumerate(langs)]
def create():
    kay=Y.kaynak_bul();src=N.source_dir(kay)
    m={"game":"RB4P08","scope":"ordinary save/display/options/disc interface only; Ada narrative, core member17 and other non-UI rows structure-only hashes/counts","identity":"same native member + row ordinal when locale row counts match; differing counts remain unaligned; no native ID guessed","locale_slots":dict(enumerate(LOCS)),"missing":["NL"],"sources":{}}
    canon={(r["file"],int(r["member"]),int(r["row"])):r for r in csv.DictReader((G/"ceviri/das_ui.csv").open(encoding="utf-8-sig",newline="")) if int(r["row"]) in ROWMAP.get((r["file"],int(r["member"])),set())}
    phys=[];rows=[]
    for name,member in N.TARGETS:
        b=(src/name).read_bytes();assert sha(b)==N.SOURCES[name][1]
        en_off,langs,meta=D.parse(b,member)
        m["sources"].setdefault("/Etc/"+name,{"source_sha256":sha(b),"bytes":len(b),"members":{}})["members"][str(member)]={"slots":slot_manifest(langs),"english_absolute_offset":en_off,"scope":"ordinary_selected" if (name,member) in ROWMAP else "structural_only"}
        if (name,member) not in ROWMAP:continue
        # known ordinary memory-save messages identify the five Western locale slots
        if name=="memcard.das":
            labels=[native(langs[i],1,True)["text"] for i in range(1,6)]
            assert labels[0].startswith("Failed to save data") and labels[1].startswith("Échec") and labels[2].startswith("Daten") and labels[3].startswith("Impossibile") and labels[4].startswith("No se ha")
        counts=[struct.unpack_from(">I",s,4)[0] for s in langs]
        selected=ROWMAP[(name,member)]
        assert sha(langs[1])==N.TARGETS[(name,member)][6]
        for i in sorted(selected):
            c=canon[(name,member,i)]
            en=native(langs[1],i,True);assert en["raw_sha256"]==c["raw_sha256"] and en["text"]==c["EN"]
            row={"file":name,"member":member,"native_row":i,"EN":c["EN"],"TR":c["TR"]}
            for k,(label,s) in enumerate(zip(LOCS,langs)):
                # Count mismatch cannot justify a guessed ordinal mapping. Preserve in physical corpus separately.
                if counts[k]!=counts[1]:
                    row[label+"_state"]="unaligned_count"
                    continue
                q=native(s,i,k!=0);row[label]=q["text"];row[label+"_state"]=q["state"]
                for a in ("slot_relative_offset","byte_length","raw_words_hex","controls_hex"):row[label+"_"+a]=q[a]
                phys.append({"file":name,"member":member,"locale_slot":k,"locale":label,"match_state":"same_count_ordinal",**q})
            rows.append(row)
        for k,(label,s) in enumerate(zip(LOCS,langs)):
            if counts[k]!=counts[1]:
                # Member 24 is verified ordinary display settings only; preserve all differing-count native rows separately.
                assert (name,member)==("core.das",24)
                for i in range(counts[k]):phys.append({"file":name,"member":member,"locale_slot":k,"locale":label,"match_state":"unaligned_count",**native(s,i,k!=0)})
    # Ada report is narrative; establish source member and all six locale slot identities/hashes without decoding text.
    p=kay/"files/SS/eng/ada_rep.dat";data=p.read_bytes();typ,members=E.dat(data);assert typ[1]==b"MDT\0"
    target=members[1];slots=E.langparts(target)
    # The previously stored canonical source metadata proves English native report slot; do not expose narrative.
    ada=[{k:r[k] for k in ("file","member","lang","row","source_sha256","raw_sha256")} for r in csv.DictReader((G/"ceviri/extra_ada.csv").open(encoding="utf-8-sig",newline=""))]
    assert len(ada)==25 and all(r["source_sha256"]==sha(target) and r["lang"]=="1" and int(r["member"])==1 for r in ada)
    offs=struct.unpack_from(">25I",slots[1],8)
    assert all(sha(slots[1][a:offs[i+1] if i+1<len(offs) else len(slots[1])])==r["raw_sha256"] for i,(a,r) in enumerate(zip(offs,ada)))
    m["sources"]["/SS/eng/ada_rep.dat"]={"source_sha256":sha(data),"bytes":len(data),"members":{"1":{"member_sha256":sha(target),"scope":"narrative_structural_only","slots":slot_manifest(slots),"EN_canonical_raw_sha_count":25}}}
    fields=["file","member","native_row","EN","TR"]
    for loc in LOCS:fields += ([loc] if loc!="EN" else [])+[loc+"_"+a for a in ("state","slot_relative_offset","byte_length","raw_words_hex","controls_hex")]
    m["counts"]={"selected_ordinary_EN_rows":len(rows),"physical_ordinary_source_rows":len(phys),"unaligned_count_physical_rows":sum(r["match_state"]=="unaligned_count" for r in phys),"raw_undecoded_slot0":sum(r["locale_slot"]==0 for r in phys),"ada_english_metadata_proven":25}
    return csv_bytes(fields,rows),csv_bytes(list(phys[0]),phys),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.export or a.check):ap.error("--export/--check")
    table,phys,manifest=create();files=((OUT,table),(PHYS,phys),(MAN,manifest))
    if a.export:
        if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
        for p,b in files:p.write_bytes(b)
    if a.check:
        for p,b in files:assert p.read_bytes()==b
    print("DIL HATA0 ordinary UI",json.loads(manifest)["counts"])
if __name__=="__main__":main()