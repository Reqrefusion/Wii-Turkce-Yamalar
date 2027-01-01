# -*- coding: utf-8 -*-
"""SJDX41 bağımsız doğrulama: JD3.bf (ABE) + 7 yerelleştirme tablosu + CSV + XML.

Denetlenenler:
  * Kaynak ve yamalı JD3.bf dosya tabloları: 2021 girdi, aynı ad/sıra.
  * Değişen 7 dosya dışındaki 2014 girdinin ham/sıkıştırılmış baytları aynı,
    boyutları aynı; tüm ofsetler 4 bayt hizalı ve sınır içinde.
  * 7 dosyanın her biri 9 bölüm; bölüm başlığı boyut formülleri tutuyor;
    kayıt tag'leri CSV ile birebir; havuz ofsetleri dize başlarını gösteriyor;
    EN kaynak dosyayla, TR CSV ile birebir; boş çeviri yok.
  * CSV belirteç imzası (//, /tag/, %i, [..], {..}, *, özel simgeler) korunmuş
    (NBSP → normal boşluk normalizasyonu serbest).
  * Riivolution XML tek dosya (/files/JD3.bf) bildiriyor.
"""
import collections
import csv
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from yama_uret import (BigFile, LOC_DOSYALARI, loc_sec_parse, loc_strings, KAYNAK)  # noqa: E402

CSV = OYUN / "ceviri" / "localisation.csv"
YAMA = OYUN / "yama"
RI = YAMA / "riivolution" / "SJDX41"
XML = YAMA / "riivolution" / "SJDX41.xml"
DST = RI / "files" / "JD3.bf"
hata = []


def chk(c, m):
    if not c:
        hata.append(m)


rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
chk(len(rows) == 3157, f"CSV satır {len(rows)}")
tag2tr, tag2en, tag2sec = {}, {}, {}
for r in rows:
    tag = int(r["ID"], 16)
    chk(tag not in tag2tr, f"CSV yinelenen tag {r['ID']}")
    tag2tr[tag] = r["TR"]
    tag2en[tag] = r["EN"]
    tag2sec[tag] = int(r["BOLUM"])
    chk(bool(r["TR"]) or not r["EN"], f"boş TR {r['ID']}")

TOK = re.compile(r"//|/[A-Za-z0-9.]+/|%[0-9.]*[sdifx]|\[[^\]\n]*\]|\{[^}\n]*\}|\*+|"
                 r"[\u221a\u2248\u25ca\u03c0\u2021\u2030\u00a4\u00b0\u00a9\u2019]|\\.|#(?:[A-Z]{3})+")
tokhat = []
for r in rows:
    if r["EN"] is None:
        continue
    a = collections.Counter(TOK.findall(r["EN"].replace("\u00a0", " ")))
    b = collections.Counter(TOK.findall(r["TR"].replace("\u00a0", " ")))
    if a != b:
        tokhat.append((r["ID"], dict(a - b), dict(b - a)))
chk(not tokhat, f"belirteç imzası farkı: {tokhat[:5]}")

import font_dogrula, ui_native
dst_bytes = DST.read_bytes()
base_ui = ui_native.verify(dst_bytes,BigFile,loc_sec_parse,loc_strings)
ui_rows, ui_updates = ui_native.load()
updates = ui_native.effective_updates(ui_rows, ui_updates)
base_tr = tag2tr.copy()
tag2tr.update(updates)
snapshot = not KAYNAK.is_file() or "--font-only" in sys.argv
if snapshot:
    sb, _ = font_dogrula.verify_snapshot(base_ui, BigFile)
    db = BigFile(dst_bytes)
    src_bytes = sb.b
else:
    src_bytes = KAYNAK.read_bytes()
    sb, db = BigFile(src_bytes), BigFile(dst_bytes)
    sm, dm = ({e["nm"]: e for e in p.files} for p in (sb, db))
    font_dogrula.verify_pair(sb.read(sm["fff19953.bin"]), sb.read(sm["fef19953.bin"]),
                            db.read(dm["fff19953.bin"]), db.read(dm["fef19953.bin"]))
chk(len(sb.files) == len(db.files) == 2021, "BF girdi sayısı")
chk(sb.data_start == db.data_start, "BF veri başlangıcı")
# dosya tablosu kayıtlarında ofset alanları değişir; diğer her şey aynı olmalı
degisen = set(font_dogrula.TARGET) | set(LOC_DOSYALARI)
n_changed = 0
for i, (a, c) in enumerate(zip(sb.files, db.files)):
    chk(a["nm"] == c["nm"], f"BF ad {i} {a['nm']} != {c['nm']}")
    chk(a["rec"] == c["rec"], f"BF kayıt konumu {a['nm']}")
    chk(c["off"] % 4 == 0, f"hizalama {c['nm']}")
    chk(c["off"] + c["encap"] <= len(dst_bytes), f"sınır {c['nm']}")
    if a["nm"] in degisen:
        n_changed += 1
        hdr = struct.unpack_from("<4I", dst_bytes, c["off"])
        chk(hdr[3] == 2, f"tip {a['nm']} {hdr}")
        chk(hdr[0] == hdr[1] == c["size"] and hdr[2] == 0, f"motor başlığı {a['nm']}")
        chk(c["encap"] == 32 + c["size"], f"encap {a['nm']}")
        chk(dst_bytes[c["off"] + 16:c["off"] + 32] == b"\xaa" * 12 + b"\xff" * 4, f"başlık dolgusu {a['nm']}")
    else:
        ra = src_bytes[a["off"]:a["off"] + a["encap"]]
        rc = dst_bytes[c["off"]:c["off"] + c["encap"]]
        chk(a["encap"] == c["encap"] and a["size"] == c["size"], f"boyut değişti {a['nm']}")
        chk(ra == rc, f"bayt değişti {a['nm']}")
        # kayıt başlığındaki ofset alanları dışındaki baytlar aynı
        ka = src_bytes[a["rec"]:a["rec"] + 0x58] + src_bytes[a["rec"] + 0x60:a["rec"] + 0x68] + src_bytes[a["rec"] + 0x70:a["rec"] + 200]
        kc = dst_bytes[c["rec"]:c["rec"] + 0x58] + dst_bytes[c["rec"] + 0x60:c["rec"] + 0x68] + dst_bytes[c["rec"] + 0x70:c["rec"] + 200]
        chk(ka == kc, f"BF kayıt alanları {a['nm']}")
