#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RJ2E52 (007: Quantum of Solace) Türkçe yama üreticisi.

- Metin: DATA/files/english/*.ff (Wii FastFile; 0xB4'te tek zlib akışı).
  Decompressed zone içindeki localize kayıtları (inline: 8×FF + metin\\0 + anahtar\\0,
  anahtar-only: 4 bayt + 4×FF + anahtar\\0) ardışık bloklar halindedir.
  Her blok toplam bayt uzunluğu korunarak yeniden yazılır: çeviriler kısaltılmış/
  kısaltılmış+boşluk hizalı olarak aynı toplam boya sığdırılır; böylece zone
  içindeki tüm ofset ve işaretçiler geçerli kalır.
- Font: Scaleform GFX (CFX) fontları. gfxfontlib, CmFont1_glyphs,
  cm_ig_font1_glyphs fontlarına ğ, Ğ, ı, İ, ş, Ş glifleri eklenir (DefineFont3
  vektör + FontTextureInfo atlas DDS). cm_ig_font1.gfx zaten Türkçe glifleri
  içerdiğinden yalnızca byte-kod eşlemesi takas edilir.
- Çıktı: yama/riivolution/RJ2E52.xml + yama/riivolution/RJ2E52/files/...
"""
from __future__ import annotations

import csv
import collections
import os
import re
import shutil
import struct
import sys
import zlib
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(OYUN / "araclar"))
import riivolution_xml  # noqa: E402
import font_patch  # noqa: E402

ID6 = "RJ2E52"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK_ADAYLAR = [TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files",
                  Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"]
KAYNAK_ADAYLAR += [p.parent.parent / "files" for p in KAYNAK_ADAYLAR]
KAYNAK = next((p for p in KAYNAK_ADAYLAR if (p / "english/common.ff").is_file()), KAYNAK_ADAYLAR[0])
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"

FF_DOSYALAR = ["common.ff", "common_final.ff", "common_mp.ff", "ui.ff", "ui_mp.ff",
               "code_post_gfx.ff", "code_post_gfx_final.ff", "code_post_gfx_mp.ff"]
FONT_DOSYALAR = ["gfxfontlib.gfx", "CmFont1_glyphs.gfx", "cm_ig_font1_glyphs.gfx"]
FONT_TAM = "cm_ig_font1.gfx"

# Türkçe harfler -> tek bayt kod (mevcut Latin-1 ç/ö/ü/Ç/Ö/Ü + fontlara eklenen 6 slot)
TR_KOD = {
    "ğ": 0xC0, "Ğ": 0xC1, "ı": 0xC2, "İ": 0xC4, "ş": 0xC8, "Ş": 0xC9,
    "ç": 0xE7, "Ç": 0xC7, "ö": 0xF6, "Ö": 0xD6, "ü": 0xFC, "Ü": 0xDC,
    "â": 0xE2, "Â": 0xC2, "î": 0xEE, "Î": 0xCE, "û": 0xFB, "Û": 0xDB,
}
# Not: 0xC2 ve 0xDB slotları fontlarda ı/û için kullanılmaz; â/î/û yerine
# Türkçe çeviride kullanılmaz (aşağıda sadeleştirilir).
TR_KOD.update({"â": 0x61, "Â": 0x41, "î": 0x69, "Î": 0x49, "û": 0x75, "Û": 0x55})

_CEVIR = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " ",
    "\u0152": "OE", "\u0153": "oe", "\u0130": "İ", "\u0131": "ı",
    "\u200b": "", "\u2122": "TM", "\u00ae": "\u00ae", "\u00a9": "\u00a9",
})


def tr_bayt(s: str) -> bytes:
    s = s.translate(_CEVIR)
    out = bytearray()
    for ch in s:
        o = ord(ch)
        if ch in TR_KOD:
            out.append(TR_KOD[ch])
        elif 0x20 <= o < 0x7F or o < 0x20:
            out.append(o)
        elif 0xA0 <= o <= 0xFE and ch not in ("À", "Á", "Â", "Ä", "È", "É"):
            out.append(o)
        else:
            raise ValueError(f"TR kodlanamayan karakter: {ch!r} U+{o:04X} ({s[:60]!r})")
    return bytes(out)


# ---------------- FastFile ----------------
def ff_coz(b: bytes):
    if b[:4] != b"\x00\x00\x01\xd2":
        raise ValueError("FF baslik/versiyon hatali")
    raw_uzunluk = struct.unpack_from(">I", b, 4)[0]
    zoff = b.find(b"\x78", 0xB0)
    while zoff >= 0:
        try:
            o = zlib.decompressobj()
            raw = o.decompress(b[zoff:])
            if o.eof and len(raw) == raw_uzunluk:
                return b[:zoff], raw, zoff
        except zlib.error:
            pass
        zoff = b.find(b"\x78", zoff + 1)
    raise ValueError("FF zlib akisi bulunamadi")


def ff_paketle(ust: bytes, raw: bytes) -> bytes:
    return ust + zlib.compress(raw, 9)


KEYRE = re.compile(rb"[A-Z][A-Z0-9_\-.:/]{2,}")


def _adaylar(d: bytes):
    out = []
    n = len(d)
    i = 0
    while True:
        i = d.find(b"\xff\xff\xff\xff", i + 1)
        if i < 0 or i + 8 > n:
            break
        st = i - 4
        if st < 0:
            continue
        inline = d[st:st + 4] == b"\xff\xff\xff\xff"
        p = i + 4
        if inline:
            q = d.find(b"\x00", p, p + 8000)
            if q < 0:
                continue
            text = d[p:q]
            if b"\xff" in text or b"\x7f" in text:
                continue
            nh = sum(1 for c in text if c >= 0x80)
            if nh > max(2, len(text) // 10):
                continue
            k0 = q + 1
        else:
            text = None
            k0 = p
        q2 = d.find(b"\x00", k0, k0 + 160)
        if q2 < 0:
            continue
        key = d[k0:q2]
        if not KEYRE.fullmatch(key):
            continue
        if inline and key == b"VERSION" and text == b"2300":
            continue  # code_post_gfx_mp icindeki gercek localize olmayan kayit
        out.append((st, inline, text, key, d[st:st + 4]))
    out.sort(key=lambda r: (r[0], 0 if r[1] else 1))
    # üst üste binen adaylarda en erken başlangıcı al
    res = []
    son = -1
    for r in out:
        if r[0] < son:
            continue
        st, inline, text, key, pre = r
        son = st + (8 + (len(text) + 1 if inline else 0)) + len(key) + 1
        res.append(r)
    return res


def _localize_sayisi(d: bytes) -> int:
    _, _, asset_count, _ = struct.unpack_from(">4I", d, 0)
    pat = b"\x00\x00\x00\x17\xff\xff\xff\xff"
    best = (0, 0)
    i = 0
    while True:
        i = d.find(pat, i)
        if i < 0:
            break
        k = i
        while d[k:k + 8] == pat:
            k += 8
        n = (k - i) // 8
        if n > best[0]:
            best = (n, i)
        i = k
    j = best[1]
    while j - 8 >= 0x10:
        t, p = struct.unpack_from(">II", d, j - 8)
        if p != 0xFFFFFFFF or t > 0x400:
            break
        j -= 8
    tablo_bas = j
    return sum(1 for k in range(asset_count) if struct.unpack_from(">I", d, tablo_bas + 8 * k)[0] == 0x17)


def ff_yamala(src: bytes, cev: dict[str, str], etiket: str):
    ust, raw, _ = ff_coz(src)
    d = bytearray(raw)
    loc_n = _localize_sayisi(raw)
    recs = _adaylar(raw)
    if len(recs) != loc_n:
        raise RuntimeError(f"{etiket}: localize kayit sayisi uyusmuyor: {len(recs)} != {loc_n}")
    # ardışık blokları kur
    runs = []
    cur = []
    pe = None
    for r in recs:
        st, inline, text, key, pre = r
        if pe is not None and st != pe:
            runs.append(cur)
            cur = []
        cur.append(r)
        pe = st + (8 + (len(text) + 1 if inline else 0)) + len(key) + 1
    runs.append(cur)
    degisen = 0
    toplam_tr = 0
    for run in runs:
        parcalar = []  # [eski_bayt_referansi, yeni_metin_bytes(varsa)]
        eski_toplam = 0
        for st, inline, text, key, pre in run:
            if inline:
                eski_toplam += len(text) + 1
        yeni_toplam = 0
        for st, inline, text, key, pre in run:
            if not inline:
                continue
            k = key.decode("latin1")
            if k not in cev:
                raise RuntimeError(f"{etiket}: CSV'de anahtar yok: {k}")
            en = cev[k][0]
            if en.encode("latin1") != text:
                raise RuntimeError(f"{etiket}: EN kaynak uyusmuyor: {k}")
            tb = tr_bayt(cev[k][1])
            if re.findall(rb"[\x01-\x1f]", text) != re.findall(rb"[\x01-\x1f]", tb):
                raise ValueError(f"{etiket}: native control bytes changed: {k}")
            if collections.Counter(re.findall(rb"&&[0-9]+", text)) != collections.Counter(re.findall(rb"&&[0-9]+", tb)):
                raise ValueError(f"{etiket}: numbered variables changed: {k}")
            if re.findall(rb"\^[0-9A-Za-z]|%[0-9.]*[A-Za-z]|\\[A-Za-z]", text) != re.findall(rb"\^[0-9A-Za-z]|%[0-9.]*[A-Za-z]|\\[A-Za-z]", tb):
                raise ValueError(f"{etiket}: formatting markers changed: {k}")
            if len(tb) == 0 and len(text) > 0:
                raise RuntimeError(f"{etiket}: bos ceviri: {k}")
            yeni_toplam += len(tb) + 1
        slack = eski_toplam - yeni_toplam
        if slack < 0:
            raise RuntimeError(f"{etiket}: blok {run[0][0]:#x} ceviri {(-slack)} bayt fazla (kisaltma gerekli)")
        # bosluk dolgusunu uzun metinlere dagit (satir sonu bosluklari gorunmez kalsin)
        idxs = [i for i, r in enumerate(run) if r[1]]
        idxs.sort(key=lambda i: -len(run[i][2]))
        pads = {i: 0 for i in idxs}
        kalan = slack
        # önce en uzun metinlere (soldan hizalı, satır sonu boşluğu görünmez) 12'şer boşluk
        while kalan > 0:
            ilerleme = False
            for i in idxs:
                if kalan <= 0:
                    break
                ver = min(kalan, 12)
                pads[i] += ver
                kalan -= ver
                ilerleme = True
            if not ilerleme:
                break
        buf = bytearray()
        for i, (st, inline, text, key, pre) in enumerate(run):
            if not inline:
                buf += pre + b"\xff\xff\xff\xff" + key + b"\x00"
            else:
                kk = key.decode("latin1")
                tb = tr_bayt(cev[kk][1]) + b" " * pads[i]
                if len(tb) + 1 != len(text) + 1 + (pads[i] - pads[i]):
                    pass
                buf += b"\xff" * 8 + tb + b"\x00" + key + b"\x00"
                if tb != text:
                    degisen += 1
                toplam_tr += 1
        if len(buf) != sum(8 + ((len(r[2]) + 1) if r[1] else 0) + len(r[3]) + 1 for r in run):
            raise RuntimeError(f"{etiket}: blok boyu degisti {run[0][0]:#x}")
        d[run[0][0]:run[0][0] + len(buf)] = buf
    yeni = ff_paketle(ust, bytes(d))
    return yeni, loc_n, degisen, toplam_tr, len(runs)


def _cfx_paketle(hdr: bytes, raw: bytes) -> bytes:
    return bytes(hdr[:4]) + struct.pack("<I", len(raw)) + zlib.compress(raw, 9)


def main():
    if not KAYNAK.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK} (wit extract ile çıkarın)")
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        if okuyucu.fieldnames != ["KEY", "EN", "TR"]:
            raise ValueError("CSV başlıkları KEY,EN,TR olmalı")
        rows = list(okuyucu)
    cev = {}
    for r in rows:
        k = r["KEY"]
        if k in cev:
            raise ValueError(f"CSV yinelenen anahtar: {k}")
        if r.get("TR") is None or "\x00" in r["TR"] or "\x00" in r["EN"]:
            raise ValueError(f"CSV hatalı satır: {k}")
        if re.search(r"(?<=[^\W\d_])\?+(?=[^\W\d_])", r["TR"]) or "\ufffd" in r["TR"]:
            raise ValueError(f"Bozuk Türkçe karakter: {k}")
        if "%s " in r["EN"] and re.search(r"%s[^\W\d_]", r["TR"]):
            raise ValueError(f"Değişken sonrası eksik boşluk: {k}")
        cev[k] = (r["EN"], r["TR"])
    print(f"CSV: {len(rows)} anahtar")

    uretilecek: dict[Path, bytes] = {}
    for fn in FF_DOSYALAR:
        p = KAYNAK / "english" / fn
        b = p.read_bytes()
        yeni_b, loc_n, degisen, toplam_tr, runs = ff_yamala(b, cev, fn)
        hedef = FILES / "english" / fn
        uretilecek[hedef] = yeni_b
        print(f"  {fn}: {len(b)} -> {len(yeni_b)} bayt, {toplam_tr} metin ({degisen} değişti), {runs} blok")

    # Fontlar
    sdir = KAYNAK / "scaleform"
    for fn in FONT_DOSYALAR:
        res = font_patch.patch_subset_font(str(sdir / fn), str(sdir), None, None, debug=False)
        hedef = FILES / "scaleform" / fn
        uretilecek[hedef] = _cfx_paketle(res["hdr"], bytes(res["raw"]))
        for tid in sorted(res["changed_tids"]):
            pg = res["pages"][tid]
            dp = sdir / pg["name"]
            hdr, w, h, pix, tail = font_patch.dds_read(str(dp))
            hedef_dds = FILES / "scaleform" / pg["name"]
            out = hdr + pg["pix"].tobytes() + tail
            uretilecek[hedef_dds] = out
        print(f"  {fn}: {res['font'].ng} glif, atlas sayfaları {sorted(res['changed_tids'])}")
    hdr, _raw, newraw, font = font_patch.patch_full_font(str(sdir / FONT_TAM))
    uretilecek[FILES / "scaleform" / FONT_TAM] = _cfx_paketle(hdr, bytes(newraw))
    print(f"  {FONT_TAM}: {font.ng} glif, Türkçe kod eşlemesi takas edildi")

    if RI_KLASOR.exists():
        assert RI_KLASOR.resolve() == (YAMA / 'riivolution' / ID6).resolve()
        extra = {p for p in RI_KLASOR.rglob("*") if p.is_file()} - set(uretilecek)
        if extra:
            raise ValueError(f"Beklenmeyen dosyalar korunuyor: {extra}")
    for hedef, veri in uretilecek.items():
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(veri)
    xml = riivolution_xml.uret(ID6, YAMA, "007: Quantum of Solace Türkçe Yama",
                               "FastFile localize metinleri + Scaleform Türkçe glifler")
    xml_path=Path(xml)
    xml_path.write_bytes(xml_path.read_bytes().replace(bytes([13,10]),bytes([10])).replace(bytes([10]),bytes([13,10])))
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"XML: {xml}")
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024:.1f} KB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
