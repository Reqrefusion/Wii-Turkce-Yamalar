#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Super Mario Galaxy 2 [SB4P01] Türkçe yama üreticisi.

- Metin: LocalizeData/Eu*/MessageData/*.arc (RARC; 2 tanesi Yaz0) içindeki
  .msbt dosyaları (MsgStdBn, çoğunlukla UTF-16BE, TXT2 bölümü). ceviri/msbt_tr.csv
  ile TXT2 yeniden yazılır; LBL1/ATR1/TSY1 bölümleri korunur.
- Font: LocalizeData/Eu*/LayoutData/Font.arc (Yaz0 + RARC) içindeki
  MessageFont26.brfnt (RFNT, I4) fontuna brfnt_tr ile ğ, Ğ, ı, İ, ş, Ş eklenir.
- Çıktı: yama/riivolution/SB4P01/files/... + SB4P01.xml
"""
from __future__ import annotations

import collections
import csv
import os
import re
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
import brfnt_tr  # noqa: E402
import msbt_arac as MA  # noqa: E402
from glif_varliklari import Inputs  # noqa: E402

ID6 = "SB4P01"
TEMP = Path.home() / "AppData/Local/Temp"
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "files"
CSV = OYUN / "ceviri" / "msbt_tr.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
DILLER = ["EuEnglish", "EuFrench", "EuGerman", "EuItalian", "EuSpanish", "EuDutch"]
TOK = re.compile(r"⟦MSBT:[0-9A-F]+⟧")


# ---------------------------------------------------------------- Yaz0
def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray()
    p = 0x10
    while len(out) < n:
        fl = b[p]
        p += 1
        for i in range(8):
            if len(out) >= n:
                break
            if fl & (0x80 >> i):
                out.append(b[p])
                p += 1
            else:
                a, bb = b[p], b[p + 1]
                p += 2
                d = ((a & 0xF) << 8) | bb
                ln = a >> 4
                if ln == 0:
                    ln = b[p] + 0x12
                    p += 1
                else:
                    ln += 2
                for _ in range(ln):
                    out.append(out[-d - 1])
    return bytes(out)


def yaz0_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]
        p += len(parca)
        fl = 0
        for i in range(len(parca)):
            fl |= 0x80 >> i
        out.append(fl)
        out += parca
    return bytes(out)


# ---------------------------------------------------------------- RARC
def rarc_ayir(d: bytes):
    if d[:4] != b"RARC":
        raise ValueError("RARC değil")
    data_off = 0x20 + struct.unpack_from(">I", d, 0x0C)[0]
    num_nodes, node_off, num_entries, entry_off, str_size, str_off = struct.unpack_from(">IIIIII", d, 0x20)
    entry_abs = 0x20 + entry_off
    str_abs = 0x20 + str_off

    def cstr(o):
        e = d.index(b"\x00", str_abs + o)
        return d[str_abs + o:e].decode("latin1")

    ents = []
    for i in range(num_entries):
        idx, h, fl, name_ofs, doff, size, unk = struct.unpack_from(">HHHHIII", d, entry_abs + i * 20)
        ents.append({"i": i, "idx": idx, "flags": fl, "name": cstr(name_ofs),
                     "doff": doff, "size": size, "data": d[data_off + doff:data_off + doff + size]})
    return data_off, entry_abs, ents


def rarc_yenile(d: bytes, repl: dict) -> bytes:
    data_off, entry_abs, ents = rarc_ayir(d)
    body = bytearray(d[:data_off])
    newdata = bytearray()
    cur = 0
    files = sorted((e for e in ents if e["idx"] != 0xFFFF), key=lambda e: e["doff"])
    for e in files:
        pad = (-cur) & 0x1F
        if pad:
            newdata += b"\x00" * pad
            cur += pad
        veri = repl.get(e["name"], e["data"])
        struct.pack_into(">II", body, entry_abs + e["i"] * 20 + 8, cur, len(veri))
        newdata += veri
        cur += len(veri)
    pad = (-cur) & 0x1F
    if pad:
        newdata += b"\x00" * pad
    total = data_off + len(newdata)
    struct.pack_into(">I", body, 0x04, total)
    struct.pack_into(">I", body, 0x10, len(newdata))
    struct.pack_into(">I", body, 0x14, len(newdata))
    return bytes(body) + bytes(newdata)


# ---------------------------------------------------------------- Ana
def csv_indeksle(satirlar):
    veri = collections.defaultdict(dict)
    for r in satirlar:
        key = (r["ARC"], r["MSBT"])
        idx = int(r["IDX"])
        if idx in veri[key]:
            raise ValueError(f"Yinelenen CSV kaydı: {key}[{idx}]")
        if TOK.findall(r["EN"]) != TOK.findall(r["TR"]):
            raise ValueError(f"Kontrol sırası değişti: {key}[{idx}]")
        veri[key][idx] = (r["EN"], r["TR"])
    return veri


def msbt_meta(m):
    return (m.endian, m.kodlama, m.etiketler,
            m.veri[:0x12] + m.veri[0x16:0x20],
            [(b.magic, b.ham) for b in m.bolumler if b.magic != "TXT2"])


def xml_uret(output_dir, source, packed):
    """Riivolution disc paths are FST-relative; WIT's files/ is not a disc directory."""
    from xml.sax.saxutils import escape
    import xml.etree.ElementTree as ET
    data = ['<?xml version="1.0" encoding="UTF-8"?>', '<wiidisc version="1" root="/riivolution">',
            '  <id game="SB4P" />', '  <options>',
            '    <section name="Super Mario Galaxy 2 Türkçe Yama">',
            '      <option name="Türkçe yama" id="tr_yama" default="1">',
            '        <choice name="Açık"><patch id="tr_patch" /></choice>',
            '      </option>', '    </section>', '  </options>', '  <patch id="tr_patch">',
            '    <!-- Türkçe MSBT ve MessageFont26 Türkçe glifleri -->']
    for target in sorted(packed):
        rel = target.relative_to(output_dir / "files")
        disc = Path("LocalizeData") / rel
        if not (source / disc).is_file():
            raise ValueError(f"Diskte bulunamadı: {disc}")
        data.append(f'    <file disc="/{escape(disc.as_posix())}" external="{ID6}/files/{escape(rel.as_posix())}" />')
    data += ['  </patch>', '</wiidisc>']
    xml = "\n".join(data) + "\n"
    parsed = ET.fromstring(xml)
    if len(parsed.findall(".//file")) != len(packed):
        raise ValueError("XML dosya eşleşmesi hatalı")
    path = output_dir.parent / f"{ID6}.xml"
    path.write_text(xml, encoding="utf-8")
    return path


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=KAYNAK)
    ap.add_argument("--csv", type=Path, default=CSV)
    ap.add_argument("--output-dir", type=Path, default=RI_KLASOR)
    ap.add_argument("--text-only", action="store_true", help="Font ve XML dosyaları korunur")
    args = ap.parse_args()
    lok = args.source / "LocalizeData"
    files = args.output_dir / "files"
    if not (lok / "EuEnglish" / "MessageData").is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {lok}")

    # --- CSV oku: (ARC, MSBT) -> {IDX: (EN, TR)}
    with args.csv.open(encoding="utf-8-sig", newline="") as f:
        satirlar = list(csv.DictReader(f))
    veri = csv_indeksle(satirlar)
    print(f"CSV: {len(satirlar)} satır, {len(veri)} msbt kaydı")

    kullanilan: set[str] = set()
    for r in satirlar:
        for ch in TOK.sub("", r["TR"]):
            if ch not in "\r\n":
                kullanilan.add(ch)
    print(f"TR metinlerinde {len(kullanilan)} tekil karakter")

    # Build all outputs before touching the scoped destinations. Never remove
    # existing user-generated files or font/XML in text-only mode.
    packed = {}
    glyph_inputs = None if args.text_only else Inputs()
    meta_cache = {}

    # msbt önbelleği: (arc, msbt) -> yeni msbt baytları (tüm diller aynı TR'yi kullanır)
    msbt_cache: dict[tuple[str, str], bytes] = {}
    degisen_arc = 0
    toplam_arc = 0

    for dil in DILLER:
        md = lok / dil / "MessageData"
        font_arc = lok / dil / "LayoutData" / "Font.arc"
        if not md.is_dir() or (not args.text_only and not font_arc.is_file()):
            raise SystemExit(f"Kaynak eksik: {dil}")
        for arc_yol in sorted(md.glob("*.arc")):
            ad = arc_yol.name
            ham = arc_yol.read_bytes()
            sik = ham[:4] == b"Yaz0"
            d = yaz0_ac(ham) if sik else ham
            if d[:4] != b"RARC":
                raise ValueError(f"RARC değil: {arc_yol}")
            _doff, _eabs, ents = rarc_ayir(d)
            repl: dict[str, bytes] = {}
            for e in ents:
                if e["idx"] == 0xFFFF:
                    continue
                if not e["name"].lower().endswith(".msbt"):
                    continue
                anahtar = (ad, e["name"])
                if anahtar in msbt_cache:
                    loc = MA.ayristir(e["data"], e["name"])
                    if msbt_meta(loc) != meta_cache[anahtar]:
                        raise ValueError(f"{dil}: MSBT etiket/header/metadata uyuşmuyor: {anahtar}")
                    repl[e["name"]] = msbt_cache[anahtar]
                    continue
                if anahtar not in veri:
                    # CSV'ye girmeyen msbt (ör. Layout_GameOver.msbt) mesajsız olmalı
                    m0 = MA.ayristir(e["data"], e["name"])
                    if m0.metinler_ham:
                        raise ValueError(f"CSV'de msbt yok ama mesajı var: {anahtar}")
                    repl[e["name"]] = e["data"]
                    continue
                rows = veri[anahtar]
                m = MA.ayristir(e["data"], e["name"])
                orij = [MA.ham_metin(h, m.endian, m.kodlama) for h in m.metinler_ham]
                if set(rows) != set(range(len(orij))):
                    raise ValueError(f"{anahtar}: MSBT {len(orij)} mesaj, CSV {len(rows)} satır")
                yeni: list[str] = []
                for i, o in enumerate(orij):
                    en, tr = rows[i]
                    # CSV'deki EN ile kaynak metin birebir uyuşmalı (yanlış eşleşme koruması)
                    if en != o:
                        raise ValueError(f"{anahtar}[{i}] EN uyuşmuyor:\n  CSV: {en[:60]!r}\n  MSBT: {o[:60]!r}")
                    if not o.strip():
                        yeni.append(tr if tr.strip() else o)
                    else:
                        if not tr.strip():
                            raise ValueError(f"{anahtar}[{i}] boş TR")
                        yeni.append(tr)
                yeni_b = MA.kur(m, yeni)
                # doğrula: token imzaları ve düz metin
                m2 = MA.ayristir(yeni_b, e["name"])
                if len(m2.metinler_ham) != len(m.metinler_ham):
                    raise ValueError(f"{anahtar}: mesaj sayısı değişti")
                for i, (h1, h2) in enumerate(zip(m.metinler_ham, m2.metinler_ham)):
                    t1 = MA.ham_metin(h1, m.endian, m.kodlama)
                    t2 = MA.ham_metin(h2, m2.endian, m2.kodlama)
                    if TOK.findall(t1) != TOK.findall(t2):
                        raise ValueError(f"{anahtar}[{i}]: token imzası değişti")
                    if t2 != yeni[i]:
                        raise ValueError(f"{anahtar}[{i}]: geri okuma uyuşmuyor")
                if msbt_meta(m) != msbt_meta(m2):
                    raise ValueError(f"{anahtar}: TXT2 dışı bölüm değişti")
                msbt_cache[anahtar] = yeni_b
                meta_cache[anahtar] = msbt_meta(m)
                repl[e["name"]] = yeni_b
            if not repl:
                continue
            yeni_d = rarc_yenile(d, repl)
            cikti = yaz0_sik(yeni_d) if sik else yeni_d
            hedef = files / dil / "MessageData" / ad
            packed[hedef] = cikti
            degisen_arc += 1
            toplam_arc += 1
        if args.text_only:
            continue
        # --- Font.arc: MessageFont26.brfnt
        fham = font_arc.read_bytes()
        fsik = fham[:4] == b"Yaz0"
        fd = yaz0_ac(fham) if fsik else fham
        _doff, _eabs, fents = rarc_ayir(fd)
        frepl: dict[str, bytes] = {}
        for e in fents:
            if e["idx"] == 0xFFFF:
                continue
            if e["name"] != "MessageFont26.brfnt":
                continue
            orij_font = brfnt_tr.Font(e["data"])
            korunan = kullanilan | {chr(c) for c in orij_font.cmap if 0xE000 <= c <= 0xF8FF}
            yeni_f, rapor = glyph_inputs.apply(dil, fham, e["data"], korunan)
            f = brfnt_tr.Font(yeni_f)
            eksik = sorted(c for c in korunan if ord(c) not in f.cmap)
            if eksik:
                raise RuntimeError(f"{dil} MessageFont26 eksik karakter: {eksik}")
            frepl[e["name"]] = yeni_f
            print(f"  font {dil}/MessageFont26: {len(e['data'])} -> {len(yeni_f)} bayt, "
                  f"cmap {len(f.cmap)}, {len(rapor['glifler'])} glif eklendi")
        if len(frepl) != 1:
            raise RuntimeError(f"{dil}: MessageFont26 bulunamadı")
        yeni_fd = rarc_yenile(fd, frepl)
        fcikti = yaz0_sik(yeni_fd) if fsik else yeni_fd
        packed[files / dil / "LayoutData" / "Font.arc"] = fcikti

    if glyph_inputs is not None:
        glyph_inputs.finish()
    if set(msbt_cache) != set(veri):
        raise ValueError("CSV'de kaynakta olmayan MSBT anahtarı var")
    for target, content in packed.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    if not args.text_only and args.output_dir.resolve() == RI_KLASOR.resolve():
        xml_uret(args.output_dir, args.source, packed)
    dosyalar = sorted(p for p in args.output_dir.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar)
    print(f"{len(msbt_cache)} farklı MSBT Türkçe; {len(dosyalar)} dosya, "
          f"{toplam / 1024 / 1024:.2f} MB -> {args.output_dir}")


if __name__ == "__main__":
    main()
