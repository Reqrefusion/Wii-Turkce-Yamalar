#!/usr/bin/env python3
"""Wii Play [RHAP01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS'den EN mesaj + font arşivlerini çıkarır.
2. `message.carc` (Yaz0 + U8) içindeki common_message.bmg / party_message.bmg dosyalarına
   `ceviri/msbt/RHAP01.csv` TR metnini yazar (0x1A kaçış dizileri korunur).
3. `font.carc` içindeki 5 BRFNT yazı tipine `brfnt_tr` ile Türkçe glifleri ekler.
4. Yamayı 5 dil klasörüne (EN, FR, GE, IT, SP) yazar ve Riivolution XML'ini üretir.

Kullanım:
    python "araclar/yama_uret.py"
"""

from __future__ import annotations

import copy
import os
import re
import shutil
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

ID6 = "RHAP01"
WBFS = Path(r"E:\wbfs\PARTY PACK for REVOLUTION [RHAP01]\RHAP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
if not KAYNAK.is_dir():
    KAYNAK = Path.home()/"AppData/Local/Temp/opencode/wii"/ID6/"kaynak"
YEREL_KAYNAK=Path.home()/"AppData/Local/Temp/opencode/wii"/ID6/"kaynak"
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DILLER = ["EN", "FR", "GE", "IT", "SP"]


# --- Yaz0 / U8 ---------------------------------------------------------------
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
    """Geçerli (yalnız literal bloklu) Yaz0 üretir."""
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
    if b[:4] != b"U\xaa8-":
        raise ValueError("U8 değil")
    root_off, hdr_size, data_off = struct.unpack_from(">III", b, 4)
    n = struct.unpack_from(">I", b, root_off + 8)[0]
    base = root_off + n * 12
    entries = []
    for i in range(1, n):
        p = root_off + i * 12
        typ = b[p]; no = int.from_bytes(b[p + 1:p + 4], "big")
        do, sz = struct.unpack_from(">II", b, p + 4)
        son = b.find(b"\x00", base + no)
        name = b[base + no:son].decode("latin1")
        entries.append((name, b[do:do + sz]))
    return entries


def u8_kur(entries: list[tuple[str, bytes]]) -> bytes:
    n = len(entries) + 1
    root_off = 0x20
    base = root_off + n * 12
    isimler = bytearray(b"\x00")
    nameoffs = []
    for name, _ in entries:
        nameoffs.append(len(isimler))
        isimler += name.encode("latin1") + b"\x00"
    data_off = (base + len(isimler) + 0x1F) & ~0x1F
    # düğümler
    nodes = bytearray()
    nodes += bytes([1]) + b"\x00\x00\x00" + struct.pack(">II", 0, n)  # kök dizin
    cur = data_off
    veriler = bytearray()
    for (name, data), no in zip(entries, nameoffs):
        nodes += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(data))
        veriler += data
        cur += len(data)
        pad = (-cur) & 0x1F
        if pad:
            veriler += b"\x00" * pad; cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root_off, base + len(isimler) - root_off, data_off) + b"\x00" * 16
    govde = hdr + bytes(nodes) + bytes(isimler)
    govde += b"\x00" * (data_off - len(govde))
    return govde + bytes(veriler)


# --- BMG ---------------------------------------------------------------------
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


def kaynak_cikar(yenile=False):
    gerek = KAYNAK / "files" / "EN" / "Message" / "message.carc"
    if gerek.is_file() and not yenile:
        return
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+/files/EN/Message/*",
                    "--files", "+/files/EN/Font/*", "--dest", str(KAYNAK), "--overwrite"],
                   check=True, capture_output=True)


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-en",type=Path,help="Özgün EN kaynak klasörü")
    parser.add_argument("--font-only",action="store_true",help="Yalnız font arşivlerini özgün veriden üret")
    parser.add_argument("--message-only",action="store_true",help="Yalnız beş metin arşivini üret; font/XML değişmez")
    args=parser.parse_args()
    if args.source_en is None: kaynak_cikar()
    base=args.source_en if args.source_en is not None else KAYNAK / "files" / "EN"
    if not (base/"Message/message.carc").is_file():base=YEREL_KAYNAK/"files/EN"
    assert (base/"Message/message.carc").is_file() and (base/"Font/font.carc").is_file()
    hedef_kok = YAMA / "riivolution" / ID6

    import csv
    with (CEVIRI / "RHAP01.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    tr_map = {r["anahtar"]: r for r in rows}
    assert len(tr_map)==len(rows)==714
    sig=lambda x:(re.findall(r"\[\[\d+\]\]",x),re.findall("[\ue000-\uf8ff㌧]",x),x.count("\n"))
    kul = set()
    for r in rows:
        if r["TR"].strip():
            kul.update(r["TR"])
    kul -= set("\n\r\t")
    if args.font_only:
        font_yama.font_only(sys.modules[__name__],base,hedef_kok,kul)
        return 0

    # --- mesaj arşivi ---
    msg_source=yaz0_ac((base / "Message" / "message.carc").read_bytes())
    msg_u8=u8_ac(msg_source)
    assert {n for n,_ in msg_u8}=={"common_message.bmg","party_message.bmg"}
    yeni_msg = []
    toplam = 0
    for name, ham in msg_u8:
        ad = "common" if name.startswith("common") else "party"
        v = bmg_oku(ham)
        tr_tokens = []
        for i, en in enumerate(v["mesajlar"]):
            row=tr_map[f"{ad}_{i}"]
            assert row["EN"]==en, (ad,i,"kaynak")
            tr=row["TR"]
            tr_tokens.append(tr if tr.strip() else en)
            if tr.strip():
                toplam += 1
                if sig(en)!=sig(tr):
                    raise RuntimeError(f"{ad}_{i}: escape yer tutucuları uyuşmuyor")
        yeni = bmg_yaz(v, tr_tokens)
        v2 = bmg_oku(yeni)
        if v2["mesajlar"] != tr_tokens or v2["escapes"] != v["escapes"] or [o==0 for o in v2["offsets"]]!=[o==0 for o in v["offsets"]]:
            raise RuntimeError(f"{name}: BMG doğrulama hatası")
        yeni_msg.append((name, yeni))
        print(f"BMG {name}: {v['count']} mesaj doğrulandı")
    msg_carc=yaz0_literal_sik(font_yama.u8_repack(msg_source,dict(yeni_msg)))
    if args.message_only:
        for dil in DILLER:
            hedef=hedef_kok/"files"/dil/"Message/message.carc"
            hedef.parent.mkdir(parents=True,exist_ok=True)
            hedef.write_bytes(msg_carc)
        print(f"{toplam} dolu mesaj; 5 metin arşivi üretildi")
        return 0

    font_source=yaz0_ac((base / "Font" / "font.carc").read_bytes())
    font_carc=yaz0_literal_sik(font_yama.produce(font_source,kul))
    yeni_font=font_yama.members(yaz0_ac(font_carc))

    for dil in DILLER:
        for rel, veri in [(f"{dil}/Message/message.carc", msg_carc), (f"{dil}/Font/font.carc", font_carc)]:
            hedef = hedef_kok / "files" / rel
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(veri)
    xml = riivolution_xml.uret(ID6, YAMA, "Wii Play Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    print(f"{toplam} çeviri mesajı, {len(yeni_font)} font dosyası, {len(DILLER)} dil -> {xml}")


# Üretimden sonra fontları onar: CMAP araması ve dış çizgi (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RHAP01")

if __name__ == "__main__":
    raise SystemExit(main())