chk(n_changed == 9, f"değişen dosya {n_changed}")

# ---- yerelleştirme tabloları
smap = {e["nm"]: e for e in sb.files}
dmap = {e["nm"]: e for e in db.files}
en_secs = loc_sec_parse(sb.read(smap["5ecab2f1.bin"]))
en_map = loc_strings(en_secs)
chk(len(en_map) == 3157, "EN tag sayısı")
chk(all((en_map[t] or "") == ((base_tr if snapshot else tag2en)[t] or "") for t in en_map), "CSV baseline/source mismatch")
for fn in LOC_DOSYALARI:
    if not snapshot:
        original_table = sb.read(smap[fn])
        original_values = loc_strings(loc_sec_parse(original_table))
        proof = __import__('json').loads((OYUN/'araclar/protected_source.json').read_text(encoding='utf8'))
        chk(__import__('hashlib').sha256(original_table).hexdigest()==proof['tables'][fn]['source_table_sha256'], f'{fn} original source table SHA')
        chk(all((original_values[k] or '')==tag2tr[k] for k in original_values if tag2sec[k] in (1,2,7,8)), f'{fn} protected original mismatch')
    raw = db.read(dmap[fn])
    secs = loc_sec_parse(raw)
    chk(len(secs) == 9, f"{fn} bölüm sayısı {len(secs)}")
    total = 0
    for si, s in enumerate(secs):
        cnt = len(s["recs"])
        total += cnt
        size = s["end"] - s["start"]
        h = s["hdr"]
        if len(h) == 6:
            chk(h[0] == len(raw) - 4, f"{fn} b0 [0]")
            chk(h[2] == size - 12 and h[3] == size + 0x138, f"{fn} b{si} boyut alanları")
        elif len(h) == 5:
            chk(h[1] == size - 8 and h[2] == h[1] + 8 * cnt - 4, f"{fn} b{si} boyut alanları")
        elif len(h) == 7:
            chk(h[3] == size - 0x10 and h[4] == h[3] + 3236, f"{fn} b{si} boyut alanları")
        else:
            chk(False, f"{fn} b{si} başlık uzunluğu")
        vi = {5: 3, 6: 4, 7: 5}.get(len(h))
        chk(vi is not None and h[vi] == 4, f"{fn} b{si} sürüm alanı")
        # havuzdan dize başları
        starts = set()
        off = 0
        for part in s["pool"].split("\0")[:-1]:
            starts.add(off)
            off += len(part) + 1
        chk(off == len(s["pool"]), f"{fn} b{si} havuz sonu")
        seen_tags = []
        for tag, val in s["recs"]:
            seen_tags.append(tag)
            chk(tag in tag2tr and tag2sec[tag] == si, f"{fn} b{si} tag {tag:08x}")
            if val == 0xffffffff:
                chk(tag == 0xe0802094, f"{fn} b{si} beklenmeyen boş kayıt {tag:08x}")
                continue
            chk(val in starts, f"{fn} b{si} ofset dize başı değil {tag:08x}")
            st = s["pool"][val:].split("\0")[0]
            chk(st == tag2tr[tag], f"{fn} {tag:08x} TR uyuşmuyor: {st[:25]!r} != {tag2tr[tag][:25]!r}")
        chk(len(set(seen_tags)) == len(seen_tags), f"{fn} b{si} yinelenen tag")
    chk(total == 3157, f"{fn} tag toplamı {total}")
    print(f"{fn}: {len(raw)} bayt, 9 bölüm, {total} dize")

# ---- XML
root = ET.parse(XML).getroot()
chk(root.find(".//id").get("game") == "SJDX", "XML game id")
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file())
xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import strap,strap_dogrula
from home_extra import HASHES as EXTRA_HASHES
from home_extra_dogrula import verify as verify_extra
expected={"JD3.bf"}|{strap.PREFIX+n for n in strap.NAMES}|set(EXTRA_HASHES)
verify_extra(RI/"files")
chk(dosyalar == xml_dosyalar == sorted("SJDX41/files/"+x for x in expected), f"XML dosyalar {xml_dosyalar}")
chk({e.get("disc") for e in root.findall(".//file")}=={"/"+x for x in expected}, "XML disc")
strap_dogrula.verify_all(RI/"files")
chk(len(dst_bytes) == DST.stat().st_size, "JD3.bf boyut")

# ---- özet
print(f"BF: {len(sb.files)} entries; changed {n_changed}; {len(sb.files)-n_changed} other entries byte exact; mode={'baseline font+UI' if snapshot else 'full original'}")
print(f"JD3.bf: {len(src_bytes)} -> {len(dst_bytes)} bayt")
print(f"CSV: {len(rows)} satır; çevrilen {sum(1 for t in tag2en if tag2en[t] != tag2tr[t])}; belirteç farkı {len(tokhat)}")
print(f"XML: {xml_dosyalar}")
print("HATA", len(hata))
for x in hata[:20]:
    print(" -", x)
sys.exit(1 if hata else 0)
