#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Punch-Out!! [R7PP01] .res font atlasina Turkce glifler ekler ve yamayi uretir."""
from __future__ import annotations
import csv, re, struct, sys
from pathlib import Path
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml

ID6 = "R7PP01"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\R7PP01\kaynak\DATA\files\art\fe")
YAMA = OYUN / "yama"
CSV = OYUN / "ceviri/nloc.csv"
NLOC = K / "english.loc"
TOKEN = re.compile(r"\{[^{}]+\}")
PAGE = 0x60
PAGE_SIZE = 0xAAB00
HDR = 0x60  # doku verisi 32 bayt hizalı; 0x58 okumak harfleri kaydırır
FOOTER = 0x155660
ROW_H = 72
PAGE_W = 512


def deswizzle(d):
    a = np.frombuffer(d, dtype=np.uint8).reshape(128, 128, 4, 4, 2).transpose(0, 2, 1, 3, 4).reshape(512, 512, 2)
    return a.copy()


def swizzle(a):
    return a.reshape(128, 4, 128, 4, 2).transpose(0, 2, 1, 3, 4).reshape(-1).tobytes()


MIP_BOYLARI = (512, 256, 128, 64, 32, 16, 8, 4)  # sayfa başlığındaki 8 mipmap düzeyi


def rgb5a3_coz(a):
    """(h, w, 2) bayt çiftlerinden (h, w, 4) RGBA."""
    v = (a[..., 0].astype(np.int32) << 8) | a[..., 1]
    dolu = v >= 0x8000
    kanal = lambda kaydirma, maske, tepe: ((v >> kaydirma) & maske) * 255.0 / tepe
    rgb = [np.where(dolu, kanal(s5, 31, 31), kanal(s4, 15, 15)) for s5, s4 in ((10, 8), (5, 4), (0, 0))]
    return np.stack(rgb + [np.where(dolu, 255.0, kanal(12, 7, 7))], axis=-1)


def rgb5a3_yaz(c):
    alfa = np.rint(c[..., 3] * 7 / 255).astype(np.int32)
    r5, g5, b5 = (np.rint(c[..., i] * 31 / 255).astype(np.int32) for i in range(3))
    r4, g4, b4 = (np.rint(c[..., i] * 15 / 255).astype(np.int32) for i in range(3))
    v = np.where(alfa == 7, 0x8000 | r5 << 10 | g5 << 5 | b5, alfa << 12 | r4 << 8 | g4 << 4 | b4)
    return np.stack([v >> 8, v & 255], axis=-1).astype(np.uint8)


def mip_yaz(raw, base, a):
    """Taban atlas (RGB5A3) ve küçültülmüş kopyaları yazar; oyun ekrana küçük kopyalardan çizer."""
    o = base
    renk = rgb5a3_coz(a)
    for boy in MIP_BOYLARI:
        if a.shape[0] != boy:
            dortlu = renk.reshape(boy, 2, boy, 2, 4)
            alfa = dortlu[..., 3:]
            toplam = alfa.sum(axis=(1, 3))
            rgb = (dortlu[..., :3] * alfa).sum(axis=(1, 3)) / np.maximum(toplam, 1)  # saydam pikselin rengi karışmaz
            renk = np.concatenate([rgb, toplam / 4], axis=-1)
            a = rgb5a3_yaz(renk)
        k = boy // 4
        raw[o:o + boy * boy * 2] = a.reshape(k, 4, k, 4, 2).transpose(0, 2, 1, 3, 4).reshape(-1).tobytes()
        o += boy * boy * 2


def pack(glyphs):
    """glyphs: [(char, f1, w, f3)] -> [(page,row,x,char,f1,w,f3)]"""
    out = []
    page = row = x = 0
    for ch, f1, w, f3 in glyphs:
        if x + w > 512 and x > 0:
            row += 1; x = 0
        if row >= 7:
            page += 1; row = 0; x = 0
        out.append([page, row, x, ch, f1, w, f3])
        x += w
    return out


def duzlemler(cell):
    """RGB5A3 hücreden (beyaz dolgu, toplam örtü) düzlemleri; dış çizgi örtüde, dolgu dışında kalır."""
    c = rgb5a3_coz(cell)
    return c[..., 0] * c[..., 3] / 255, c[..., 3].copy()


