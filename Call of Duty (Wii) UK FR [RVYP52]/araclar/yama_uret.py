#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RVYP52 — Call of Duty: World at War (Wii) Türkçe yama üreticisi.

Biçim özeti:
  * İngilizce dil dosyaları DATA/files/english/*.ff, "IWffu100" + sürüm
    (00 00 01 9B, big-endian) + tek zlib akışıdır.  Akış açıldığında "zone"
    elde edilir: 56 baytlık başlık (ZoneSize @0x00, BlockSizeLarge @0x18,
    scriptStringCount @0x28, assetCount @0x30), script string havuzu,
    asset tablosu (assetCount x 8 bayt: tür BE + 0xFFFFFFFF) ve asset verisi.
  * Çevrilecek metinler "localize" assetleridir (tür 0x17).  Satır içi
    (inline) kayıtlar: 8 x 0xFF + değer\\0 + ANAHTAR\\0.  Aynı değeri paylaşan
    bazı kayıtlar değer yerine 4 baytlık bir işaretçi/id taşır; bunlar
    değiştirilmez, metinleri kendi satır içi kayıtlarından okunur.
  * Değer baytları Latin-1'dir.  Türkçe'ye özgü ğ, Ğ, ı, İ, ş, Ş için
    fontta boş duran C1 kodları kullanılır (ç, Ç, ö, Ö, ü, Ü zaten Latin-1).

Font yaması:
  * code_post_gfx.ff ve code_post_gfx_mp.ff içindeki tüm oyun fontları
    (fonts/*) aynı 512x1024 I4 (8x8 kutucuklu) "gamefonts_wii" atlasını
    paylaşır.  Atlasın alt boş şeridine (y>=888) her fontun kendi
    g, G, i, I, s, S gliflerinden türetilen 6 Türkçe glif yazılır
    (ğ=g+breve, Ğ=G+breve, ı=noktasız i, İ=noktalı I, ş=s+çengel,
    Ş=S+çengel).
  * 253 glifli fontlarda 0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x9E kodları zaten
    boş kayıt olarak vardır; 206 glifli fontlarda bu kodlar yoktur, bu
    yüzden kullanılmayan ¡¢£¤¥¦ (0xA1..0xA6) kayıtları Türkçe kodlara
    çevrilir.  Yalnızca ASCII içeren iki geliştirici fontu (devfonts_glow,
    bigDevFont) atlanır.
  * Font kayıtları 24 bayttır: letter(u16 BE), x(u8), y(s8), dx(u8),
    genişlik(u8), yükseklik(u8), dy(u8), s0,t0,s1,t1 (4 x float BE).
    UV = ((x+0.5)/512, (y+0.5)/1024, (x+w+0.5)/512, (y+h+0.5)/1024).

Çıktı: yama/riivolution/RVYP52.xml + yama/riivolution/RVYP52/files/english/*.ff
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
import zlib
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "RVYP52"
TEMP = Path(os.environ.get("TEMP", Path.home() / "AppData/Local/Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "english"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
CIKTI_DIL = RI_KLASOR / "files" / "english"

KEYRE = re.compile(rb"^[A-Z][A-Z0-9_]{2,}$")
ALLOWED_CTRL = {9, 10, 13, 1, 2, 3, 4, 5, 6, 8, 14, 17, 18, 19, 20, 21, 22, 23, 24}

# Türkçe özel harflerin bayt karşılıkları
TR_KOD = {"ğ": 0x81, "Ğ": 0x8D, "ı": 0x8F, "İ": 0x90, "ş": 0x9D, "Ş": 0x9E}
TR_KARAKTER = {v: k for k, v in TR_KOD.items()}
DEGISTIR = {
    "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", "–": "-", "—": "-",
    "•": "-", "\u00a0": " ",
}


def tr_kodla(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        if ch in TR_KOD:
            out.append(TR_KOD[ch])
            continue
        ch = DEGISTIR.get(ch, ch)
        for c in ch:
            if ord(c) >= 256 or ord(c) in TR_KARAKTER:
                raise ValueError(f"Desteklenmeyen karakter U+{ord(c):04X}: {s[:80]!r}")
            out.append(ord(c))
    return bytes(out)


def ff_ac(b: bytes) -> bytes:
    if b[:8] != b"IWffu100":
        raise ValueError("IWffu100 başlığı yok")
    if b[8:12] != b"\x00\x00\x01\x9b":
        raise ValueError("Wii WaW sürümü (0x19B) değil")
    stream = zlib.decompressobj()
    data = stream.decompress(b[12:])
    if not stream.eof:
        raise ValueError("Eksik FF zlib akışı")
    return data


def ff_kapat(zone: bytes) -> bytes:
    return b"IWffu100\x00\x00\x01\x9b" + zlib.compress(zone, 9)


def localize_bul(z: bytes, tr: bool = False):
    """Satır içi localize kayıtları: (deger_ofset, deger_uzunluk, anahtar_ofset, anahtar_uzunluk).

    tr=True ise çıktıdaki Türkçe bayt kodları (0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x9E)
    değer içinde geçerli sayılır.
    """
    res = []
    i = 0
    tr_kodlar = set(TR_KOD.values())
    while True:
        i = z.find(b"\xff" * 8, i)
        if i < 0:
            break
        j = i + 8
        e = z.find(b"\0", j)
        if 0 <= e - j < 4000:
            k2 = e + 1
            e2 = z.find(b"\0", k2)
            if 0 < e2 - k2 < 150 and KEYRE.match(z[k2:e2]) and b"_" in z[k2:e2]:
                val = z[j:e]
                if (not any(0x7F <= b < 0xA0 and not (tr and b in tr_kodlar) for b in val)
                        and not any(b < 32 and b not in ALLOWED_CTRL for b in val)):
                    if (not tr and val and sum(1 for b in val if b >= 0x80 or (b < 32 and b not in (9, 10, 13))) > max(2, len(val) // 4)):
                        i += 1
                        continue
                    res.append((j, e - j, k2, e2 - k2))
                    i = e2 + 1
                    continue
        i += 1
    return res


# ------------------------------------------------------------------ font
W, H = 512, 1024
ATLAS_ADI = b"~gamefonts_wii-a\x00"
ATLAS_BOY = 0x40000
TR_SIRA = [0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x9E]
TR_AD = ["gbreve", "Gbreve", "dotlessi", "dottedI", "scedilla", "Scedilla"]
TR_TABAN = ["g", "G", "i", "I", "s", "S"]
YEDEK_206 = [0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0xA6]
BREVE = ["##...##", "##...##", ".#####."]
CEDILLA = ["..##", "..##", "##.."]


def atlas_al(px, x, y):
    t = (y // 8) * (W // 8) + (x // 8)
    idx = (t * 8 + (y % 8)) * 8 + (x % 8)
    b = px[idx // 2]
    return (b >> 4) if idx % 2 == 0 else (b & 15)


def atlas_yaz(px, x, y, v):
    t = (y // 8) * (W // 8) + (x // 8)
    idx = (t * 8 + (y % 8)) * 8 + (x % 8)
    if idx % 2 == 0:
        px[idx // 2] = (px[idx // 2] & 0x0F) | ((v & 15) << 4)
    else:
        px[idx // 2] = (px[idx // 2] & 0xF0) | (v & 15)


def desen_olcekle(pat, w, h):
    ph, pw = len(pat), len(pat[0])
    out = [[0] * w for _ in range(h)]
    for y in range(h):
        sy = min(ph - 1, int(y * ph / h))
        for x in range(w):
            sx = min(pw - 1, int(x * pw / w))
            if pat[sy][sx] == "#":
                out[y][x] = 15
    return out


def glif_uret(taban):
    out = {}

    def kopya(code):
        return [row[:] for row in taban[code][2]]

    def breve_ekle(rows, ad):
        h, w = len(rows), len(rows[0])
        bh = max(2, round(h * 0.25))
        bw = max(3, round(w * 0.62))
        pat = desen_olcekle(BREVE, bw, bh)
        bx = (w - bw) // 2
        new = [[0] * w for _ in range(bh)] + rows
        for y in range(bh):
            for x in range(bw):
                new[y][bx + x] = pat[y][x]
        out[ad] = (w, h + bh, new, bh)

    def cedilla_ekle(rows, ad):
        h, w = len(rows), len(rows[0])
        ch = max(2, round(h * 0.32))
        cw = max(2, round(w * 0.36))
        pat = desen_olcekle(CEDILLA, cw, ch)
        cx = (w - cw) // 2
        new = rows + [[0] * w for _ in range(ch)]
        for y in range(ch):
            for x in range(cw):
                new[h + y][cx + x] = pat[y][x]
        out[ad] = (w, h + ch, new, 0)

    breve_ekle(kopya(ord("g")), "gbreve")
    breve_ekle(kopya(ord("G")), "Gbreve")
    cedilla_ekle(kopya(ord("s")), "scedilla")
    cedilla_ekle(kopya(ord("S")), "Scedilla")

    # noktasız ı: i'nin noktasını (üstteki ayrık satırları) at
    i = kopya(ord("i"))
    ih = len(i)
    gap = None
    for y in range(1, ih):
        if not any(i[y]) and any(i[y - 1]) and any(any(r) for r in i[y + 1:]):
            gap = y
            break
    removed = gap + 1 if gap is not None else max(1, round(ih * 0.15))
    rows = i[removed:]
    out["dotlessi"] = (len(i[0]), len(rows), rows, -removed)

    # noktalı İ: I + nokta
    I = kopya(ord("I"))
    h, w = len(I), len(I[0])
    dh = max(2, round(h * 0.13))
    gap_rows = 1
    dw = max(2, round(w * 0.36))
    xs = [x for r in I for x, v in enumerate(r) if v]
    cx = (min(xs) + max(xs)) // 2 if xs else w // 2
    dx = max(0, min(w - dw, cx - dw // 2))
    new = [[0] * w for _ in range(dh + gap_rows)] + I
    for yy in range(dh):
        for xx in range(dw):
            new[yy][dx + xx] = 15
    out["dottedI"] = (w, h + dh + gap_rows, new, dh + gap_rows)
    return out


def fontlari_bul(z: bytes):
    fonts = []
    for m in re.finditer(rb"\x00\x21", z):
        j = m.start()
        if j + 72 >= len(z):
            continue
        if not (z[j + 24] == 0 and z[j + 25] == 0x22 and z[j + 48] == 0 and z[j + 49] == 0x23):
            continue
        f = struct.unpack_from(">4f", z, j + 8)
        if not all(0 <= v <= 1.1 for v in f):
            continue
        recs = []
        p = j
        while p + 24 <= len(z):
            l, = struct.unpack_from(">H", z, p)
            f = struct.unpack_from(">4f", z, p + 8)
            if l == 0 or l > 0x300 or not all(-0.1 <= v <= 1.2 for v in f):
                break
            recs.append((l, p))
            p += 24
        fonts.append((j, recs))
    return fonts


def font_yamala(z: bytearray, rapor: dict, use_assets=True) -> None:
    """z'yi yerinde (aynı uzunlukta) değiştirir: atlas pikselleri + glif kayıtları."""
    apos = z.find(ATLAS_ADI)
    if apos < 0:
        return
    if use_assets:
        from glif_varliklari import apply
        apply(z,rapor)
        return
    raw = bytearray(z[apos + len(ATLAS_ADI):apos + len(ATLAS_ADI) + ATLAS_BOY])
    if len(raw) != ATLAS_BOY:
        raise ValueError("font atlası eksik")
    # boş şerit gerçekten boş mu?
    fonts = fontlari_bul(z)
    plan = []
    cx, cy, raf = 0, 888, 0
    for _j, recs in fonts:
        if len(recs) == 95:
            continue
        rec_by_code = {}
        for l, p in recs:
            rec_by_code.setdefault(l, p)
        taban = {}
        for c in "gGiIsS":
            p = rec_by_code[ord(c)]
            b = z[p + 2:p + 8]
            f = struct.unpack_from(">4f", z, p + 8)
            x0, y0, w, h = int(f[0] * W), int(f[1] * H), b[3], b[4]
            pix = [[atlas_al(raw, x0 + x, y0 + y) for x in range(w)] for y in range(h)]
            taban[ord(c)] = (w, h, pix)
        uretilen = glif_uret(taban)
        if 0x81 in rec_by_code:
            hedefler = {code: rec_by_code[code] for code in TR_SIRA}
        else:
            hedefler = {code: rec_by_code[sp] for code, sp in zip(TR_SIRA, YEDEK_206)}
        for code, ad, taban_ad in zip(TR_SIRA, TR_AD, TR_TABAN):
            p = hedefler[code]
            pb = rec_by_code[ord(taban_ad)]
            bb = z[pb + 2:pb + 8]
            by = struct.unpack_from(">b", z, pb + 3)[0]
            w, h, rows, dy_top = uretilen[ad]
            if cx + w > W:
                cx = 0
                cy += raf
                raf = 0
            if cy + h > H:
                raise ValueError("font atlasında boş yer kalmadı")
            px0, py0 = cx, cy
            for yy in range(h):
                for xx in range(w):
                    atlas_yaz(raw, px0 + xx, py0 + yy, rows[yy][xx])
            cx += w + 1
            raf = max(raf, h)
            new_y = max(-128, by - dy_top)
            alanlar = bytes([bb[0], new_y & 0xFF, bb[2], w, h, bb[5]])
            u0 = (px0 + 0.5) / W
            v0 = (py0 + 0.5) / H
            u1 = (px0 + w + 0.5) / W
            v1 = (py0 + h + 0.5) / H
            plan.append((p, code, alanlar, struct.pack(">4f", u0, v0, u1, v1)))
    for p, code, alanlar, fl in plan:
        struct.pack_into(">H", z, p, code)
        z[p + 2:p + 8] = alanlar
        z[p + 8:p + 24] = fl
    z[apos + len(ATLAS_ADI):apos + len(ATLAS_ADI) + ATLAS_BOY] = raw
    rapor["glif"] = len(plan)
    rapor["font"] = sum(1 for _j, r in fonts if len(r) != 95)
    rapor["atlas_y"] = cy + raf


# ------------------------------------------------------------------ metin
# Keep the start of every key, asset and shared string at its native offset.
def fixed_text(old, value):
    encoded = tr_kodla(value)
    if len(encoded) > len(old):
        return old
    return encoded.ljust(len(old), b' ')

def metin_yamala(z: bytes, tr: dict) -> tuple[bytes, int]:
    out = bytearray(z)
    changes = 0
    for vs, vl, ks, kl in localize_bul(z):
        key = z[ks:ks+kl].decode('ascii')
        old = z[vs:vs+vl]
        value = fixed_text(old, tr[key])
        if old != value:
            out[vs:vs+vl] = value
            changes += 1
    return bytes(out), changes


# Never infer output scope from a partial source extraction or directory contents.
EXPECTED = frozenset((
    "ber1.ff", "ber2.ff", "ber3.ff", "ber3b.ff", "code_post_gfx.ff",
    "code_post_gfx_mp.ff", "common.ff", "common_mp.ff", "credits.ff", "mak.ff",
    "oki2.ff", "oki3.ff", "pel1.ff", "pel1a.ff", "pel1b.ff", "pel2a.ff",
    "pel2b.ff", "see1.ff", "see2.ff", "sniper.ff",
))

def digest_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        while b := f.read(8 * 1024 * 1024):
            h.update(b)
    return h.hexdigest()

def preflight():
    import xml.etree.ElementTree as ET
    import json
    xml = YAMA / "riivolution" / (ID6 + ".xml")
    assert xml.is_file(), "Existing verified XML is required; no patch changes made"
    assert CIKTI_DIL.resolve().is_relative_to(OYUN.resolve())
    xbytes = xml.read_bytes()
    root = ET.fromstring(xbytes)
    assert root.tag == "wiidisc" and root.attrib["root"] == "/riivolution"
    assert root.find("id").attrib["game"] == "RVYP"
    names = []
    for node in root.findall("./patch/file"):
        disc = node.get("disc")
        assert disc.startswith("/english/")
        name = disc.removeprefix("/english/")
        assert Path(name).name == name and name in EXPECTED
        assert node.get("external") == f"{ID6}/files/english/{name}"
        names.append(name)
    assert len(names) == len(set(names)) and set(names) == EXPECTED
    assert CSV.is_file(), "Translation table missing; no patch changes made"
    proof = json.loads((OYUN / "varliklar/glifler/glif_manifest.json").read_text(encoding="utf8"))
    selected = {Path(r["FST"]).name: r["source_ff_sha"] for r in proof["identities"]}
    alternative = TEMP / "opencode/wii" / ID6 / "control-audit/DATA/files/english"
    source = {}
    missing = []
    for name in sorted(EXPECTED):
        p = KAYNAK / name
        if not p.is_file():
            q = alternative / name
            if name in selected and q.is_file() and digest_file(q) == selected[name]:
                p = q
            else:
                missing.append(name)
                continue
        assert p.resolve().parent == p.parent.resolve(), f"Unexpected source target: {name}"
        with p.open("rb") as f:
            assert f.read(12) == bytes.fromhex("49576666753130300000019b"), name
        source[name] = p
    if missing:
        raise FileNotFoundError(f"{len(source)}/{len(EXPECTED)} required original FF available; missing {len(missing)}: {', '.join(missing)}. Existing XML and payloads preserved.")
    existing = {}
    for name in EXPECTED:
        p = CIKTI_DIL / name
        assert p.is_file() and p.resolve().parent == CIKTI_DIL.resolve(), f"Expected previous payload missing: {name}"
        existing[name] = digest_file(p)
    return xml, xbytes, source, existing

class RollbackFailed(RuntimeError):
    """Keep the staging directory and original backups for manual recovery."""

def publish_expected(stage, staged, previous, xml, xml_before, target_dir):
    changed = sorted(name for name, (_, h) in staged.items() if h != previous[name])
    if set(staged) != set(previous) or not set(staged) <= EXPECTED:
        raise RuntimeError("Unexpected patch target set")
    backups = {}
    for name in changed:
        dest = target_dir / name
        if dest.resolve().parent != target_dir.resolve() or staged[name][0].resolve().parent != stage.resolve():
            raise RuntimeError("Unexpected patch path")
        backup = stage / (name + ".previous")
        try:
            os.link(dest, backup)
        except PermissionError:
            import shutil
            with dest.open("rb") as src, backup.open("xb") as dst:
                shutil.copyfileobj(src, dst)
        if digest_file(backup) != previous[name]:
            raise RuntimeError("Existing payload changed before publication")
        backups[name] = backup
    published = []
    try:
        for name in changed:
            dest = target_dir / name
            if digest_file(dest) != previous[name]:
                raise RuntimeError("Existing payload changed before publication")
            os.replace(staged[name][0], dest)
            published.append(name)
            if digest_file(dest) != staged[name][1]:
                raise RuntimeError("Published payload mismatch")
        if xml.read_bytes() != xml_before:
            raise RuntimeError("Existing XML changed during publication")
    except BaseException as e:
        failed = []
        for name in reversed(published):
            try:
                os.replace(backups[name], target_dir / name)
            except OSError:
                failed.append(name)
        if failed:
            raise RollbackFailed(f"Rollback incomplete; original backups retained in {stage}: {', '.join(failed)}") from e
        raise
    return changed

def main() -> int:
    import argparse
    import tempfile
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--preflight", action="store_true", help="Check source availability without modifying any output")
    options.add_argument("--check", action="store_true", help="Stage all expected payloads, compare existing bytes and never publish")
    args = parser.parse_args()
    try:
        xml, xml_before, sources, previous = preflight()
    except (AssertionError, OSError, ValueError) as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 1
    if args.preflight:
        print(f"Preflight HATA 0: {len(sources)} exact expected sources, XML and previous payloads unchanged")
        return 0
    tr = {}
    csv_before = digest_file(CSV)
    with CSV.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = r["ANAHTAR"]
            if key in tr:
                raise ValueError(f"Yinelenen anahtar: {key}")
            tr_kodla(r["TR"])
            tr[key] = r["TR"]
    stageparent = OYUN / "calisma"
    assert stageparent.resolve().is_relative_to(OYUN.resolve())
    stageparent.mkdir(exist_ok=True)
    total_changes = 0
    stage = Path(tempfile.mkdtemp(prefix="RVYP52-stage-", dir=stageparent)).resolve()
    if stage.parent != stageparent.resolve():
        raise RuntimeError("Unexpected staging path")
    keep_stage = False
    try:
        staged = {}
        source_hashes = {}
        import hashlib
        for name, p in sorted(sources.items()):
            b = p.read_bytes()
            source_hashes[name] = hashlib.sha256(b).hexdigest()
            z = ff_ac(b)
            z2, deg = metin_yamala(z, tr)
            assert deg or b"~gamefonts_wii-a" in z2, f"Expected target no longer produced: {name}"
            report = {}
            if b"~gamefonts_wii-a" in z2:
                zz = bytearray(z2)
                font_yamala(zz, report)
                z2 = bytes(zz)
            payload = ff_kapat(z2)
            assert ff_ac(payload) == z2
            path = stage / name
            path.write_bytes(payload)
            staged[name] = (path, hashlib.sha256(payload).hexdigest())
            total_changes += deg
        assert set(staged) == EXPECTED
        assert xml.read_bytes() == xml_before and digest_file(CSV) == csv_before, "Input/XML changed during staged build"
        assert all(digest_file(p) == source_hashes[name] for name, p in sources.items()), "Source changed during staged build"
        assert all(digest_file(CIKTI_DIL / name) == h for name, h in previous.items()), "Existing patch changed during staged build"
        changed = sorted(name for name, (_, h) in staged.items() if h != previous[name])
        if args.check:
            if changed:
                print("HATA: staged output differs from current patch: " + ", ".join(changed), file=sys.stderr)
                return 1
            print(f"HATA 0: {len(staged)} complete FF payloads byte-identical; XML unchanged")
            return 0
        changed = publish_expected(stage, staged, previous, xml, xml_before, CIKTI_DIL)
    except RollbackFailed:
        keep_stage = True
        raise
    finally:
        if not keep_stage:
            # Delete only the immediate, known stage files created here. Preserve
            # unexpected entries rather than issuing any recursive filesystem operation.
            for name in EXPECTED:
                for q in (stage / name, stage / (name + ".previous")):
                    if q.is_file():
                        q.unlink()
            if not any(stage.iterdir()):
                stage.rmdir()
    print(f"Produced {len(EXPECTED)} expected FF; {len(changed)} replaced, {total_changes} text changes; XML unchanged.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
