#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Just Dance 2014 [SJOP41] Türkçe yama üreticisi.

Metin: DATA/files/BundleLogic_WII.ipk (UbiArt IPK v5, big-endian) içindeki
  enginedata/localisation/localisation.loc8. Yerelleştirme biçimi:
  u32 dil sayısı, u32 bilinmeyen, u32 dize sayısı; ilk dil bölümü hemen
  ardından (u32 id, u32 uzunluk, UTF-8 dize) kayıtları gelir; sonraki her
  dil bölümü u32 dil kimliği + u32 kayıt sayısı + kayıtlar. 11 dil vardır;
  her biri aynı 3795 kimliği içerir. ceviri/localisation.csv (ID, EN, TR)
  ile tüm dillerin dizeleri İngilizce kaynaktan çevrilen Türkçe ile
  değiştirilir. IPK yeniden paketlenir (dosyalar ham; ofset/boyut güncellenir).

Font: DATA/files/WiiFontEU.brfnt (RFNT; FINF/TGLP/CWDH/CMAP; 189 kod, ASCII +
  Latin-1). Ç, ç, Ö, ö, Ü, ü ve ı yoktu (ı dahil değil). Eksik ğ, Ğ, ı, İ, ş, Ş
  için kullanılmayan 6 Latin-1 glifi yeniden kullanılır; glifler taban
  harflerden türetilir (brfnt_tr.turkce_glifler), metrikler taban harften
  kopyalanır ve RFNT sonuna yeni bir CMAP (method 1) bloğu eklenerek bu 6
  kod noktası gliflere bağlanır.

Çıktı: yama/riivolution/SJOP41.xml + BundleLogic_WII.ipk + WiiFontEU.brfnt
  = 3 dosya.
