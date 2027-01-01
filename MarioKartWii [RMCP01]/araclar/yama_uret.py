#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mario Kart Channel [RMCP01] Türkçe yama üreticisi.

- Metin: DATA/files/Scene/UI/*_[EFGIS].szs (Yaz0 + U8) içindeki
  Common.bmg / Menu.bmg / Race.bmg / StaffRoll.bmg / Number.bmg dosyaları.
  MKWii BMG: MESGbmg1; INF1 16 bayt başlık + 8 baytlık girişler (u32 metin
  ofseti + u32 öznitelik), DAT1 UTF-16BE dizeler (0x001A/x0802 gibi 16-bit
  kontrol birimleri), MID1 mesaj kimlik tablosu. İngilizce BMG şablonları
  ceviri/messages.csv ile Türkçeye çevrilir; aynı Türkçe BMG tüm dillerin
  (E/F/G/I/S) arşivlerine yazılır; MID1 ve giriş öznitelikleri korunur.
- Font: DATA/files/Scene/UI/Font.szs (Yaz0 + U8) içindeki
  kart_kanji_font.brfnt (RFNT fmt 2 IA4, cmap 851) fontuna brfnt_tr ile
  ğ, Ğ, ı, İ, ş, Ş eklenir (ç, Ç, ö, Ö, ü, Ü zaten vardı). Özel amaçlı
  fontlar (indicator/number/rodan/extension; fmt 5 veya sınırlı alt kümeler)
  değiştirilmez.
- Çıktı: yama/riivolution/RMCP01.xml + 50 UI .szs + Font.szs = 51 dosya.
"""
from __future__ import annotations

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
from font_dogrula import verify_archive
import riivolution_xml  # noqa: E402

ID6 = "RMCP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak"
CSV = OYUN / "ceviri" / "messages.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
TOKD = re.compile(r"⟦([0-9A-Fa-f]+)⟧")


# ---------------------------------------------------------------- Yaz0 / U8
def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray(); p = 0x10
    while len(out) < n:
        fl = b[p]; p += 1
        for i in range(8):
            if len(out) >= n: break
            if fl & (0x80 >> i):
                out.append(b[p]); p += 1
            else:
                a, bb = b[p], b[p + 1]; p += 2
                d = ((a & 0xF) << 8) | bb; ln = a >> 4
                if ln == 0: ln = b[p] + 0x12; p += 1
                else: ln += 2
                for _ in range(ln): out.append(out[-d - 1])
    return bytes(out)


def yaz0_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]; p += len(parca)
        fl = 0
        for i in range(len(parca)): fl |= 0x80 >> i
        out.append(fl); out += parca
    return bytes(out)


def u8_ayir(b: bytes):
    """U8 düğümlerini düz liste olarak döndürür: [(node_off, type, name, data_off, size)]."""
    mag, ro, hs, doff = struct.unpack_from(">4I", b, 0)
    assert mag == 0x55AA382D
    total = struct.unpack_from(">I", b, ro + 8)[0]
    sb = ro + total * 12
    out = []
    for i in range(total):
        o = ro + i * 12; typ = b[o]
        no = int.from_bytes(b[o + 1:o + 4], "big")
        do, sz = struct.unpack_from(">II", b, o + 4)
        if typ == 0:
            e = b.index(b"\x00", sb + no)
            out.append((o, typ, b[sb + no:e].decode("latin1"), do, sz))
    return ro, hs, doff, out


def u8_yenile(b: bytes, repl: dict[str, bytes]) -> bytes:
    ro, hs, doff, nodes = u8_ayir(b)
    prefix = bytearray(b[:doff])
    newdata = bytearray(); cur = doff
    for o, typ, name, do, sz in sorted(nodes, key=lambda x: x[3]):
        pad = (-cur) & 0x1F
        if pad: newdata += b"\x00" * pad; cur += pad
        veri = repl.get(name, b[do:do + sz])
        struct.pack_into(">II", prefix, o + 4, cur, len(veri))
        newdata += veri; cur += len(veri)
    pad = (-cur) & 0x1F
    if pad: newdata += b"\x00" * pad
    return bytes(prefix) + bytes(newdata)


# ---------------------------------------------------------------- BMG (MKWii)
def escape_units_end(us, i: int) -> int:
    """Bir 0x001A BMG komutunun sonunu (16-bit birim indeksi) bulur."""
    if i + 1 >= len(us):
        raise ValueError("Eksik BMG kontrol komutu")
    length = us[i + 1] >> 8
    end = i + length // 2
    if length < 4 or length % 2 or end > len(us):
        raise ValueError(f"Geçersiz BMG kontrol komutu uzunluğu: {length}")
    return end


def bmg_oku(bm: bytes):
    if bm[:8] != b"MESGbmg1" or bm[0x20:0x24] != b"INF1":
        raise ValueError("Geçersiz BMG başlığı veya INF1")
    inf = 0x20
    inf_sz = struct.unpack_from(">I", bm, inf + 4)[0]
    cnt, esz = struct.unpack_from(">HH", bm, inf + 8)
    if esz != 8 or inf_sz < 0x10 + cnt * esz:
        raise ValueError("Geçersiz MKWii INF1")
    dat = inf + inf_sz
    if bm[dat:dat + 4] != b"DAT1":
        raise ValueError("DAT1 bulunamadı")
    dsz = struct.unpack_from(">I", bm, dat + 4)[0]
    pay = dat + 8
    end = dat + dsz
    if dsz < 10 or end > len(bm):
        raise ValueError("Geçersiz DAT1 boyutu")
    msgs = []
    for i in range(cnt):
        off, _attr = struct.unpack_from(">II", bm, inf + 0x10 + i * esz)
        if off == 0:
            msgs.append(None)
            continue
        if off % 2 or pay + off + 2 > end:
            raise ValueError(f"Geçersiz DAT1 ofseti [{i}]: {off}")
        p = pay + off
        us = []
        while p + 2 <= end:
            u = struct.unpack_from(">H", bm, p)[0]
            if u == 0:
                break
            if u == 0x001A:
                # Uzunluk baytı baştaki 001A dahil tüm komutun bayt sayısıdır.
                # Parametreler 0000 ve normal karakter gibi görünen birimler içerebilir.
                if p + 4 > end:
                    raise ValueError(f"Eksik BMG kontrol komutu [{i}]")
                ln = bm[p + 2]
                if ln < 4 or ln % 2 or p + ln > end:
                    raise ValueError(f"Geçersiz BMG kontrol komutu [{i}]: {ln}")
                us.extend(struct.unpack_from(">" + "H" * (ln // 2), bm, p))
                p += ln
            else:
                us.append(u)
                p += 2
        else:
            raise ValueError(f"NUL sonlandırıcı bulunamadı [{i}]")
        msgs.append(us)
    return msgs, end


def units_disp(us) -> str:
    out = []
    i = 0
    while i < len(us):
        u = us[i]
        if u == 0x0A:
            out.append("\n")
            i += 1
        elif 0x20 <= u <= 0x7E:
            out.append(chr(u))
            i += 1
        else:
            j = i
            while j < len(us) and us[j] != 0x0A and not (0x20 <= us[j] <= 0x7E):
                j = escape_units_end(us, j) if us[j] == 0x001A else j + 1
            out.append("⟦" + "".join("%04X" % x for x in us[i:j]) + "⟧")
            i = j
    return "".join(out)


def disp_units(s: str):
    out = []
    i = 0

    def append_text(text):
        if "⟦" in text or "⟧" in text:
            raise ValueError("Geçersiz HEX token")
        b = text.encode("utf-16-be")
        out.extend(struct.unpack(">" + "H" * (len(b) // 2), b))

    for m in TOKD.finditer(s):
        append_text(s[i:m.start()])
        h = m.group(1)
        if len(h) % 4:
            raise ValueError(f"16-bit olmayan HEX token: {m.group(0)}")
        out.extend(int(h[k:k + 4], 16) for k in range(0, len(h), 4))
        i = m.end()
    append_text(s[i:])
    return out


def escape_sequences(us):
    """Yalnız tam kontrol komutlarını, içerdiği NUL/ASCII dahil korur."""
    result = []
    i = 0
    while i < len(us):
        if us[i] == 0x001A:
            end = escape_units_end(us, i)
            result.append(tuple(us[i:end]))
            i = end
        elif us[i] == 0:
            raise ValueError("Kontrol komutu dışında NUL")
        else:
            i += 1
    return result


def translated_units(us, tr_map):
    if us is None:
        return None
    s = units_disp(us)
    tr = tr_map.get(s)
    nus = disp_units(tr) if tr is not None and tr != "" else us
    if escape_sequences(us) != escape_sequences(nus):
        raise ValueError(f"Kontrol komutu değişti: {s[:80]!r}")
    return nus


def bmg_yaz(bm: bytes, tr_map: dict[str, str]) -> bytes:
    msgs, mid1_off = bmg_oku(bm)
    inf = 0x20
    inf_sz = struct.unpack_from(">I", bm, inf + 4)[0]
    inf_b = bytearray(bm[inf:inf + inf_sz])
    # Ofset 0 boş/olmayan girişler için ayrılmıştır. İlk gerçek mesaj 2'den başlar.
    payload = bytearray(b"\x00\x00")
    offs = {}
    for i, us in enumerate(msgs):
        if us is None:
            continue
        nus = translated_units(us, tr_map)
        key = tuple(nus)
        if key not in offs:
            offs[key] = len(payload)
            for u in nus:
                payload += struct.pack(">H", u)
            payload += b"\x00\x00"
        struct.pack_into(">I", inf_b, 0x10 + i * 8, offs[key])
    # Orijinal DAT1 bölümü 32 bayt hizalıdır; MID1 başlığını aynı hizaya getir.
    payload += b"\x00" * (-(8 + len(payload)) & 0x1F)
    dat1 = b"DAT1" + struct.pack(">I", 8 + len(payload)) + bytes(payload)
    mid1 = bm[mid1_off:]
    header = bytearray(bm[:0x20])
    total = 0x20 + len(inf_b) + len(dat1) + len(mid1)
    struct.pack_into(">I", header, 8, total)
    out = bytes(header) + bytes(inf_b) + dat1 + mid1
    assert len(out) == total
    return out


def bmg_dogrula(source: bytes, output: bytes, tr_map: dict[str, str]) -> None:
    src, src_mid = bmg_oku(source)
    dst, dst_mid = bmg_oku(output)
    if len(src) != len(dst) or source[src_mid:] != output[dst_mid:]:
        raise RuntimeError("BMG mesaj sayısı veya MID1 değişti")
    if source[:8] + source[12:32] != output[:8] + output[12:32]:
        raise RuntimeError("BMG başlık alanları değişti")
    src_inf = struct.unpack_from(">I", source, 0x24)[0]
    dst_inf = struct.unpack_from(">I", output, 0x24)[0]
    if src_inf != dst_inf:
        raise RuntimeError("INF1 boyutu değişti")
    a = bytearray(source[0x20:0x20 + src_inf])
    b = bytearray(output[0x20:0x20 + dst_inf])
    for i in range(len(src)):
        # Yalnız DAT1 işaretçileri değişebilir.
        off = 0x10 + i * 8
        a[off:off + 4] = b"\x00" * 4
        b[off:off + 4] = b"\x00" * 4
        if translated_units(src[i], tr_map) != dst[i]:
            raise RuntimeError(f"BMG doğrulama hatası [{i}]")
    if a != b:
        raise RuntimeError("INF1 öznitelikleri değişti")


# ---------------------------------------------------------------- Kaynak ve CSV
TEMPLATES = {
    "Award_E.szs": ("Common.bmg", "Menu.bmg", "Race.bmg"),
    "MenuOther_E.szs": ("StaffRoll.bmg",),
    "Race_E.szs": ("Number.bmg",),
}
LANGUAGES = "EFGIS"


def source_templates(src_ui: Path):
    sources = {}
    for archive, names in TEMPLATES.items():
        b = yaz0_ac((src_ui / archive).read_bytes())
        _ro, _hs, _do, nodes = u8_ayir(b)
        for _o, _t, nm, do, sz in nodes:
            if nm in names:
                if nm in sources or b[do:do + 8] != b"MESGbmg1":
                    raise RuntimeError(f"Geçersiz kaynak şablon: {archive}/{nm}")
                sources[nm] = b[do:do + sz]
    expected = {nm for names in TEMPLATES.values() for nm in names}
    if set(sources) != expected:
        raise RuntimeError(f"Eksik BMG şablonları: {expected - set(sources)}")
    return sources


def source_keys(sources):
    return {units_disp(us) for bm in sources.values() for us in bmg_oku(bm)[0] if us}


def csv_map(csv_path: Path):
    with csv_path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    result = {r["EN"]: r["TR"] for r in rows}
    if len(result) != len(rows):
        raise ValueError("CSV'de yinelenen EN anahtarları var")
    return result


def extract_csv(sources, output: Path, known_tr=None):
    """Kaynaktan tam EN anahtarlarını çıkarır; mevcut çıktı üzerine yazmaz."""
    keys = sorted(source_keys(sources))
    known_tr = known_tr or {}
    with output.open("x", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(("EN", "TR"))
        writer.writerows((key, known_tr.get(key, "")) for key in keys)
    print(f"{len(keys)} benzersiz kaynak metin -> {output}")


# ---------------------------------------------------------------- Ana
def font_uret(src_ui, tr_map):
    # Font.szs: kart_kanji_font.brfnt
    kullanilan = {
        ch for tr in tr_map.values() for ch in TOKD.sub("", tr) if ch not in "\n\r"
    }
    fb = yaz0_ac((src_ui / "Font.szs").read_bytes())
    _ro, _hs, _do, fnodes = u8_ayir(fb)
    repl = {}
    for _o, _t, nm, do, sz in fnodes:
        if nm != "kart_kanji_font.brfnt":
            continue
        data = fb[do:do + sz]
        yeni, rapor = brfnt_tr.font_isle(data, kullanilan)
        import font_assets
        yeni = font_assets.apply(data, yeni)
        f = brfnt_tr.Font(yeni)
        eksik = sorted(c for c in "ÇĞİÖŞÜçğıöşü" if ord(c) not in f.cmap)
        if eksik:
            raise RuntimeError(f"kart_kanji_font eksik: {eksik}")
        eksik_metin = sorted(c for c in kullanilan if ord(c) not in f.cmap)
        if eksik_metin:
            raise RuntimeError(f"kart_kanji_font metin glifleri eksik: {eksik_metin}")
        repl[nm] = yeni
        print(f"  Font.szs/{nm}: {len(data)} -> {len(yeni)} bayt, cmap {len(f.cmap)}")
    if "kart_kanji_font.brfnt" not in repl:
        raise RuntimeError("kart_kanji_font.brfnt bulunamadı")
    result = yaz0_sik(u8_yenile(fb, repl))
    verify_archive(fb, yaz0_ac(result), "kart_kanji_font.brfnt", kullanilan)
    return result


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description="Mario Kart Wii BMG çeviri ve yama üretimi")
    ap.add_argument("--source-ui", type=Path, default=KAYNAK / "DATA" / "files" / "Scene" / "UI")
    ap.add_argument("--csv", type=Path, default=CSV)
    ap.add_argument("--output-dir", type=Path, default=YAMA, help="Riivolution çıktı kökü")
    ap.add_argument("--extract-csv", type=Path, help="Tam kaynak anahtarlarını yeni CSV'ye yaz; bilinen TR'leri koru")
    ap.add_argument("--font-only", action="store_true", help="Sadece özgün Font.szs arşivini yeniden üret")
    args = ap.parse_args(argv)

    src_ui = args.source_ui
    if not src_ui.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {src_ui}")
    sources = source_templates(src_ui)
    if args.extract_csv is not None:
        extract_csv(sources, args.extract_csv, csv_map(args.csv) if args.csv.is_file() else {})
        return

    tr_map = csv_map(args.csv)
    keys = source_keys(sources)
    if keys != set(tr_map):
        missing = keys - set(tr_map)
        stale = set(tr_map) - keys
        raise RuntimeError(f"CSV kaynak anahtarlarıyla eşleşmiyor: {len(missing)} eksik, {len(stale)} artık")
    print(f"CSV: {len(tr_map)} benzersiz metin")

    if args.font_only:
        result=font_uret(src_ui,tr_map)
        hedef=args.output_dir/"riivolution"/ID6/"files/Scene/UI/Font.szs"
        hedef.parent.mkdir(parents=True,exist_ok=True)
        if not hedef.exists() or hedef.read_bytes()!=result: hedef.write_bytes(result)
        print("HATA0")
        return

    # İngilizce kaynak şablonlardan üret; her mesajı orijinal tam birimlerle doğrula.
    yeni_bmg = {}
    for nm, original in sources.items():
        yeni = bmg_yaz(original, tr_map)
        bmg_dogrula(original, yeni, tr_map)
        yeni_bmg[nm] = yeni
        print(f"  {nm}: {len(original)} -> {len(yeni)} bayt")

    # Yalnız tanımlı dil arşivlerini hazırla. Her veri parçası yazmadan önce doğrulanır.
    artifacts = {}
    for p in sorted(src_ui.glob("*_?.szs")):
        if p.stem[-1] not in LANGUAGES:
            continue
        b = yaz0_ac(p.read_bytes())
        _ro, _hs, _do, nodes = u8_ayir(b)
        repl = {nm: yeni_bmg[nm] for _o, _t, nm, _do2, _sz in nodes if nm in yeni_bmg}
        if not repl:
            continue
        yeni_b = u8_yenile(b, repl)
        result = yaz0_sik(yeni_b)
        rebuilt = yaz0_ac(result)
        _ro, _hs, _do, rebuilt_nodes = u8_ayir(rebuilt)
        before = {nm: b[do:do + sz] for _o, _t, nm, do, sz in nodes}
        after = {nm: rebuilt[do:do + sz] for _o, _t, nm, do, sz in rebuilt_nodes}
        if set(before) != set(after) or any(after[nm] != repl.get(nm, orig) for nm, orig in before.items()):
            raise RuntimeError(f"U8 doğrulama hatası: {p.name}")
        artifacts[Path("files/Scene/UI") / p.name] = result
    print(f"  {len(artifacts)} UI arşivi hazırlandı")

    artifacts[Path("files/Scene/UI/Font.szs")] = font_uret(src_ui, tr_map)

    # Mevcut dizini silme. Beklenmeyen dosyaları koru ve yeni XML'e yanlışlıkla ekleme.
    ri_klasor = args.output_dir / "riivolution" / ID6
    existing = {p.relative_to(ri_klasor) for p in ri_klasor.rglob("*") if p.is_file()}
    unexpected = existing - set(artifacts)
    if unexpected:
        raise RuntimeError(f"Çıktıda beklenmeyen dosyalar var; silinmedi: {sorted(map(str, unexpected))}")
    for rel, data in artifacts.items():
        hedef = ri_klasor / rel
        hedef.parent.mkdir(parents=True, exist_ok=True)
        if not hedef.exists() or hedef.read_bytes() != data:
            hedef.write_bytes(data)

    riivolution_xml.uret(
        ID6, args.output_dir, "Mario Kart Channel Türkçe Yama",
        "Türkçe BMG mesajları (Common/Menu/Race/StaffRoll/Number) + kart_kanji_font Türkçe glifleri",
    )
    print(f"{len(artifacts)} dosya, {sum(len(b) for b in artifacts.values()) / 1024 / 1024:.2f} MB -> {ri_klasor}")


if __name__ == "__main__":
    main()
