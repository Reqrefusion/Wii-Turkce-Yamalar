#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Just Dance 2019 [S5EP41] Türkçe yama üreticisi.

Metin: DATA/files/bundlelogic_wii.ipk içindeki
  enginedata/localisation/localisation.itf_language_english.loc8
  (u32 1, u32 0, u32 6766; ardından 6766 × (u32 id, u32 uzunluk, UTF-8)).
  ceviri/localisation.csv (ID, EN, TR) ile tüm dizeler Türkçe'ye çevrilir;
  loc8 yeniden kurulur ve IPK içinde yalnızca bu girdi değiştirilir.

Font: bundlelogic_wii.ipk içindeki ui_font_regular.tfn.ckd / fat.tfn.ckd ve
  bundle_wii.ipk içindeki atlaslar değiştirilmedi; TFN glif tablosu Türkçe
  kodları (U+011E/011F, U+0130/0131, U+015E/015F) ve Latin-1/genişletilmiş
  glifleri zaten içerir. Çeviri bu kod kümesindeki karakterlerle sınırlıdır.

Çıktı: yama/riivolution/S5EP41.xml + files/bundlelogic_wii.ipk = 1 dosya.
"""
from __future__ import annotations

import csv
import collections
import re
import os
import shutil
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "S5EP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "bundlelogic_wii.ipk"
CSV = OYUN / "ceviri" / "localisation.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
HEDEF_LOC = "localisation.itf_language_english.loc8"



# Preserve all game formatting markers, including Wii %z and %u formats.
TOK = re.compile('\\[[^\\]]*\\]|\\{[^}]*\\}|%[-+0-9.#]*[A-Za-z%]|%[1-3](?![0-9])|\\||[‰½¤π§√Þ]|//')

def token_imzasi(text: str):
    return collections.Counter(TOK.findall(text))

def token_kontrol(en: str, tr: str, eid):
    if token_imzasi(en) != token_imzasi(tr):
        raise ValueError(("Localization marker mismatch", eid))

# ---------------------------------------------------------------- IPK
def ipk_oku(b: bytes):
    magic, ver, plat, base, n = struct.unpack_from(">5I", b, 0)
    if magic != 0x50EC12BA:
        raise ValueError("IPK değil")
    p = 0x30
    ents = []
    for _ in range(n):
        flag, size, zsize, ts, off = struct.unpack_from(">IIIQQ", b, p)
        p += 28
        extra = b""
        if flag == 2:
            extra = b[p:p + 8]; p += 8
        nlen = struct.unpack_from(">I", b, p)[0]; p += 4
        s1 = b[p:p + nlen]; p += nlen
        plen = struct.unpack_from(">I", b, p)[0]; p += 4
        s2 = b[p:p + plen]; p += plen
        crc, u2 = struct.unpack_from(">II", b, p); p += 8
        ents.append({"flag": flag, "size": size, "zsize": zsize, "ts": ts, "rel": off,
                     "extra": extra, "s1": s1, "s2": s2, "crc": crc, "u2": u2})
    if p != base:
        raise ValueError(("IPK tablo sonu", hex(p), hex(base)))
    return {"ver": ver, "plat": plat, "base": base, "ents": ents, "header": b[:0x30]}


def ipk_yaz(b: bytes, info, ad: str, yeni_veri: bytes) -> bytes:
    data = bytearray(); rel = 0; out = []
    for e in info["ents"]:
        nm = e["s1"].decode("utf-8", "replace")
        if nm == ad:
            veri = yeni_veri
        else:
            z = e["zsize"] or e["size"]
            if e["zsize"]:
                raise ValueError("sıkıştırılmış girdi beklenmiyordu")
            veri = b[info["base"] + e["rel"]: info["base"] + e["rel"] + z]
            if len(veri) != z:
                raise ValueError("IPK veri kısa")
        ne = dict(e); ne["rel"] = rel; ne["size"] = len(veri); ne["zsize"] = 0
        rel += len(veri); data += veri; out.append(ne)
    res = bytearray(info["header"])
    for e in out:
        res += struct.pack(">IIIQQ", e["flag"], e["size"], e["zsize"], e["ts"], e["rel"])
        if e["flag"] == 2:
            res += e["extra"]
        res += struct.pack(">I", len(e["s1"])) + e["s1"]
        res += struct.pack(">I", len(e["s2"])) + e["s2"]
        res += struct.pack(">II", e["crc"], e["u2"])
    if len(res) != info["base"]:
        raise ValueError(("IPK tablo boyu", len(res), info["base"]))
    res += data
    return bytes(res)


# ---------------------------------------------------------------- loc8
def loc8_oku(b: bytes):
    nlang, unk, nent = struct.unpack_from(">3I", b, 0)
    p = 12
    secs = []
    for li in range(nlang):
        if li == 0:
            lid, cnt = 0, nent
        else:
            lid, cnt = struct.unpack_from(">II", b, p); p += 8
        ents = []
        for _ in range(cnt):
            eid, ln = struct.unpack_from(">II", b, p); p += 8
            s = b[p:p + ln]; p += ln
            ents.append((eid, s))
        secs.append((lid, ents))
    return nlang, nent, secs, b[p:]


def loc8_yaz(nlang, nent, secs, tail, ceviri):
    out = bytearray(struct.pack(">3I", nlang, 0, nent))
    for i, (lid, ents) in enumerate(secs):
        if i:
            out += struct.pack(">II", lid, len(ents))
        for eid, raw in ents:
            s = ceviri.get(eid, raw)
            out += struct.pack(">II", eid, len(s)) + s
    out += tail
    return bytes(out)


def main():
    if not KAYNAK.is_file():
        raise SystemExit(f"Kaynak yok: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    ipk = KAYNAK.read_bytes()
    info = ipk_oku(ipk)
    old_loc = None
    for e in info["ents"]:
        if e["s1"].decode("utf-8", "replace") == HEDEF_LOC:
            old_loc = ipk[info["base"] + e["rel"]: info["base"] + e["rel"] + e["size"]]
            break
    if old_loc is None:
        raise ValueError("loc8 IPK içinde yok")
    nlang, nent, secs, tail = loc8_oku(old_loc)
    if len(secs) != 1 or len(secs[0][1]) != len(rows):
        raise ValueError(("loc8/CSV sayı", len(secs), len(rows)))
    recs = secs[0][1]
    ceviri = {}
    for (eid, raw), r in zip(recs, rows):
        if str(eid) != r["ID"]:
            raise ValueError(("ID sırası", eid, r["ID"]))
        en = raw.decode("utf-8")
        if en != r["EN"]:
            raise ValueError(("EN uyuşmuyor", eid))
        token_kontrol(en, r["TR"], eid)
        ceviri[eid] = r["TR"].encode("utf-8")
    new_loc = loc8_yaz(nlang, nent, secs, tail, ceviri)
    new_ipk = ipk_yaz(ipk, info, HEDEF_LOC, new_loc)
    if RI_KLASOR.exists():
        shutil.rmtree(RI_KLASOR)
    hedef = RI_KLASOR / "files" / "bundlelogic_wii.ipk"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(new_ipk)
    print(f"  bundlelogic_wii.ipk: {len(ipk)} -> {len(new_ipk)} bayt; loc8 {len(old_loc)} -> {len(new_loc)}")
    riivolution_xml.uret(ID6, YAMA, "Just Dance 2019 Türkçe Yama",
                         "Türkçe yerelleştirme (localisation.itf_language_english.loc8); fontlar TFN Türkçe gliflerini zaten içerir")
    # WIT DATA/files is an extraction wrapper, not part of the disc FST path.
    xml_path = YAMA / "riivolution" / f"{ID6}.xml"
    xml_data = xml_path.read_bytes()
    old_disc = b'disc="/files/bundlelogic_wii.ipk"'
    actual_disc = b'disc="/bundlelogic_wii.ipk"'
    external = b'external="S5EP41/files/bundlelogic_wii.ipk"'
    if xml_data.count(old_disc) == 1 and actual_disc not in xml_data:
        xml_data = xml_data.replace(old_disc, actual_disc)
        xml_path.write_bytes(xml_data)
    if xml_data.count(actual_disc) != 1 or xml_data.count(external) != 1:
        raise ValueError("Invalid FST or external mapping for bundlelogic_wii.ipk")
    import jd_strap  # ortak bilek kayışı ekranları (araclar/)
    jd_strap.ekle("S5EP41")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
