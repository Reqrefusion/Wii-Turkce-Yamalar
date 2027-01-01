#!/usr/bin/env python3
"""Read-only checks for the reproducible native graphics/font toolchain."""
import argparse, hashlib, importlib.metadata as metadata, json, os, sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument("--font-dir",type=Path,default=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts");a=p.parse_args()
    m=json.loads(Path(__file__).with_name("font_manifest.json").read_text(encoding="utf-8"));errors=[]
    if sys.version.split()[0]!=m["python"]:errors.append(f"Python: {sys.version.split()[0]} != {m['python']}")
    for name,expected in m["packages"].items():
        try:actual=metadata.version(name)
        except metadata.PackageNotFoundError:actual="missing"
        if actual!=expected:errors.append(f"{name}: {actual} != {expected}")
    fonts={f.name.lower():f for f in a.font_dir.iterdir() if f.is_file()} if a.font_dir.is_dir() else {}
    for row in m["fonts"]:
        f=fonts.get(row["name"])
        if f is None:errors.append(f"missing font: {row['name']}");continue
        b=f.read_bytes()
        if len(b)!=row["bytes"] or hashlib.sha256(b).hexdigest()!=row["sha256"]:errors.append(f"different font: {row['name']}")
    for err in errors:print("HATA",err)
    print(f"HATA {len(errors)}: {len(m['packages'])} packages, {len(m['fonts'])} font fingerprints, Python baseline {m['python']}")
    return int(bool(errors))
if __name__=="__main__":raise SystemExit(main())
