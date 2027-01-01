"""Sürüme bağlı Riivolution ZIP paketleri. WBFS'ye yazmaz."""
from pathlib import Path
import argparse
import json
import shutil
import tempfile
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]


def filtered(xml, rev):
    game = xml.stem
    root = ET.parse(xml, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))).getroot()
    ident = root.find("id")
    if (ident is None or ident.get("game") not in (game[:3], game[:4])
            or ident.get("developer", game[4:]) != game[4:]
            or ident.get("version", str(rev)) != str(rev)
            or (ident.findall("region") and game[3] not in [r.get("type") for r in ident.findall("region")])):
        raise ValueError(f"{game}: uyumsuz kimlik veya sürüm")
    ident.set("game", game[:4])
    ident.set("developer", game[4:])
    ident.set("version", str(rev))
    if root.findall(".//folder"):
        raise ValueError(f"{game}: klasör eşlemesi ayrıca paketlenmeli")
    files = {}
    for node in root.findall("patch/file"):
        if ("offset" in node.attrib) != ("length" in node.attrib):
            raise ValueError(f"{game}: eksik offset/length")
        off = int(node.get("offset", "0"), 0)
        name = node.attrib["external"].lstrip("/")
        path = xml.parent / name
        if (off < 0 or off % 4 or not name.startswith(game + "/")
                or ".." in name.split("/") or "\\" in name
                or not path.resolve().is_relative_to((xml.parent / game).resolve())
                or not path.is_file()):
            raise ValueError(f"{game}: geçersiz konum veya dosya {name} ({off})")
        size = path.stat().st_size
        if not 0 < size < 2**32 or int(node.get("length", str(size)), 0) != size:
            raise ValueError(f"{game}: dosya boyutu {name}")
        files[name] = path
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), files


def package(xml, revision, out):
    data, files = filtered(xml, revision)
    zip_path = out / (xml.stem + ".zip")
    if zip_path.exists():
        raise FileExistsError(zip_path)
    with tempfile.TemporaryDirectory(dir=out) as td:
        tmp = Path(td) / zip_path.name
        with ZipFile(tmp, "w", ZIP_STORED) as z:
            z.writestr("riivolution/" + xml.name, data)
            for name, src in sorted(files.items()):
                z.write(src, "riivolution/" + name)
        with ZipFile(tmp) as z:
            if z.testzip() is not None or len(z.namelist()) != len(files) + 1:
                raise ValueError(f"{xml.stem}: ZIP doğrulanamadı")
        tmp.rename(zip_path)
    print(xml.stem, len(files), zip_path.stat().st_size, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--id", action="append")
    args = ap.parse_args()
    revs = json.loads(Path(__file__).with_name("disk_surumu.json").read_text("utf8"))
    xmls = {}
    for x in ROOT.glob("*/yama/riivolution/*.xml"):
        if x.stem in xmls:
            ap.error(f"Tekrarlanan XML: {x.stem}")
        xmls[x.stem] = x
    ids = sorted(set(args.id) if args.id else xmls)
    if not ids:
        ap.error("XML bulunamadı")
    for game in ids:
        if game not in xmls or game not in revs:
            ap.error(f"XML veya sürüm bulunamadı: {game}")
        if (args.out / (game + ".zip")).exists():
            ap.error(f"ZIP zaten var: {game}")
    args.out.mkdir(parents=True, exist_ok=True)
    needed = 0
    for game in ids:
        data, files = filtered(xmls[game], revs[game])
        needed += len(data) + sum(f.stat().st_size + 1024 for f in files.values()) + 4096
    if needed > shutil.disk_usage(args.out).free:
        raise SystemExit(f"Yetersiz boş alan. Yaklaşık {needed} bayt gerekli.")
    for game in ids:
        package(xmls[game], revs[game], args.out)


if __name__ == "__main__":
    main()

