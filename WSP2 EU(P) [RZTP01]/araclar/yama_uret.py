#!/usr/bin/env python3
"""Wii Sports Resort [RZTP01] Türkçe yama üreticisi.

- message.carc (Yaz0+U8): sports2.bmg → TR metin (0x1A kaçışları korunur).
- font.carc (Yaz0+U8): 2 BRFNT fonta Türkçe glifler.
- 5 dil (EN, FR, GE, IT, SP) için arşivler ve Riivolution XML'i üretilir.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import font_yama
import riivolution_xml  # noqa: E402

ID6 = "RZTP01"
WBFS = Path(r"E:\wbfs\WSP2 EU(P) [RZTP01]\RZTP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
YEREL_KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DILLER = ["EN", "FR", "GE", "IT", "SP"]


def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray(); p = 0x10
    while len(out) < n:
        fl = b[p]; p += 1
        for i in range(8):
            if len(out) >= n:
                break
            if fl & (0x80 >> i):
                out.append(b[p]); p += 1
            else:
                a, bb = b[p], b[p + 1]; p += 2
                d = ((a & 0xF) << 8) | bb; l = a >> 4
                if l == 0:
                    l = b[p] + 0x12; p += 1
                else:
                    l += 2
                for _ in range(l):
                    out.append(out[-d - 1])
    return bytes(out)


def yaz0_literal_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]; p += len(parca)
        fl = 0
        for i in range(len(parca)):
            fl |= 0x80 >> i
        out.append(fl); out += parca
    return bytes(out)


def u8_ac(b: bytes):
    root_off, hdr_size, data_off = struct.unpack_from(">III", b, 4)
    n = struct.unpack_from(">I", b, root_off + 8)[0]
    base = root_off + n * 12
    entries = []
    for i in range(1, n):
        p = root_off + i * 12
        no = int.from_bytes(b[p + 1:p + 4], "big")
        do, sz = struct.unpack_from(">II", b, p + 4)
        son = b.find(b"\x00", base + no)
        entries.append((b[base + no:son].decode("latin1"), b[do:do + sz]))
    return entries


def u8_kur(entries) -> bytes:
    n = len(entries) + 1
    root_off = 0x20
    base = root_off + n * 12
    isimler = bytearray(b"\x00"); nameoffs = []
    for name, _ in entries:
        nameoffs.append(len(isimler)); isimler += name.encode("latin1") + b"\x00"
    data_off = (base + len(isimler) + 0x1F) & ~0x1F
    nodes = bytearray(bytes([1]) + b"\x00\x00\x00" + struct.pack(">II", 0, n))
    cur = data_off; veriler = bytearray()
    for (name, data), no in zip(entries, nameoffs):
        nodes += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(data))
        veriler += data; cur += len(data)
        pad = (-cur) & 0x1F
        if pad:
            veriler += b"\x00" * pad; cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root_off, base + len(isimler) - root_off, data_off) + b"\x00" * 16
    govde = hdr + bytes(nodes) + bytes(isimler)
    govde += b"\x00" * (data_off - len(govde))
    return govde + bytes(veriler)


def bmg_oku(b: bytes):
    if b[:8] != b"MESGbmg1" or len(b) < 0x20:
        raise ValueError("Geçersiz BMG başlığı")
    if struct.unpack_from(">I", b, 8)[0] != len(b):
        raise ValueError("Geçersiz BMG boyutu")
    inf_p = 0x20
    if b[inf_p:inf_p + 4] != b"INF1":
        raise ValueError("INF1 yok")
    inf_sz = struct.unpack_from(">I", b, inf_p + 4)[0]
    count, item_sz = struct.unpack_from(">HH", b, inf_p + 8)
    if item_sz != 12 or inf_sz < 16 + count * item_sz:
        raise ValueError("INF1 giriş boyutu")
    dat_p = inf_p + inf_sz
    if b[dat_p:dat_p + 4] != b"DAT1":
        raise ValueError("DAT1 yok")
    dat_sz = struct.unpack_from(">I", b, dat_p + 4)[0]
    base = dat_p + 8; end = dat_p + dat_sz
    if end > len(b) or dat_sz < 10:
        raise ValueError("DAT1 boyutu")
    offsets = [struct.unpack_from(">I", b, inf_p + 16 + i * item_sz)[0] for i in range(count)]
    mesajlar, escapes, hams = [], [], []
    for off in offsets:
        if off == 0:
            mesajlar.append(""); escapes.append([]); hams.append(b"\x00\x00")
            continue
        start = base + off; p = start; parts, esc, metin = [], [], bytearray()
        if start >= end or off % 2:
            raise ValueError("DAT1 ofseti")
        while p + 2 <= end:
            if b[p:p + 2] == b"\x00\x1a":
                if metin:
                    parts.append(metin.decode("utf-16-be")); metin.clear()
                if p + 3 > end:
                    raise ValueError("Eksik BMG escape")
                size = b[p + 2]
                if size < 4 or size % 2 or p + size > end:
                    raise ValueError("Geçersiz BMG escape boyutu")
                esc.append(b[p:p + size]); parts.append(f"[[{len(esc) - 1}]]"); p += size
            elif b[p:p + 2] == b"\x00\x00":
                break
            else:
                metin += b[p:p + 2]; p += 2
        else:
            raise ValueError("Sonlandırılmamış BMG mesajı")
        if metin:
            parts.append(metin.decode("utf-16-be"))
        mesajlar.append("".join(parts)); escapes.append(esc); hams.append(b[start:p + 2])
    return {"count": count, "mesajlar": mesajlar, "escapes": escapes, "hams": hams,
            "ham": b, "inf_p": inf_p, "inf_sz": inf_sz, "offsets": offsets}


def bmg_kodla(tokens, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tokens):
        out += tokens[p:m.start()].encode("utf-16-be"); out += escapes[int(m.group(1))]; p = m.end()
    out += tokens[p:].encode("utf-16-be")
    return bytes(out)


def bmg_yaz(veri, tr_tokens):
    ham = veri["ham"]; inf_p, inf_sz = veri["inf_p"], veri["inf_sz"]
    inf = bytearray(ham[inf_p:inf_p + inf_sz])
    dat_p = inf_p + inf_sz; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]
    mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    if len(tr_tokens) != veri["count"]:
        raise ValueError("BMG mesaj sayısı değişti")
    for i, tok in enumerate(tr_tokens):
        if veri["offsets"][i] == 0:
            if tok:
                raise ValueError(f"Boş/aktif olmayan BMG kaydına metin yazılamaz: {i}")
            struct.pack_into(">I", inf, 16 + i * 12, 0)
            continue
        off = len(payload); struct.pack_into(">I", inf, 16 + i * 12, off)
        payload += bmg_kodla(tok, veri["escapes"][i]) + b"\x00\x00"
    payload += b"\x00" * ((-(8 + len(payload))) & 0x1f)
    dat_sz_yeni = 8 + len(payload); total = 0x20 + len(inf) + dat_sz_yeni + len(mid)
    header = bytearray(ham[:0x20]); struct.pack_into(">I", header, 8, total)
    return bytes(header) + bytes(inf) + b"DAT1" + struct.pack(">I", dat_sz_yeni) + bytes(payload) + mid


def kaynak_cikar(kaynak=None, yenile=False):
    if kaynak is not None:
        base = Path(kaynak)
        if not (base / "Message" / "message.carc").is_file() or not (base / "Font" / "font.carc").is_file():
            raise FileNotFoundError(f"Kaynak EN arşivleri yok: {base}")
        return base
    for root in (KAYNAK, YEREL_KAYNAK):
        base = root / "DATA" / "files" / "EN"
        if not yenile and (base / "Message" / "message.carc").is_file() and (base / "Font" / "font.carc").is_file():
            return base
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+/files/EN/Message/*",
                    "--files", "+/files/EN/Font/*", "--dest", str(KAYNAK), "--overwrite"],
                   check=True, capture_output=True)
    return kaynak_cikar(KAYNAK / "DATA" / "files" / "EN")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-en", type=Path, help="Mevcut özgün EN kaynak klasörü")
    parser.add_argument("--csv", type=Path, default=CEVIRI / "RZTP01.csv")
    parser.add_argument("--output-dir", type=Path, default=YAMA, help="Yama kökü")
    parser.add_argument("--font-only", action="store_true", help="Yalnız font arşivlerini özgün veriden üret")
    parser.add_argument("--message-only", action="store_true", help="Yalnız metin arşivlerini üret; font/XML değişmez")
    args = parser.parse_args(argv)
    base = kaynak_cikar(args.source_en)
    hedef_kok = args.output_dir / "riivolution" / ID6
    with args.csv.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    tr_map = {r["anahtar"]: r["TR"] for r in rows}
    if len(tr_map) != len(rows):
        raise ValueError("Tekrarlanan CSV anahtarı")
    kul = set()
    for r in rows:
        if r["TR"].strip():
            kul.update(r["TR"])
    kul -= set("\n\r\t")
    if args.font_only:
        font_yama.font_only(sys.modules[__name__],base,hedef_kok,kul)
        return 0

    # --- mesaj ---
    message_source = yaz0_ac((base / "Message" / "message.carc").read_bytes())
    es = dict(u8_ac(message_source))
    assert set(es) == {"sports2.bmg"}
    ham = es["sports2.bmg"]; v = bmg_oku(ham); tr_tokens = []; toplam = 0
    if len(rows) != v["count"] or any(r["anahtar"] != f"sports2_{i}" or r["EN"] != v["mesajlar"][i] for i, r in enumerate(rows)):
        raise ValueError("CSV kaynak anahtarı/metni BMG ile eşleşmiyor")
    for i, en in enumerate(v["mesajlar"]):
        tr = tr_map[f"sports2_{i}"]
        tr_tokens.append(tr if tr.strip() else en)
        if tr.strip():
            toplam += 1
            if (re.findall(r"\[\[\d+\]\]", en), re.findall("[\ue000-\uf8ff]", en), en.count("\n")) != (re.findall(r"\[\[\d+\]\]", tr), re.findall("[\ue000-\uf8ff]", tr), tr.count("\n")):
                raise RuntimeError(f"sports2_{i}: escape uyuşmazlığı")
    yeni = bmg_yaz(v, tr_tokens); v2 = bmg_oku(yeni)
    bek = [bmg_kodla(tr_tokens[i], v["escapes"][i]) + b"\x00\x00" for i in range(len(tr_tokens))]
    if v2["hams"] != bek or [i for i, x in enumerate(v2["offsets"]) if x == 0] != [i for i, x in enumerate(v["offsets"]) if x == 0]:
        raise RuntimeError("sports2.bmg: BMG doğrulama hatası")
    print(f"BMG sports2.bmg: {v['count']} mesaj doğrulandı")
    # Keep native U8 root/header/string table; original header size is relative
    # to root, not absolute. Only sports2.bmg is replaced.
    msg_carc = yaz0_literal_sik(font_yama.u8_repack(message_source, {"sports2.bmg": yeni}))
    if args.message_only:
        for dil in DILLER:
            hedef = hedef_kok / "files" / dil / "Message/message.carc"
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(msg_carc)
        print(f"{toplam} çeviri mesajı; 5 dilde yalnız metin arşivi")
        return 0

    font_source=yaz0_ac((base / "Font" / "font.carc").read_bytes())
    font_carc=yaz0_literal_sik(font_yama.produce(font_source,kul))
    yeni_font=font_yama.members(yaz0_ac(font_carc))

    for dil in DILLER:
        for rel, veri in [(f"{dil}/Message/message.carc", msg_carc), (f"{dil}/Font/font.carc", font_carc)]:
            hedef = hedef_kok / "files" / rel
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(veri)
    xml = riivolution_xml.uret(ID6, args.output_dir, "Wii Sports Resort Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("RZTP01")
    print(f"{toplam} çeviri mesajı, {len(yeni_font)} font, {len(DILLER)} dil -> {xml}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RZTP01")

if __name__ == "__main__":
    raise SystemExit(main())
