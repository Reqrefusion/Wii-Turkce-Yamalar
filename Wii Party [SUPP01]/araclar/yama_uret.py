#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wii Party [SUPP01] Türkçe yama üreticisi.

Metin: DATA/files/locale/en_EU/mess.bin
  "XMSG" + u32 sürüm + u32 kayıt sayısı (4390) + 4390 × 16 bayt kayıt
  (ASCII ad ptr, UTF-16BE metin ptr, ASCII anahtar ptr, blob ptr).
  ASCII havuzu 0x1126c..0x1c430, UTF-16BE havuzu 0x1c430..0x58050,
  blob havuzu 0x58050..son. ceviri/mess.csv (ID, EN, TR) ile 3449 benzersiz
  metin çevrilir; yalnızca metin havuzu ve metin işaretçileri yenilenir.

Font: DATA/files/system/window/text_box.arc.lz (LZ11 sıkıştırılmış U8 arşivi)
  içindeki wbf1.brfnt (RFNT; 0x240'dan 0x152DB8 bayt). TGLP I4 32×39,
  3×31 hücre, 21 sayfa; eksik 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş)
  araclar/brfnt_tr.py ile kullanılmayan 6 glif yuvasına eklenir; CMAP method2
  tarama kayıtları Türkçe kodlarına yönlendirilir. Font aynı boyutta kalır,
  arşiv LZ11 ile yeniden sıkıştırılır.

Çıktı: yama/riivolution/SUPP01.xml + files/locale/en_EU/mess.bin
       + files/system/window/text_box.arc.lz = 2 dosya.