def birlestir(dolgu, ortu):
    acik = np.minimum(dolgu * 255 / np.maximum(ortu, 1), 255)
    return rgb5a3_yaz(np.stack([acik, acik, acik, ortu], axis=-1))


def kabart(dolgu, r2=10):
    """Dolgunun çevresine fonttaki gibi yaklaşık 3 piksellik dış çizgi örtüsü."""
    h, w = dolgu.shape
    p = np.pad(dolgu, 3)
    return np.max([p[3 + y:3 + y + h, 3 + x:3 + x + w]
                   for y in range(-3, 4) for x in range(-3, 4) if x * x + y * y <= r2], axis=0)


def satirlar(dolgu):
    return np.where((dolgu > 128).any(axis=1))[0]


def sutun_ortasi(dolgu):
    x = np.where((dolgu > 128).any(axis=0))[0]
    return (x.min() + x.max()) / 2, x.max() - x.min() + 1


def isaret_ekle(cell, maske):
    dolgu, ortu = duzlemler(cell)
    return birlestir(np.maximum(dolgu, maske), np.maximum(ortu, kabart(maske)))


def nokta_bloku(i_cell):
    """i harfinin nokta dolgusu ve gövdenin başladığı satır."""
    dolgu, _ = duzlemler(i_cell)
    y = satirlar(dolgu)
    son = next(a for a, b in zip(y, y[1:]) if b != a + 1)
    govde = next(b for a, b in zip(y, y[1:]) if b != a + 1)
    parca = dolgu[y[0]:son + 1]
    x = np.where((parca > 128).any(axis=0))[0]
    return parca[:, x.min() - 1:x.max() + 2], govde


def noktasiz_i(i_cell):
    dolgu, ortu = duzlemler(i_cell)
    govde = nokta_bloku(i_cell)[1]
    dolgu[:govde] = 0
    ortu[:govde] = kabart(dolgu)[:govde]
    return birlestir(dolgu, ortu)


def nokta_ekle(cell, i_cell):
    nokta = nokta_bloku(i_cell)[0]
    dolgu = duzlemler(cell)[0]
    h, w = nokta.shape
    alt = satirlar(dolgu)[0] - 4
    ust = max(3, alt - h + 1)
    sol = int(round(sutun_ortasi(dolgu)[0] - (w - 1) / 2))
    maske = np.zeros_like(dolgu)
    maske[ust:ust + h, sol:sol + w] = nokta[:, :maske.shape[1] - sol]
    return isaret_ekle(cell, maske)


def cizgi(boyut, noktalar, kalinlik=3):
    from PIL import Image, ImageDraw
    h, w = boyut
    buyuk = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(buyuk).line([(x * 4, y * 4) for x, y in noktalar], fill=255, width=kalinlik * 4, joint="curve")
    return np.array(buyuk.resize((w, h), Image.Resampling.BOX), dtype=np.float64)


def breve_ekle(cell):
    dolgu = duzlemler(cell)[0]
    orta, en = sutun_ortasi(dolgu)
    alt = satirlar(dolgu)[0] - 4
    ust = max(2, alt - 6)
    r = max(4.0, en * 0.28)
    yol = [(orta + 0.5 + r * t, ust + 1.5 + (1 - t * t) * (alt - ust - 2)) for t in np.linspace(-1, 1, 9)]
    return isaret_ekle(cell, cizgi(dolgu.shape, yol))


def cedilla_ekle(cell):
    dolgu = duzlemler(cell)[0]
    x = sutun_ortasi(dolgu)[0] + 0.5
    y = satirlar(dolgu)[-1]
    yol = [(x, y - 1), (x, y + 3), (x + 2.5, y + 5), (x + 1.5, y + 7.5), (x - 3.5, y + 8)]
    return isaret_ekle(cell, cizgi(dolgu.shape, yol))