"""
from __future__ import annotations

import csv
import os
import argparse
import re
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import brfnt_kapsama as BK  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "SJOP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
CSV = OYUN / "ceviri" / "localisation.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
IPK = KAYNAK / "BundleLogic_WII.ipk"
FONT = KAYNAK / "WiiFontEU.brfnt"


# ================================================================ IPK
def ipk_oku(b: bytes):
    magic, ver, plat, base, n = struct.unpack_from(">5I", b, 0)
    if magic != 0x50EC12BA:
        raise ValueError("IPK değil")
    p = 0x30
    ents = []
    for i in range(n):
        flag, size, zsize, ts, off = struct.unpack_from(">IIIQQ", b, p)
        p += 28
        extra = b""
        if flag == 2:
            extra = b[p:p + 8]
            p += 8
        nlen = struct.unpack_from(">I", b, p)[0]
        p += 4
        s1 = b[p:p + nlen]
        p += nlen
        plen = struct.unpack_from(">I", b, p)[0]
        p += 4
        s2 = b[p:p + plen]
        p += plen
        crc, u2 = struct.unpack_from(">II", b, p)
        p += 8
        ents.append({"flag": flag, "size": size, "zsize": zsize, "ts": ts, "rel": off,
                     "extra": extra, "s1": s1, "s2": s2, "crc": crc, "u2": u2})
    if p != base:
        raise ValueError(("IPK tablo sonu", hex(p), hex(base)))
    return {"ver": ver, "plat": plat, "base": base, "ents": ents, "header": b[:0x30]}


def ipk_yaz(b: bytes, info, yeni_ad: str, yeni_veri: bytes):
    ents = info["ents"]
    data = bytearray()
    rel = 0
    out_ents = []
    matched = 0
    for e in ents:
        ad = (e["s1"] + b"/" + e["s2"]).decode("utf-8", "replace")
        target = ad == yeni_ad or ad.endswith("/" + yeni_ad)
        if target:
            matched += 1
            veri = yeni_veri
        else:
            veri = b[info["base"] + e["rel"]: info["base"] + e["rel"] + (e["zsize"] or e["size"])]
            if len(veri) != (e["zsize"] or e["size"]):
                raise ValueError("IPK veri kısa")
        ne = dict(e)
        ne["rel"] = rel
        if target:
            ne["size"] = len(veri)
            ne["zsize"] = 0
        rel += len(veri)
        data += veri
        out_ents.append(ne)
    if matched != 1:
        raise ValueError(f"Expected exactly one IPK target, got {matched}")
    out = bytearray(info["header"])
    for e in out_ents:
        out += struct.pack(">IIIQQ", e["flag"], e["size"], e["zsize"], e["ts"], e["rel"])
        if e["flag"] == 2:
            out += e["extra"]
        out += struct.pack(">I", len(e["s1"])) + e["s1"]
        out += struct.pack(">I", len(e["s2"])) + e["s2"]
        out += struct.pack(">II", e["crc"], e["u2"])
    if len(out) != info["base"]:
        raise ValueError(("IPK tablo boyu değişti", len(out), info["base"]))
    out += data
    return bytes(out)


# ================================================================ LOC8
def loc8_oku(b: bytes):
    nlang, unk, nent = struct.unpack_from(">3I", b, 0)
    p = 12
    secs = []
    for li in range(nlang):
        if li == 0:
            lid, cnt = 0, nent
        else:
            lid, cnt = struct.unpack_from(">II", b, p)
            p += 8
        entries = []
        for k in range(cnt):
            eid, ln = struct.unpack_from(">II", b, p)
            p += 8
            raw = b[p:p + ln]
            if len(raw) != ln:
                raise ValueError("Truncated LOC8 entry")
            p += ln
            entries.append((eid, raw))
        secs.append((lid, entries))
    return nlang, nent, secs, b[p:]


def loc8_yaz(nlang, nent, secs, tail, ceviri: dict[int, bytes], *, unk=0):
    out = bytearray(struct.pack(">3I", nlang, unk, nent))
    for i, (lid, entries) in enumerate(secs):
        if i:
            out += struct.pack(">II", lid, len(entries))
        for eid, raw in entries:
            s = ceviri.get(eid, raw)
            out += struct.pack(">II", eid, len(s)) + s
    out += tail
    return bytes(out)


# ================================================================ Font
def font_turkce(b: bytes, kullanilan: set[int]) -> bytes:
    f = brfnt_tr.Font(b)
    tr_kod = {"ğ": 0x011F, "Ğ": 0x011E, "ı": 0x0131, "İ": 0x0130, "ş": 0x015F, "Ş": 0x015E}
    if all(k in f.cmap for k in tr_kod.values()):
        return b
    mats = brfnt_tr.turkce_glifler(f)
    # kullanılmayan Latin-1 kodlarından 6 donor seç
    kaynak_gid = {f.gid(ch) for ch in "gGisSI"}
    aday = []
    for kod, gid in f.cmap.items():
        if kod < 0xA1 or gid in kaynak_gid or kod in kullanilan or kod in tr_kod.values():
            continue
        if chr(kod) in "çÇöÖüÜ":
            continue
        aday.append((kod, gid))
    aday.sort()
    if len(aday) < 6:
        raise ValueError(f"Yeterli donor yok ({len(aday)})")
    sec = aday[:6]
    for (kod, gid), tr in zip(sec, ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]):
        f.metrik_yaz(gid, f.metrik(f.gid(brfnt_tr.KAYNAK[tr])))
        f.matris_yaz(gid, mats[tr])
    f.f[f.ptr:f.ptr + len(f.tex)] = f.tex
    # eski son CMAP bloğuna next pointer, sona yeni CMAP method1 bloğu
    cmap_off = f.cmap_bloklari[-1][0]
    eski_uzunluk = len(f.f)
    yeni_blok = eski_uzunluk
    payload = yeni_blok + 8
    struct.pack_into(">I", f.f, cmap_off + 16, payload)
    first, last = 0x011E, 0x015F
    cnt = last - first + 1
    blok = bytearray(b"CMAP")
    blok += struct.pack(">IHHHHI", 20 + 2 * cnt, first, last, 1, 0, 0)
    hedef = {ord(tr): gid for (kod, gid), tr in zip(sec, ["ğ", "Ğ", "ı", "İ", "ş", "Ş"])}
    for c in range(first, last + 1):
        blok += struct.pack(">H", hedef.get(c, 0xFFFF))
    f.f += blok
    struct.pack_into(">I", f.f, 8, len(f.f))
    # RFNT file header counts real blocks, including the appended CMAP.
    assert struct.unpack_from(">H", b, 14)[0] == len(f.bl)
    struct.pack_into(">H", f.f, 14, len(f.bl) + 1)
    from font_varliklari import apply
    return apply(b, bytes(f.f), kullanilan)


# ================================================================ Ana
TOKEN = re.compile(r'\[(?:C|var|icon|color|font):[^\]\r\n]*\]|#[A-Z0-9]{3}|%[0-9.]*[sdif]|\\[nrt]|[\u0001-\u0008\u000e-\u001f\ue000-\uf8ff½¤π§√Þ‰]')


def verify_text(eid, source, translated):
    if source and not translated.strip():
        raise ValueError(f"Missing translation at {eid:08X}")
    if TOKEN.findall(source) != TOKEN.findall(translated):
        raise ValueError(f"Control token mismatch at {eid:08X}")
    if re.findall(r"\r\n|\r|\n", source) != re.findall(r"\r\n|\r|\n", translated):
        raise ValueError(f"Line ending mismatch at {eid:08X}")
    original = re.sub(r"^(?:#[A-Z0-9]{3})*", "", source)
    replacement = re.sub(r"^(?:#[A-Z0-9]{3})*", "", translated)
    if original.startswith(("aA", "bB")) and not replacement.startswith(original[:2]):
        raise ValueError(f"Credit formatting mismatch at {eid:08X}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-files", type=Path, default=KAYNAK)
    parser.add_argument("--csv", type=Path, default=CSV)
    parser.add_argument("--output-dir", type=Path, default=OYUN / "yama")
    parser.add_argument("--validate-only", action="store_true",
                        help="Validate and rebuild in memory without writing files")
    args = parser.parse_args()
    IPK = args.source_files / "BundleLogic_WII.ipk"
    FONT = args.source_files / "WiiFontEU.brfnt"
    YAMA = args.output_dir
    RI_KLASOR = YAMA / "riivolution" / ID6
    FILES = RI_KLASOR / "files"
    if not IPK.is_file() or not FONT.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with args.csv.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    # ID -> TR (İngilizce kaynaktan); tekil EN->TR de aynı sonucu verir
    eng_by_id = {}
    tr_by_id = {}
    for r in rows:
        eid = int(r["ID"], 16)
        if eid in eng_by_id:
            raise ValueError(f"Duplicate ID {eid:08X}")
        verify_text(eid, r["EN"], r["TR"])
        eng_by_id[eid] = r["EN"]
        tr_by_id[eid] = r["TR"]
    print(f"CSV: {len(rows)} kayıt")
    used = set()
    for s in tr_by_id.values():
        used.update(ord(ch) for ch in s)

    # --- loc8 + ipk
    ipk_b = IPK.read_bytes()
    info = ipk_oku(ipk_b)
    eski_loc8 = None
    for e in info["ents"]:
        ad = (e["s1"] + b"/" + e["s2"]).decode("utf-8", "replace")
        if ad.endswith("/localisation.loc8"):
            if e["zsize"]:
                raise ValueError("Compressed localisation entry is not supported")
            if eski_loc8 is not None:
                raise ValueError("Multiple localisation entries")
            eski_loc8 = ipk_b[info["base"] + e["rel"]: info["base"] + e["rel"] + e["size"]]
    if eski_loc8 is None:
        raise ValueError("localisation.loc8 bulunamadı")
    nlang, nent, secs, tail = loc8_oku(eski_loc8)
    if not secs or len(secs[0][1]) != len(rows):
        raise ValueError(("loc8/CSV sayı uyuşmuyor", len(secs[0][1]) if secs else 0, len(rows)))
    eng_ids = [eid for eid, _ in secs[0][1]]
    # CSV sırası ID sırasıyla aynı olmalı; yine de ID üzerinden eşle
    if eng_ids != [int(r["ID"], 16) for r in rows]:
        raise ValueError("CSV ID sırası loc8 ile aynı değil")
    ceviri = {eid: tr_by_id[eid].encode("utf-8") for eid in eng_by_id}
    for eid, original in secs[0][1]:
        if original.decode("utf-8") != eng_by_id[eid]:
            raise ValueError(f"English source mismatch at {eid:08X}")
    yeni_loc8 = loc8_yaz(nlang, nent, secs, tail, ceviri,
                        unk=struct.unpack_from(">I", eski_loc8, 4)[0])
    n2, count2, sections2, tail2 = loc8_oku(yeni_loc8)
    if (n2, count2, tail2) != (nlang, nent, tail):
        raise ValueError("LOC8 metadata changed")
    expected = [(lid, [(eid, ceviri.get(eid, data)) for eid, data in records])
                for lid, records in secs]
    if sections2 != expected:
        raise ValueError("LOC8 round-trip mismatch")
    yeni_ipk = ipk_yaz(ipk_b, info, "localisation.loc8", yeni_loc8)
    # Check all IPK entry metadata and stored payloads except the selected entry.
    repacked = ipk_oku(yeni_ipk)
    if repacked["header"] != info["header"] or len(repacked["ents"]) != len(info["ents"]):
        raise ValueError("IPK header or entry count changed")
    for before, after in zip(info["ents"], repacked["ents"]):
        name = (before["s1"] + b"/" + before["s2"]).decode("utf-8", "replace")
        ignore = {"rel", "size", "zsize"} if name.endswith("/localisation.loc8") else {"rel"}
        if {k:v for k,v in before.items() if k not in ignore} != {k:v for k,v in after.items() if k not in ignore}:
            raise ValueError(f"IPK entry metadata changed: {name}")
        a = info["base"] + before["rel"]
        b = repacked["base"] + after["rel"]
        expected_payload = yeni_loc8 if name.endswith("/localisation.loc8") else ipk_b[a:a+(before["zsize"] or before["size"])]
        if yeni_ipk[b:b+(after["zsize"] or after["size"])] != expected_payload:
            raise ValueError(f"IPK payload mismatch: {name}")
    print(f"  BundleLogic_WII.ipk: loc8 {len(eski_loc8)} -> {len(yeni_loc8)} bayt; ipk {len(ipk_b)} -> {len(yeni_ipk)}")

    # --- font
    fb = FONT.read_bytes()
    yeni_fb = font_turkce(fb, used)
    f2 = brfnt_tr.Font(yeni_fb)
    eksik = [tr for tr in "ğĞıİşŞ" if ord(tr) not in f2.cmap]
    if eksik:
        raise ValueError(f"font TR eksik: {eksik}")
    ayr = set(chr(c) for c in f2.cmap if c >= 0x20)
    gerek = set(chr(c) for c in used if c >= 0x20)
    # satır sonu gibi kontrol karakterleri hariç
    missing = sorted(ch for ch in gerek if ch not in ayr and ch not in "\n\r\t")
    if missing:
        print("  font kapsamı dışı (özgün İngilizcede de vardı):", "".join(missing))
    print(f"  WiiFontEU.brfnt: {len(fb)} -> {len(yeni_fb)} bayt, TR kodları eklendi")

    # Complete all validation before changing the existing patch.
    if args.validate_only:
        return
    FILES.mkdir(parents=True, exist_ok=True)
    for name, payload in (("BundleLogic_WII.ipk", yeni_ipk), ("WiiFontEU.brfnt", yeni_fb)):
        target = FILES / name
        if target.is_file() and target.read_bytes() == payload:
            continue
        staged = target.with_suffix(target.suffix + ".tmp")
        staged.write_bytes(payload)
        os.replace(staged, target)
    riivolution_xml.uret(
        ID6, YAMA, "Just Dance 2014 Türkçe Yama",
        "Türkçe yerelleştirme (BundleLogic_WII.ipk/localisation.loc8) + WiiFontEU.brfnt Türkçe glifleri",
    )
    import jd_strap
    jd_strap.ekle("SJOP41")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