"""
from __future__ import annotations

import csv
import os
import re
import collections
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
import riivolution_xml  # noqa: E402
import brfnt_tr  # noqa: E402
from font_dogrula import verify_archive
import lz77  # noqa: E402

ID6 = "SUPP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KOK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KOK.is_dir():
    KOK = Path.home() / "AppData/Local/Temp/opencode/wii/SUPP01/kaynak/DATA/files"
MESS = KOK / "locale" / "en_EU" / "mess.bin"
TEXTBOX = KOK / "system" / "window" / "text_box.arc.lz"
CSV = OYUN / "ceviri" / "mess.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6

TEXT_BAS = 0x1C430
BLOB_BAS = 0x58050
FONT_OFF = 0x240
FONT_BOYUT_ALANI = 0x64


def mess_isle(ham: bytes, rows: list[dict]) -> tuple[bytes, dict]:
    if ham[:4] != b"XMSG":
        raise ValueError("mess.bin XMSG değil")
    n = struct.unpack_from(">I", ham, 8)[0]
    if n != 4390 or 12 + 16*n > TEXT_BAS:
        raise ValueError("Invalid XMSG record count")
    tok = re.compile(r"\\\[[^\\]*\\\]|\\\[|\\\]|\[c:#[0-9a-fA-F]{8}\]|\[/r\]|\[r:[^\]]*\]|%[0-9.]*[a-zA-Z]|\{[^}]*\}")
    jp = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
    def sig(value, japanese):
        return collections.Counter(x for x in tok.findall(value) if not japanese or (not x.startswith("[r:") and x != "[/r]"))
    ents = [struct.unpack_from(">4I", ham, 12 + 16 * i) for i in range(n)]
    pid_to_row = {}
    order = []
    for _, textptr, _, _ in ents:
        if textptr not in pid_to_row:
            pid_to_row[textptr] = len(order)
            order.append(textptr)
    if len(order) != len(rows):
        raise ValueError(("benzersiz metin sayısı", len(order), len(rows)))

    def oku(ptr):
        e = ptr
        if not TEXT_BAS <= ptr < BLOB_BAS or ptr % 2:
            raise ValueError(("Invalid text pointer", ptr))
        while e < BLOB_BAS and ham[e:e + 2] != b"\0\0":
            e += 2
        if e >= BLOB_BAS:
            raise ValueError(("Unterminated text", ptr))
        return ham[ptr:e].decode("utf-16-be")

    yeni_pool = bytearray()
    yeni_ptr = {}
    for idx, ptr in enumerate(order):
        en = oku(ptr)
        r = rows[idx]
        if int(r["ID"]) != idx:
            raise ValueError(("CSV ID sırası", idx, r["ID"]))
        if en != r["EN"]:
            raise ValueError(("EN uyuşmuyor", idx))
        tr = r["TR"]
        japanese = bool(jp.search(en))
        if sig(en,japanese) != sig(tr,japanese):
            raise ValueError(f"Control token mismatch: {idx}")
        yeni_ptr[ptr] = TEXT_BAS + len(yeni_pool)
        yeni_pool += tr.encode("utf-16-be") + b"\0\0"
    out = bytearray(ham[:TEXT_BAS])
    out += yeni_pool
    out += ham[BLOB_BAS:]
    # Both text and blob pointers are absolute offsets; the blob pool moves.
    blob_delta = len(yeni_pool) - (BLOB_BAS - TEXT_BAS)
    for i, (name, textptr, key, blob) in enumerate(ents):
        if not BLOB_BAS <= blob < len(ham):
            raise ValueError(("Invalid blob pointer", i, blob))
        struct.pack_into(">I", out, 12 + 16 * i + 4, yeni_ptr[textptr])
        struct.pack_into(">I", out, 12 + 16 * i + 12, blob + blob_delta)
    rapor = {"kayit": n, "benzersiz": len(order), "eski_pool": BLOB_BAS - TEXT_BAS, "yeni_pool": len(yeni_pool)}
    return bytes(out), rapor


def text_box_isle(ham_lz: bytes, kullanilan: set[str]) -> tuple[bytes, dict]:
    raw = lz77.ac(ham_lz)
    if raw[:4] != b"U\xaa8-":
        raise ValueError("text_box.arc U8 değil")
    boyut = struct.unpack_from(">I", raw, FONT_BOYUT_ALANI)[0]
    if FONT_OFF != struct.unpack_from(">I", raw, 0x60)[0]:
        raise ValueError("font veri ofseti beklenenden farklı")
    font = raw[FONT_OFF:FONT_OFF + boyut]
    if font[:4] != b"RFNT":
        raise ValueError("wbf1.brfnt RFNT değil")
    yeni_font, rapor = brfnt_tr.font_isle(font, kullanilan)
    from font_varliklari import apply,plans,sha
    assert sha(ham_lz)==plans()["wbf1.brfnt"]["source_lz_sha256"]
    yeni_font=apply(font,yeni_font,"wbf1.brfnt")
    if len(yeni_font) > len(font):
        # arşivdeki font son dosya; büyürse node boyutu ve dosya boyu güncellenir
        out = bytearray(raw[:FONT_OFF]) + yeni_font
        struct.pack_into(">I", out, FONT_BOYUT_ALANI, len(yeni_font))
    else:
        if len(yeni_font) != len(font):
            raise ValueError("font boyutu beklenmedik biçimde küçüldü")
        out = bytearray(raw[:FONT_OFF]) + yeni_font
    sik = lz77.sikistir_lz11(bytes(out))
    verify_archive(raw, lz77.ac(sik), "wbf1.brfnt", kullanilan)
    rapor.update({"font_once": len(font), "font_sonra": len(yeni_font), "arc_once": len(raw), "arc_sonra": len(out), "lz_once": len(ham_lz), "lz_sonra": len(sik)})
    return sik, rapor


def main():
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("--font-only", action="store_true", help="Sadece özgün font paketini yeniden üret")
    args=ap.parse_args()
    if not MESS.is_file() or not TEXTBOX.is_file():
        raise SystemExit(f"Kaynak yok: {MESS} / {TEXTBOX}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    kullanilan = set(ch for r in rows for ch in r["TR"]) - {"\n", "\r", "\t"}
    yeni_tb, fr = text_box_isle(TEXTBOX.read_bytes(), kullanilan)
    print(f"  text_box.arc.lz: {fr}")
    if args.font_only:
        dest=RI_KLASOR / "files/system/window/text_box.arc.lz"
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(yeni_tb)
        print("HATA0")
        return
    yeni_mess, mr = mess_isle(MESS.read_bytes(), rows)
    print(f"  mess.bin: {mr} -> {len(yeni_mess)} bayt")
    for rel, veri in (("files/locale/en_EU/mess.bin", yeni_mess), ("files/system/window/text_box.arc.lz", yeni_tb)):
        hedef = RI_KLASOR / rel
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)
    riivolution_xml.uret(ID6, YAMA, "Wii Party Türkçe Yama",
                         "Türkçe mesajlar (mess.bin) ve Türkçe glifli wbf1.brfnt fontu (text_box.arc.lz)")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("SUPP01")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
