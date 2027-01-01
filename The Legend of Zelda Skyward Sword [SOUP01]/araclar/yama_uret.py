#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Legend of Zelda: Skyward Sword [SOUP01] Türkçe yama üreticisi (en_GB)."""
from __future__ import annotations
import csv, hashlib, os, re, struct, subprocess, sys, tempfile
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
import brfnt_tr, riivolution_xml, msbt_arac  # noqa: E402

ID6 = "SOUP01"
WBFS = Path(r"E:\wbfs\The Legend of Zelda Skyward Sword [SOUP01]\SOUP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
K = Path.home() / "AppData/Local/Temp/opencode/wii/SOUP01/kaynak/DATA/files/EU"
CSV = OYUN / "ceviri" / "msbt" / "SOUP01.csv"
YAMA = OYUN / "yama"
ARCLAR = ["0-Common", "1-Town", "2-Forest", "3-Mountain", "4-Desert", "5-CenterField"]
FONTLAR = ["normal_00.brfnt", "normal_02.brfnt"]


def arc_yenile(b: bytes, yeni: dict[str, bytes]) -> bytes:
    root = struct.unpack_from(">I", b, 4)[0]
    n = struct.unpack_from(">I", b, root + 8)[0]
    base = root + n * 12
    data_off = struct.unpack_from(">I", b, 8)[0] if False else None
    # header: root_off, hdr_size, data_off (bytes 4,8,12)
    data_off = struct.unpack_from(">I", b, 0x0C)[0]
    out = bytearray(b[:data_off])
    cur = data_off
    blob = bytearray()
    for i in range(n):
        p = root + 12 * i
        typ = b[p]
        if typ != 0:
            continue
        no = int.from_bytes(b[p + 1:p + 4], "big")
        name = b[base + no:b.find(b"\0", base + no)].decode("latin1")
        do, sz = struct.unpack_from(">II", b, p + 4)
        d = yeni.get(name, b[do:do + sz])
        struct.pack_into(">II", out, p + 4, cur, len(d))
        blob += d
        cur += len(d)
        pad = (-cur) & 0x1F
        blob += b"\0" * pad
        cur += pad
    return bytes(out) + bytes(blob)


def main() -> int:
    csv_hash = hashlib.sha256(CSV.read_bytes()).digest()
    rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    row_map = {r["anahtar"]: r for r in rows}
    if len(row_map) != len(rows):
        raise RuntimeError("CSV anahtarları tekrar ediyor")
    seen = set()
    source_hashes = {}
    tag = re.compile(r"⟦MSBT:[0-9A-F]+⟧")
    hedef = YAMA / "riivolution" / ID6
    yaz = hedef
    ciktilar = {}
    kul = set()
    for r in rows:
        rendered = r["TR"] if r["TR"].strip() else r["EN"]
        kul.update(tag.sub("", rendered).replace("\\n", "").replace("\\r", ""))
    kul.update(chr(c) for c in range(0x20, 0x7F))
    toplam = cev = 0
    for ad in ARCLAR:
        p = K / "Object" / "en_GB" / (ad + ".arc")
        b = p.read_bytes()
        source_hashes[p] = hashlib.sha256(b).digest()
        root = struct.unpack_from(">I", b, 4)[0]
        n = struct.unpack_from(">I", b, root + 8)[0]
        base = root + n * 12
        yeni = {}
        for i in range(n):
            pp = root + 12 * i
            if b[pp] != 0:
                continue
            no = int.from_bytes(b[pp + 1:pp + 4], "big")
            name = b[base + no:b.find(b"\0", base + no)].decode("latin1")
            if not name.endswith(".msbt"):
                continue
            do, sz = struct.unpack_from(">II", b, pp + 4)
            m = msbt_arac.ayristir(b[do:do + sz])
            key = name[:-5]
            yeni_metin = []
            for lab, h in zip(m.etiketler, m.metinler_ham):
                en = msbt_arac.ham_metin(h, m.endian, m.kodlama)
                rowkey = f"{key}|{lab}"
                if rowkey in seen or rowkey not in row_map or row_map[rowkey]["EN"] != en:
                    raise RuntimeError(f"Kaynak/CSV uyuşmazlığı: {rowkey}")
                seen.add(rowkey)
                tr = row_map[rowkey]["TR"]
                if tr.strip() and (tag.findall(en) != tag.findall(tr) or en.count("\\n") != tr.count("\\n") or en.count("\\r") != tr.count("\\r")):
                    raise RuntimeError(f"Kontrol/satır sonu uyuşmazlığı: {rowkey}")
                if tr.strip():
                    cev += 1
                    yeni_metin.append(tr)
                else:
                    yeni_metin.append(en)
                toplam += 1
            veri = msbt_arac.kur(m, yeni_metin)
            m2 = msbt_arac.ayristir(veri)
            if m2.etiketler != m.etiketler:
                raise RuntimeError(f"{ad}/{name}: etiketler değişti")
            yeni[name] = veri
        yeni_arc = arc_yenile(b, yeni)
        o = yaz / "Object" / "en_GB" / (ad + ".arc") if False else yaz / "files" / "EU" / "Object" / "en_GB" / (ad + ".arc")
        ciktilar[o] = yeni_arc
    if seen != set(row_map):
        raise RuntimeError("CSV kaynak kapsamı eksik")
    for fn in FONTLAR:
        fp = K / "Font" / "en_GB" / fn
        d = fp.read_bytes()
        source_hashes[fp] = hashlib.sha256(d).digest()
        y, rap = brfnt_tr.font_isle(d, kul | {chr(0xFF1A)})  # Kaynak fontun geniş iki nokta yuvasını koru.
        from font_assets import apply as apply_font_assets
        y = apply_font_assets(fn, d, y)
        f = brfnt_tr.Font(y)
        eksik = [hex(ord(c)) for c in kul if ord(c) not in f.cmap and c not in "\r\n\t\u200b"]
        print(fn, "cmap", len(f.cmap), "eksik", eksik[:8])
        o = yaz / "files" / "EU" / "Font" / "en_GB" / fn
        ciktilar[o] = y
    import arayuz_kaynak
    arayuz_kaynak.ensure(sys.modules[__name__])
    import zelda_ui
    for rel, data in zelda_ui.generate(OYUN,K).items():
        ciktilar[yaz/'files'/rel] = data
    if hashlib.sha256(CSV.read_bytes()).digest() != csv_hash:
        raise RuntimeError("CSV üretim sırasında değişti; tekrar çalıştırın")
    if any(hashlib.sha256(p.read_bytes()).digest() != h for p,h in source_hashes.items()):
        raise RuntimeError("Kaynak dosya üretim sırasında değişti")
    import klavye_etiket
    for rel, payload, _ in klavye_etiket.parts(K.parents[3]):
        ciktilar[yaz/rel] = payload
    fazla = [q for q in hedef.rglob("*") if q.is_file() and q not in ciktilar]
    if fazla:
        raise RuntimeError(f"Beklenmeyen dosya, silinmedi: {fazla}")
    for o, veri in ciktilar.items():
        if o.is_file() and o.read_bytes() == veri:
            continue
        o.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=o.parent, delete=False) as h:
            h.write(veri)
            temp = Path(h.name)
        try:
            os.replace(temp, o)
        finally:
            if temp.exists():
                temp.unlink()
    xml = klavye_etiket.xml_write(YAMA)
    print("kayıt", toplam, "çevrilen", cev, "XML", xml)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
