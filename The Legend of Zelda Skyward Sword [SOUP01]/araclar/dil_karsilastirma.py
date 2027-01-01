"""SOUP01 source-language comparison, read-only native proof; --write emits only sidecar CSV."""
from pathlib import Path
import argparse,csv,io,collections
from yama_uret import OYUN,K,ARCLAR,CSV,msbt_arac as M
from dogrula import archive
LOCALE=Path.home()/"AppData/Local/Temp/opencode/wii/SOUP01/locale_source/files/EU/Object"
OUT=OYUN/"ceviri/dil_karsilastirma.csv"
LANGS={"en_GB":"EN","fr_FR":"FR","de_DE":"DE","it_IT":"IT","es_ES":"ES"}
FIELDS=["anahtar","ARC","MSBT","LABEL","IDX","EN","FR","DE","IT","ES"]
def collect(src):
    data={};members=set()
    for arc in ARCLAR:
        p=src/(arc+".arc");assert p.is_file(),p
        _,files=archive(p.read_bytes())
        for name,b in files.items():
            if not name.endswith(".msbt"):continue
            assert (arc,name) not in members;members.add((arc,name))
            m=M.ayristir(b,name);assert len(m.etiketler)==len(m.metinler_ham)
            for i,(lab,raw) in enumerate(zip(m.etiketler,m.metinler_ham)):
                key=Path(name).stem+"|"+lab;assert key not in data
                text=M.ham_metin(raw,m.endian,m.kodlama)
                assert M.metin_ham(text,m.endian,m.kodlama)==raw,(arc,name,i)
                data[key]=(arc+".arc",name,lab,i,text)
    assert len(members)==80 and len(data)==7707
    return data

def build(locale_root):
    rows=list(csv.DictReader(CSV.open(encoding="utf-8-sig",newline="")));assert list(rows[0])==["anahtar","EN","TR"] and len(rows)==7707
    native={};master={r["anahtar"]:r for r in rows};assert len(master)==len(rows)
    for lang,col in LANGS.items():
        native[col]=collect((K/"Object" if col=="EN" else locale_root)/lang)
        assert set(native[col])==set(master)
        print(col,len(native[col]),"native keys",flush=True)
    reference=native["EN"]
    out=[]
    for r in rows:
        key=r["anahtar"];a,p,lab,i,en=reference[key];assert en==r["EN"]
        x=dict(anahtar=key,ARC=a,MSBT=p,LABEL=lab,IDX=i,EN=en)
        for col in ("FR","DE","IT","ES"):
            e=native[col][key];assert e[:4]==reference[key][:4],(col,key);x[col]=e[4]
        out.append(x)
    q=io.StringIO(newline="");w=csv.DictWriter(q,fieldnames=FIELDS,lineterminator="\r\n");w.writeheader();w.writerows(out)
    b=q.getvalue().encode("utf-8-sig")
    reread=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")));assert len(reread)==len(out)
    for a,z in zip(out,reread):assert {k:str(v) for k,v in a.items()}==z
    return b

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--locale-source",type=Path,default=LOCALE);ap.add_argument("--write",action="store_true");a=ap.parse_args()
    b=build(a.locale_source)
    if a.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
    print("HATA 0: 7707 keys, 30828 source language values, native raw/control exact")
if __name__=="__main__":main()
