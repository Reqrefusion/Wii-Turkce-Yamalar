"""SX3P01 source-language comparison; --write emits only sidecar CSV."""
from pathlib import Path
import argparse,csv,io,collections
import yama_uret as y
LOCALE=Path.home()/"AppData/Local/Temp/opencode/wii/SX3P01/locale_source/files"
OUT=y.OYUN/"ceviri/dil_karsilastirma.csv"
LANGS={"ENG":"EN","FRE":"FR","GER":"DE","ITA":"IT","SPA":"ES","JPN":"JP"}
MASTER=y.CEVIRI/"SX3P01.csv"
def collect(root,lang,fst):
    files={p.relative_to(root).as_posix() for p in root.rglob("*.msbt") if f"/{lang}/" in p.relative_to(root).as_posix()}
    want={p for p in fst if f"/{lang}/" in p};assert files==want,(lang,want-files,files-want)
    out={};members={};fixed=0
    for rel in sorted(files):
        m,_=y.msbt_arac.dosya_oku(root/rel);assert len(m.etiketler)==len(m.metinler_ham) and m.endian==">" and m.kodlama==1
        neutral=rel.replace(f"/{lang}/","/{LANG}/");assert neutral not in members;members[neutral]=tuple(m.etiketler)
        for i,(label,raw) in enumerate(zip(m.etiketler,m.metinler_ham)):
            k=(neutral,label,i);assert k not in out
            t=y.msbt_arac.ham_metin(raw,m.endian,m.kodlama)
            if y.msbt_arac.metin_ham(t,m.endian,m.kodlama)!=raw:
                # Existing generic CSV normalizes CRLF; retain literal CR and LF escapes exactly for the six Japanese source titles.
                t=t.replace("\\n","\\r\\n");fixed+=1
            assert y.msbt_arac.metin_ham(t,m.endian,m.kodlama)==raw,(lang,rel,label,i)
            out[k]=t
    print(lang,len(files),"files",len(out),"rows",fixed,"CRLF preserved",flush=True)
    assert len(files)==(1724 if lang=="JPN" else 1722)
    assert len(out)==(5265 if lang=="JPN" else 5255)
    assert fixed==(6 if lang=="JPN" else 0)
    return out,members

def build(loc):
    rows=list(csv.DictReader(MASTER.open(encoding="utf-8-sig",newline="")));assert len(rows)==5255 and list(rows[0])==["dosya","anahtar","EN","TR"]
    fst={x.strip().removeprefix("DATA/files/") for x in (y.REPO/"raporlar/dosya-listeleri/SX3P01.txt").read_text(encoding="utf-8-sig").splitlines() if x.strip().startswith("DATA/files/") and x.strip().endswith(".msbt")}
    data={};members={}
    for lang,col in LANGS.items():
        data[col],members[col]=collect(y.KAYNAK/"DATA/files" if col=="EN" else loc,lang,fst)
    en=data["EN"]
    for c in ("FR","DE","IT","ES"):assert set(data[c])==set(en) and members[c]==members["EN"]
    assert set(en)<=set(data["JP"]) and len(set(data["JP"])-set(en))==10
    assert all(members["JP"][k]==v for k,v in members["EN"].items())
    enindex={(a,b):i for a,b,i in en};assert len(enindex)==len(en)
    ordering=[];used=set()
    for j,r in enumerate(rows):
        rel=r["dosya"].replace("/ENG/","/{LANG}/");k=(rel,r["anahtar"],enindex[(rel,r["anahtar"])])
        assert k not in used and en[k]==r["EN"];used.add(k);ordering.append((k,j))
    assert used==set(en)
    ordering.extend((k,"") for k in sorted(set(data["JP"])-used))
    result=[]
    for k,j in ordering:
        p,label,i=k;row=dict(KEY_PATH=p,LABEL=label,IDX=i,EN_MASTER_IDX=j,PRESENT="|".join(c for c in LANGS.values() if k in data[c]))
        for c in LANGS.values():row[c]=data[c].get(k,"")
        result.append(row)
    assert len(result)==5265 and sum(r["PRESENT"]=="JP" for r in result)==10
    q=io.StringIO(newline="");w=csv.DictWriter(q,fieldnames=list(result[0]),lineterminator="\r\n");w.writeheader();w.writerows(result);b=q.getvalue().encode("utf-8-sig")
    readback=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")));assert len(result)==len(readback)
    for x,z in zip(result,readback):assert {k:str(v) for k,v in x.items()}==z
    return b

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--locale-source",type=Path,default=LOCALE);ap.add_argument("--write",action="store_true");a=ap.parse_args();b=build(a.locale_source)
    if a.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
    print("HATA 0: 5265 physical rows, 26285 additional locale values, 10 JP-only, UTF16/control raw exact")
if __name__=="__main__":main()
