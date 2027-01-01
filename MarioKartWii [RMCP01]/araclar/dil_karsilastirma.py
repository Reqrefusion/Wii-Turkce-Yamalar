#!/usr/bin/env python3
"""Export/verify editable multilingual BMG reference without altering canonical TR or patches."""
import argparse, csv, struct
from pathlib import Path
from dogrula import ROOT, TEMPLATES, yaz0, members, parse, decode_csv

LOCALES = {"E":"EN", "F":"FR", "G":"DE", "I":"IT", "S":"ES"}
FIELDS = ["ARC", "BMG", "INDEX", "MID1", "EN", "FR", "DE", "IT", "ES", "TR", "SOURCE_STATE"]
OUT = ROOT / "ceviri" / "dil_karsilastirma.csv"

def encode_native(raw):
    """Native controls/line endings in hex markers; ordinary text remains editable."""
    if raw is None: return ""
    buf=[]; text=bytearray(); i=0
    def flush():
        if text:
            try:
                s=bytes(text).decode("utf-16be")
                if "⟦" in s or "⟧" in s: raise ValueError()
                buf.append(s)
            except (UnicodeError, ValueError):
                buf.append("⟦"+bytes(text).hex().upper()+"⟧")
            text.clear()
    while i<len(raw):
        w=raw[i:i+2]; assert len(w)==2 and w!=b"\x00\x00"
        if w==b"\x00\x1a":
            n=raw[i+2]; assert n>=4 and n%2==0 and i+n<=len(raw)
            flush();buf.append("⟦"+raw[i:i+n].hex().upper()+"⟧");i+=n
        elif w in (b"\x00\x0a",b"\x00\x0d"):
            flush();buf.append("⟦"+w.hex().upper()+"⟧");i+=2
        else:text.extend(w);i+=2
    flush();s="".join(buf);assert decode_csv(s)==raw;return s

def state(x): return "N" if x is None else "E" if not x else "T"

def build(source):
    with (ROOT/"ceviri/messages.csv").open(encoding="utf-8-sig",newline="") as f:
        canonical={decode_csv(r["EN"]):decode_csv(r["TR"]) if r["TR"] else decode_csv(r["EN"]) for r in csv.DictReader(f)}
    result=[]; source_count=0
    for template,names in TEMPLATES.items():
        arcbase=template[:-5]; by={loc:members(yaz0((source/(arcbase+code+".szs")).read_bytes())) for code,loc in LOCALES.items()}
        for nm in names:
            parsed={loc:parse(m[nm]) for loc,m in by.items()}; _,inf,mid,en=parsed["EN"]
            assert struct.unpack_from(">H",mid,8)[0]==len(en) and 16+4*len(en)<=len(mid)
            for loc,p in parsed.items():assert p[1]==inf and p[2]==mid and len(p[3])==len(en),(template,nm,loc)
            for i,e in enumerate(en):
                rr={"ARC":template,"BMG":nm,"INDEX":str(i),"MID1":f"{struct.unpack_from('>I',mid,16+i*4)[0]:08X}"}
                states=[]
                for loc in LOCALES.values():
                    x=parsed[loc][3][i]; rr[loc]=encode_native(x);states.append(state(x));source_count+=1
                rr["TR"]=encode_native(canonical.get(e,e));rr["SOURCE_STATE"]="".join(states)
                result.append(rr)
    assert len(result)==1900 and source_count==9500
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source-ui",type=Path,default=Path.home()/"AppData/Local/Temp/opencode/wii/RMCP01/kaynak/DATA/files/Scene/UI");ap.add_argument("--write",action="store_true");args=ap.parse_args()
    rows=build(args.source_ui)
    if args.write:
        with OUT.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,FIELDS,lineterminator="\r\n");w.writeheader();w.writerows(rows)
    with OUT.open(encoding="utf-8-sig",newline="") as f:
        rd=csv.DictReader(f);assert rd.fieldnames==FIELDS;assert list(rd)==rows
    print("HATA 0: 1900 native BMG identities; 9500 source-language cells, 5 native language banks; canonical TR untouched.")
if __name__=="__main__":main()
