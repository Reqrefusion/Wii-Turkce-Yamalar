#!/usr/bin/env python3
"""FlingSmash [R22P01] Türkçe yama üreticisi.
RFNA fontları RFNT'ye (ham I4 sheet) dönüştürülüp Türkçe glifler eklenir; 7 diyalog CSV'si
9 dil koduna da yazılır."""
from __future__ import annotations
import argparse, csv, re, os, sys, tempfile
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent; REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt")); sys.path.insert(0, str(REPO / "araclar")); sys.path.insert(0, str(OYUN / "araclar"))
import brfnt_tr, riivolution_xml, rfna_donustur
ID6 = "R22P01"
KAYNAK = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\R22P01\kaynak\DATA\files\event")
CEVIRI = OYUN / "ceviri" / "msbt"; YAMA = OYUN / "yama"
LANGS = ["en", "fr", "ge", "it", "jp", "sp", "ue", "uf", "us"]
FONTDIRS = ["font_ed", "font_ep", "font_op"]
FONTLAR = ["poko_0714.brfna", "poko_1003.brfna"]

def checked_payloads(source, translations):
    tr_files = sorted(translations.glob("*.en.csv"))
    if len(tr_files) != 7:
        raise ValueError("Expected seven dialogue CSV files")
    originals = sorted(source.glob("*.en.csv"))
    if [x.name for x in tr_files] != [x.name for x in originals]:
        raise ValueError("Dialogue source/file set mismatch")
    used = set()
    outputs = {}
    for f in tr_files:
        data = f.read_bytes()
        with f.open(encoding="utf-8",newline="") as fh:
            rows = list(csv.reader(fh))
        with (source/f.name).open(encoding="utf-8",newline="") as fh:
            original = list(csv.reader(fh))
        if len(rows)!=len(original):
            raise ValueError(f"{f.name}: row count")
        for i,(a,b) in enumerate(zip(original,rows)):
            if len(a)!=2 or len(b)!=2 or a[0]!=b[0]:
                raise ValueError(f"{f.name}: row {i}: group ID")
            if not b[1].strip() or re.findall(r"\{\{[^}]+\}\}",a[1])!=re.findall(r"\{\{[^}]+\}\}",b[1]):
                raise ValueError(f"{f.name}: row {i}: control token or blank")
            used.update(re.sub(r"\{\{[^}]+\}\}","",b[1]))
        env=riivolution_xml.disk_envanteri(ID6)
        for lang in LANGS:
            rel=Path("files/event")/f.name.replace(".en.csv",f".{lang}.csv")
            if "/"+rel.as_posix().removeprefix("files/") not in env.values():
                if rel.as_posix()!="files/event/ev_8-3tetumes.ue.csv":
                    raise ValueError(f"Unexpected missing disc target: {rel}")
                continue
            outputs[rel]=data
    used-=set("\r\n\t")
    for fd in FONTDIRS:
        for fn in FONTLAR:
            src=source/fd/"en"/fn
            rfnt=rfna_donustur.rfna_to_rfnt(src.read_bytes())
            original=brfnt_tr.Font(rfnt)
            yeni,rap=brfnt_tr.font_isle(rfnt,used)
            from font_work import apply
            yeni=apply(src.read_bytes(),rfnt,yeni)
            fixed=brfnt_tr.Font(yeni)
            if any(ord(k) not in fixed.cmap for k in "çÇğĞıİöÖşŞüÜ"):
                raise ValueError(f"{fd}/{fn}: missing Turkish glyph")
            for c in used:
                if ord(c) in original.cmap:
                    gid=original.cmap[ord(c)]
                    if fixed.cmap.get(ord(c))!=gid or fixed.matris(gid)!=original.matris(gid):
                        raise ValueError(f"{fd}/{fn}: used original glyph changed {c!r}")
            for lang in LANGS:
                outputs[Path("files/event")/fd/lang/fn]=yeni
    return outputs


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,default=KAYNAK)
    ap.add_argument("--translations",type=Path,default=CEVIRI)
    ap.add_argument("--output-dir",type=Path,default=YAMA)
    ap.add_argument("--validate-only",action="store_true")
    args=ap.parse_args()
    outputs=checked_payloads(args.source,args.translations)
    import ek_dil
    outputs.update(ek_dil.payloads(args.translations.parent/'ek_dil',args.source.parents[3]/'locale_audit/files',rfna_donustur,brfnt_tr))
    assert len(outputs)==125
    print("125 patch files checked")
    if args.validate_only:return
    dest=args.output_dir/"riivolution"/ID6
    existing={f.relative_to(dest) for f in dest.rglob("*") if f.is_file()}
    if existing-set(outputs):
        raise ValueError("Unexpected patch files; refusing to delete")
    for rel,data in outputs.items():
        target=dest/rel
        if target.is_file() and target.read_bytes()==data:continue
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=".fling-",suffix=".tmp",delete=False) as f:
            f.write(data);tmp=Path(f.name)
        try:os.replace(tmp,target)
        finally:
            if tmp.exists():tmp.unlink()
    riivolution_xml.uret(ID6,args.output_dir,"FlingSmash Türkçe Yama","araclar/yama_uret.py tarafından üretildi")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "R22P01")

if __name__=="__main__":
    main()
