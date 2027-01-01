"""Validate the one RNSE69 table against the original source-only SHA."""
from pathlib import Path
import csv,hashlib,argparse,io
GAME=Path(__file__).resolve().parent.parent
MASTER=GAME/"ceviri/RNSE69.csv"

SOURCE_SHA="20ab751486e4b0768b77ab9b8187b94f01d7a29fd6e755e0e474eaeccaa57249"
def read(path):
    with path.open(encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f)
        if not r.fieldnames or r.fieldnames[-1]!="TR":raise ValueError(f"{path}: bad fields")
        return r.fieldnames,list(r)
def source():
    fields,rows=read(MASTER)
    original=[dict(r,TR="") for r in rows]
    buf=io.StringIO(newline="")
    writer=csv.DictWriter(buf,fieldnames=fields);writer.writeheader();writer.writerows(original)
    if hashlib.sha256(buf.getvalue().encode("utf-8-sig")).hexdigest()!=SOURCE_SHA:raise ValueError("source fields changed")
    return fields,original

def collect(require_complete=False):
    fields,original=source()
    cols,rows=read(MASTER)
    if cols!=fields or len(rows)!=len(original):raise ValueError("table fields/count changed")
    for a,b in zip(original,rows):
        if any(a[k]!=b[k] for k in fields[:-1]):raise ValueError(f"source changed: {a['KEY']}")
        if require_complete and a["EN"] and not b["TR"]:raise ValueError(f"untranslated: {a['KEY']}")
    return rows

def csv_hashes():return {MASTER.name:hashlib.sha256(MASTER.read_bytes()).hexdigest()}
def main():
    ap=argparse.ArgumentParser();ap.parse_args()
    rows=collect()
    print("Records",len(rows),"Translated",sum(bool(r["TR"]) for r in rows))
if __name__=="__main__":main()