def harfler(cell):
    """cell(ch) özgün hücreyi verir; Türkçe glif kodu -> yeni hücre."""
    i = cell("i")
    return {
        "305": noktasiz_i(i),                  # ı
        "304": nokta_ekle(cell("I"), i),       # İ
        "287": breve_ekle(cell("g")),          # ğ
        "286": breve_ekle(cell("G")),          # Ğ
        "351": cedilla_ekle(cell("s")),        # ş
        "350": cedilla_ekle(cell("S")),        # Ş
    }


def glyph_ekle(font_path: Path, out_path: Path) -> dict:
    raw = bytearray(font_path.read_bytes())
    foot = raw[FOOTER:].split(b"END", 1)[0]
    gl = re.findall(r"Glyph (\S+) Width (\d+) (\d+) (-?\d+)", foot.decode("latin1"), flags=re.IGNORECASE)
    gl = [(c, int(a), int(b), int(d)) for c, a, b, d in gl]
    pos = pack(gl)
    by_char = {p[3]: p for p in pos}
    imgs = []
    for pi in (0, 1):
        base = PAGE + pi * PAGE_SIZE + HDR
        imgs.append(deswizzle(bytes(raw[base:base + 524288])))

    def cell(ch):
        p = by_char[ch]
        return imgs[p[0]][p[1] * ROW_H:(p[1] + 1) * ROW_H, p[2]:p[2] + p[5]].copy()

    yeni_cells = harfler(cell)
    # metrikler kaynak gliflerden
    kaynak = {"305": "i", "304": "I", "287": "g", "286": "G", "351": "s", "350": "S"}
    yeni_gl = []
    for kod in ["287", "286", "305", "304", "351", "350"]:
        g = by_char[kaynak[kod]]
        yeni_gl.append((kod, g[4], g[5], g[6]))
    # Oyun glif listesini kod sırasıyla arıyor: sona eklenen harf bulunamayıp boş çiziliyor.
    tum = list(gl)
    for g in yeni_gl:
        i = next((i for i, t in enumerate(tum) if len(t[0]) > 2 and int(t[0]) > int(g[0])), len(tum))
        tum.insert(i, g)
    tum_pos = pack(tum)
    ozgun = {p[3]: cell(p[3]) for p in pos}
    assert max(p[0] for p in tum_pos) < len(imgs)
    for img in imgs:
        img[:] = 0
    for p in tum_pos:
        page, row, x, ch, f1, w, f3 = p
        if ch in ozgun:
            imgs[page][row * ROW_H:(row + 1) * ROW_H, x:x + w] = ozgun[ch]
            continue
        c = yeni_cells[ch]
        import os,json,hashlib
        from PIL import Image
        if os.environ.get('R7PP01_GLYPH_MODE','saved')!='generated':
            root=OYUN/'varliklar/native_glyphs';entry=json.loads((root/'manifest.json').read_text(encoding='utf8'))[font_path.name]
            assert entry['source_sha256']==hashlib.sha256(font_path.read_bytes()).hexdigest()
            spec=entry['glyphs'][ch];assert spec['native_cell']==[page,x,row*ROW_H,w,[f1,w,f3]]
            with Image.open(root/spec['file']) as image:
                assert image.mode=='LA' and image.size==(w,ROW_H);c=np.array(image,dtype=np.uint8)
        assert c.shape[1] == w, (ch, c.shape[1], w)
        imgs[page][row * ROW_H:(row + 1) * ROW_H, x:x + w] = c
    for pi in (0, 1):
        base = PAGE + pi * PAGE_SIZE + HDR
        mip_yaz(raw, base, imgs[pi])
    # footer'ı yeniden yaz
    satirlar = foot.split(b"\r\n")
    for c, a, b, d in sorted(yeni_gl, key=lambda g: int(g[0])):
        sonraki = tum[next(i for i, t in enumerate(tum) if t[0] == c) + 1:]
        hedef = next(t[0] for t in sonraki if t[0] not in {g[0] for g in yeni_gl})
        i = next(i for i, s in enumerate(satirlar) if s.split()[:2] == [b"Glyph", hedef.encode()])
        satirlar.insert(i, f"Glyph {c} Width {a} {b} {d}".encode("latin1"))
    yeni_foot = b"\r\n".join(satirlar)
    # RES directory entry stores exact footer byte size including END; file is 32-byte aligned.
    original_footer = len(foot) + 3
    if struct.unpack_from(">I", raw, 0x40)[0] != original_footer:
        raise ValueError("Font descriptor size disagrees with native footer")
    struct.pack_into(">I", raw, 0x40, len(yeni_foot) + 3)
    yeni_raw = bytearray(raw[:FOOTER] + yeni_foot + b"END")
    yeni_raw += b"\0" * (-len(yeni_raw) % 32)
    print("footer boy", len(yeni_raw), len(raw))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(bytes(yeni_raw))
    return {"eski": len(gl), "yeni": len(tum), "son": tum_pos[-1]}


