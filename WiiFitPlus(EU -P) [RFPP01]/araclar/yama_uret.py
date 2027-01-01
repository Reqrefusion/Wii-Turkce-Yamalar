#!/usr/bin/env python3
"""Wii Fit Plus Kanalı [RFPP01] Türkçe yama üreticisi.

- message.carc (Yaz0+U8): health_message.bmg → TR metin (0x1A kaçışları korunur).
- font.carc (Yaz0+U8): 2 BRFNT fonta Türkçe glifler.
- 5 dil (EN, FR, GE, IT, SP) için arşivler ve Riivolution XML'i üretilir.
"""

from __future__ import annotations

import csv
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

ID6 = "RFPP01"
WBFS = Path(r"E:\wbfs\WiiFitPlus(EU -P) [RFPP01]\RFPP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = Path.home() / "AppData/Local/Temp/opencode/wii" / ID6 / "kaynak"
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
    inf_p = 0x20; inf_sz = struct.unpack_from(">I", b, inf_p + 4)[0]
    count = struct.unpack_from(">H", b, inf_p + 8)[0]
    dat_p = inf_p + inf_sz; base = dat_p + 8
    offsets = [struct.unpack_from(">I", b, inf_p + 16 + i * 12)[0] for i in range(count)]
    mesajlar, escapes, hams = [], [], []
    for off in offsets:
        start = base + off; p = start; parts, esc, metin = [], [], []
        while True:
            if b[p:p + 2] == b"\x00\x1a":
                if metin:
                    parts.append("".join(metin)); metin = []
                size = b[p + 2]; esc.append(b[p:p + size]); parts.append(f"[[{len(esc) - 1}]]"); p += size
            elif b[p:p + 2] == b"\x00\x00":
                break
            else:
                metin.append(b[p:p + 2].decode("utf-16-be")); p += 2
        if metin:
            parts.append("".join(metin))
        mesajlar.append("".join(parts)); escapes.append(esc); hams.append(b[start:p + 2])
    return {"count": count, "mesajlar": mesajlar, "escapes": escapes, "hams": hams,
            "ham": b, "inf_p": inf_p, "inf_sz": inf_sz}


def bmg_kodla(tokens, escapes):
    tags = [int(n) for n in re.findall(r"\[\[(\d+)\]\]", tokens)]
    if sorted(tags) != list(range(len(escapes))) or "\0" in tokens or "\x1a" in tokens:
        raise ValueError("BMG kontrol kodu uyuşmazlığı")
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
    for i, tok in enumerate(tr_tokens):
        old_off = struct.unpack_from(">I", inf, 16 + i * 12)[0]
        if old_off == 0:
            if tok or veri["escapes"][i]: raise ValueError(f"Boş kayıt değişmiş: {i}")
            continue
        off = len(payload); struct.pack_into(">I", inf, 16 + i * 12, off)
        payload += bmg_kodla(tok, veri["escapes"][i]) + b"\x00\x00"
    payload += b"\x00" * (-(8 + len(payload)) % 32)
    dat_sz_yeni = 8 + len(payload); total = 0x20 + len(inf) + dat_sz_yeni + len(mid)
    header = bytearray(ham[:0x20]); struct.pack_into(">I", header, 8, total + (struct.unpack_from(">I", ham, 8)[0] - len(ham)))
    return bytes(header) + bytes(inf) + b"DAT1" + struct.pack(">I", dat_sz_yeni) + bytes(payload) + mid


def kaynak_cikar(yenile=False):
    if (KAYNAK / "DATA" / "files" / "EN" / "Message" / "message.carc").is_file() and not yenile:
        return
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+*files/EN/Message/message.carc",
                    "--files", "+*files/EN/Font/font.carc", "--dest", str(KAYNAK), "--overwrite"],
                   check=True, capture_output=True)


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-en",type=Path,help="Özgün EN kaynak klasörü")
    parser.add_argument("--font-only",action="store_true",help="Yalnız font arşivlerini özgün veriden üret")
    parser.add_argument("--text-only",action="store_true",help="Font ve XML aynen kalır")
    args=parser.parse_args()
    if args.text_only and args.font_only: parser.error("Birini seçin")
    if args.source_en is None: kaynak_cikar()
    base=args.source_en if args.source_en is not None else KAYNAK / "DATA" / "files" / "EN"
    hedef_kok = YAMA / "riivolution" / ID6
    with (CEVIRI / "RFPP01.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    tr_map = {r["anahtar"]: r["TR"] for r in rows}
    kul = set()
    for r in rows:
        if r["TR"].strip():
            kul.update(r["TR"])
    kul -= set("\n\r\t")
    if args.font_only:
        font_yama.font_only(sys.modules[__name__],base,hedef_kok,kul)
        return 0

    # --- mesaj ---
    es = dict(u8_ac(yaz0_ac((base / "Message" / "message.carc").read_bytes())))
    if set(es) != {"health_message.bmg"}: raise ValueError("Beklenmeyen U8 üyeleri")
    ham = es["health_message.bmg"]; v = bmg_oku(ham); tr_tokens = []; toplam = 0
    if len(rows) != v["count"] or len(tr_map) != v["count"]: raise ValueError("CSV kayıt sayısı")
    for i, (row, en) in enumerate(zip(rows, v["mesajlar"])):
        if row["anahtar"] != f"health_{i}" or row["EN"] != en or row["TR"].count("\n") != en.count("\n"):
            raise ValueError(f"CSV kaynak/sıra/satır uyuşmazlığı: {i}")
    for i, en in enumerate(v["mesajlar"]):
        tr = tr_map.get(f"health_{i}", "")
        tr_tokens.append(tr if tr.strip() else en)
        if tr.strip():
            toplam += 1
            if sorted(re.findall(r"\[\[\d+\]\]", en)) != sorted(re.findall(r"\[\[\d+\]\]", tr)):
                raise RuntimeError(f"health_{i}: escape uyuşmazlığı")
    yeni = bmg_yaz(v, tr_tokens); v2 = bmg_oku(yeni)
    bek = [bmg_kodla(tr_tokens[i], v["escapes"][i]) + b"\x00\x00" for i in range(len(tr_tokens))]
    if v2["hams"] != bek:
        raise RuntimeError("health_message.bmg: BMG doğrulama hatası")
    print(f"BMG health_message.bmg: {v['count']} mesaj doğrulandı")
    # Preserve all native U8 header, names and metadata, editing only member size.
    orig_u8 = yaz0_ac((base / "Message" / "message.carc").read_bytes())
    root_off = struct.unpack_from(">I", orig_u8, 4)[0]
    data_off, old_size = struct.unpack_from(">II", orig_u8, root_off+16)
    assert orig_u8[data_off:data_off+old_size] == ham
    archive_head = bytearray(orig_u8[:data_off])
    struct.pack_into(">I", archive_head, root_off+20, len(yeni))
    msg_carc = yaz0_literal_sik(bytes(archive_head) + yeni + b"\x00" * (-len(yeni) % 32))
    if args.text_only:
        for dil in DILLER:
            hedef=hedef_kok / "files" / dil / "Message/message.carc"
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(msg_carc)
        print(f"{toplam} çeviri mesajı / {len(DILLER)} dil; font ve XML korunmuştur")
        return 0

    font_source=yaz0_ac((base / "Font" / "font.carc").read_bytes())
    font_carc=yaz0_literal_sik(font_yama.produce(font_source,kul))
    yeni_font=font_yama.members(yaz0_ac(font_carc))

    for dil in DILLER:
        for rel, veri in [(f"{dil}/Message/message.carc", msg_carc), (f"{dil}/Font/font.carc", font_carc)]:
            hedef = hedef_kok / "files" / rel
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(veri)
    xml = riivolution_xml.uret(ID6, YAMA, "Wii Fit Plus Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    print(f"{toplam} çeviri mesajı, {len(yeni_font)} font, {len(DILLER)} dil -> {xml}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RFPP01")

if __name__ == "__main__":
    raise SystemExit(main())