def nloc_oku(raw):
    if raw[:4] != b"NLOC" or len(raw) < 20:
        raise ValueError("Invalid NLOC header")
    version, locale, count, encoding = struct.unpack_from(">4I", raw, 4)
    if (version, count, encoding) != (1, 899, 1):
        raise ValueError("Unexpected NLOC descriptor")
    base = 20 + count * 8
    entries = [struct.unpack_from(">II", raw, 20 + i * 8) for i in range(count)]
    if len({x[0] for x in entries}) != count or len({x[1] for x in entries}) != count:
        raise ValueError("Duplicate key or offset")
    strings = [None] * count
    expected = base
    for i, (_, off) in sorted(enumerate(entries), key=lambda e: e[1][1]):
        pos = base + 2 * off
        if pos != expected:
            raise ValueError("Noncontiguous NLOC pool")
        end = pos
        while end + 2 <= len(raw) and raw[end:end+2] != b"\0\0":
            end += 2
        if end + 2 > len(raw):
            raise ValueError("Missing NLOC terminator")
        strings[i] = raw[pos:end].decode("utf-16-be")
        expected = end + 2
    if expected != len(raw):
        raise ValueError("Unexpected NLOC trailing data")
    return entries, strings


def nloc_uret(raw, rows):
    entries, strings = nloc_oku(raw)
    if len(rows) != len(entries):
        raise ValueError("CSV record count")
    texts = []
    for i, (row, original) in enumerate(zip(rows, strings)):
        if row["anahtar"] != f"msg_{i}" or row["EN"] != original:
            raise ValueError(f"CSV/native source mismatch: {i}")
        text = row["TR"] if row["TR"].strip() else original
        if TOKEN.findall(text) != TOKEN.findall(original):
            raise ValueError(f"Control-code mismatch: {i}")
        texts.append(text)
    pool = bytearray(); newoff = {}
    for i, (_, off) in sorted(enumerate(entries), key=lambda e: e[1][1]):
        newoff[i] = len(pool) // 2
        pool += texts[i].encode("utf-16-be") + b"\0\0"
    output = raw[:20] + b"".join(struct.pack(">II", key, newoff[i]) for i, (key, _) in enumerate(entries)) + pool
    check, actual = nloc_oku(output)
    assert [x[0] for x in check] == [x[0] for x in entries] and actual == texts
    return bytes(output)


def main() -> int:
    hedef = YAMA / "riivolution" / ID6
    with CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    output = nloc_uret(NLOC.read_bytes(), rows)
    for fn in ["northamerican_genevacndn36.res", "northamerican_geo36.res"]:
        bilgi = glyph_ekle(K / "fonts" / fn, hedef / "files/art/fe/fonts" / fn)
        print(fn, bilgi)
    uk=(K/'ukenglish.loc').read_bytes()
    keys,_=nloc_oku(uk)
    actual,texts=nloc_oku(output)
    if [k for k,_ in keys]!=[k for k,_ in actual]:raise ValueError('UK NLOC anahtarları farklı')
    uk_output=uk[:20]+output[20:]
    assert nloc_oku(uk_output)[1]==texts
    (hedef / 'files/art/fe/ukenglish.loc').write_bytes(uk_output)
    (hedef / "files/art/fe/english.loc").write_bytes(output)
    print(f"NLOC: {len(rows)} records, {len(output)} bytes")
    xml = riivolution_xml.uret(ID6, YAMA, "Punch-Out!! Türkçe Yama", "NLOC çevirisi + .res font Türkçe glifler")
    print("XML:", xml)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
