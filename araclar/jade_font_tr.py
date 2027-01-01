"""ABBA / Michael Jackson oyun fontuna Türkçe harf ekler (Ğ ğ İ ı Ş ş ç).

Ekrandaki yazıyı .bf içindeki Jade motoru fontu çizer:
- Harf tablosu (fff... kaydı): boy, dec0, ölçek, adet; adet × (u16 kod, u16 sıra);
  adet × 34 bayt (u16 sıra, sol, sağ, alt, üst doku koordinatı, 4 ölçü).
  Ölçüler: sol pay, satır üstünden uzaklık, sağ pay, taban çizgisinin altı (eksi).
- Harf dokuları (fef... kaydı): MJ 1024x1024 CMPR, ABBA 512x512 CMPR ya da I8;
  bazılarında bir küçük (mip) düzey vardır. Harfler dokuda baş aşağı durur.
  MJ'de ayrı bir renk dokusu harflerin altını beyaza boyar.

Eksik harfler fontun kendi parçalarından birleştirilip dokunun boş yerine yazılır.
Harfler zaten varsa hiçbir şey değişmez.

Kullanım (mevcut yamalı .bf üzerinde):  python araclar/jade_font_tr.py S2EP41|SMOY41
"""
import importlib.util
import os
import struct
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

import uef_cmpr as cm

EKLENECEK = "ĞğİıŞşç"


def _tablo_oku(c):
    """Parça harf tablosuysa (harita, kayıtlar) döndürür."""
    if len(c) < 20 or c[4:8] != b"\xde\xc0\x04\x00" or struct.unpack_from("<I", c)[0] != len(c) - 4:
        return None
    n, n2 = struct.unpack_from("<HH", c, 16)
    if n != n2 or len(c) != 20 + 38 * n:
        return None
    harita = [struct.unpack_from("<HH", c, 20 + 4 * i) for i in range(n)]
    taban = 20 + 4 * n
    return harita, [c[taban + 34 * i:taban + 34 * (i + 1)] for i in range(n)]


def _tablo_yaz(c, harita, kayitlar):
    n = len(harita)
    govde = (c[4:16] + struct.pack("<HH", n, n)
             + b"".join(struct.pack("<HH", *h) for h in harita) + b"".join(kayitlar))
    return struct.pack("<I", len(govde)) + govde


def _al(doku, kayit):
    """(baş yukarı harf resmi, [sol, üst, sağ, alt] piksel ölçüsü)."""
    W, H = doku.size
    u0, u1, v0, v1, *olcu = struct.unpack_from("<8f", kayit, 2)
    assert u0 < u1 and v0 < v1, "beklenmeyen harf yönü"
    g = doku.crop((int(u0 * W), int(v0 * H), int(u1 * W) + 1, int(v1 * H) + 1))
    return g.transpose(Image.FLIP_TOP_BOTTOM), [round(x * W) for x in olcu]


def _murekkep(g):
    return g.point(lambda v: 255 if v > 96 else 0).getbbox()


def _ekle(g, olcu, isaret, x, y):
    """İşareti (x, y)'ye koyar; taşarsa harf karesini üstten/alttan büyütür."""
    ust = max(0, 1 - y)
    alt = max(0, y + isaret.height + 1 - g.height)
    t = Image.new("L", (g.width, g.height + ust + alt))
    t.paste(g, (0, ust))
    kat = Image.new("L", t.size)
    kat.paste(isaret, (x, y + ust))
    sol, tepe, sag, dip = olcu
    return ImageChops.lighter(t, kat), [sol, tepe - ust, sag, dip - alt]


def _nokta(g):
    """'i' harfinin noktası."""
    x0, y0, x1, y1 = _murekkep(g)
    parlak = [g.crop((0, y, g.width, y + 1)).getextrema()[1] > 96 for y in range(g.height)]
    son = next(y for y in range(y0, y1) if not parlak[y])
    parca = g.crop((0, max(0, y0 - 1), g.width, son + 1))
    return parca.crop(parca.getbbox())


def _kavis(en, boy):
    b = Image.new("L", (en * 4, boy * 4))
    ImageDraw.Draw(b).arc((2, -boy * 4, en * 4 - 3, boy * 4 - 3), 0, 180, fill=255, width=boy * 2)
    return b.resize((en, boy), Image.LANCZOS)


def _cengel(al, var):
    """ç'nin (yoksa Ç'nin), c'nin altında kalan kuyruğu."""
    c, co = al("c" if var("ç") else "C")
    ced, cedo = al("ç" if var("ç") else "Ç")
    dip = co[1] + _murekkep(c)[3]          # c'nin alt kenarı (satır koordinatı)
    parca = ced.crop((0, dip - cedo[1] - 1, ced.width, ced.height))
    return parca.crop(parca.getbbox())


def _harf_kur(ch, al, var):
    taban = {"İ": "I", "ı": "i", "Ğ": "G", "ğ": "g", "Ş": "S", "ş": "s", "ç": "c"}[ch]
    g, olcu = al(taban)
    x0, y0, x1, y1 = _murekkep(g)
    orta = (x0 + x1) // 2
    if ch == "ı":
        ust = y0 + _nokta(g).height + 1
        while g.crop((0, ust, g.width, ust + 1)).getextrema()[1] <= 96:
            ust += 1
        g = g.copy()
        g.paste(0, (0, 0, g.width, ust - 1))
        return g, olcu, taban
    if ch == "İ":
        isaret = _nokta(al("i")[0])
        return (*_ekle(g, olcu, isaret, orta - isaret.width // 2, y0 - isaret.height - 2), taban)
    if ch in "Ğğ":
        gx0, gy0, gx1, gy1 = _murekkep(al("G")[0])
        isaret = _kavis((gx1 - gx0) * 2 // 3, max(6, (gy1 - gy0) // 5))
        return (*_ekle(g, olcu, isaret, orta - isaret.width // 2, y0 - isaret.height - 2), taban)
    isaret = _cengel(al, var)
    return (*_ekle(g, olcu, isaret, orta - isaret.width // 2, y1 - 2), taban)


def _bos_yer(dolu, w, h):
    W, H = dolu.size
    for x in range(W - w, -1, -8):
        x -= x % 8
        for y in range(0, H - h + 1, 8):
            if not dolu.crop((x, y, x + w, y + h)).getbbox():
                return x, y
    raise ValueError("fontun dokusunda boş yer yok")


class Doku:
    """16 baytlık başlık + CMPR ya da I8 düzey 0 (+ yarı boy mip)."""

    def __init__(self, ham):
        self.ham = bytearray(ham)
        self.w, self.h = struct.unpack_from("<HH", ham, 12)
        alan = self.w * self.h
        self.i8 = len(ham) - 16 >= alan
        self.duzey = alan if self.i8 else alan // 2
        self.mipli = len(ham) - 16 >= self.duzey * 5 // 4

    def _karolar(self, w, h):
        i = 16 if w == self.w else 16 + self.duzey
        for by in range(0, h, 4):
            for bx in range(0, w, 8):
                for y in range(4):
                    yield i, bx, by + y
                    i += 8

    def coz(self):
        if not self.i8:
            return cm._coz(self.ham[16:16 + self.duzey], self.w, self.h)
        im = Image.new("L", (self.w, self.h))
        px = im.load()
        for i, x, y in self._karolar(self.w, self.h):
            for k in range(8):
                px[x + k, y] = self.ham[i + k]
        return im

    def yaz(self, im, x, y, w, h):
        """im (düzey boyunda) içindeki kutuyu dokuya işler."""
        gen, yuk = im.size
        px = im.load()
        if self.i8:
            for i, bx, by in self._karolar(gen, yuk):
                if x - 8 < bx < x + w and y <= by < y + h:
                    self.ham[i:i + 8] = bytes(px[bx + k, by] for k in range(8))
            return
        taban = 16 if gen == self.w else 16 + self.duzey
        for i, bx, by in cm._bloklar(gen, yuk):
            if x - 4 < bx < x + w and y - 4 < by < y + h:
                self.ham[taban + i:taban + i + 8] = cm._blok_kodla(px, bx, by)


def _ekle_font(d, veriler, degisen, ad, anahtar, rapor):
    parcalar = cm._parcalar(d)
    bas, boy = parcalar[anahtar][0]
    harita, kayitlar = _tablo_oku(d[bas:bas + boy])
    sira = {k: i for k, i in harita}

    def var(ch):
        return ord(ch) in sira

    eksik = [ch for ch in EKLENECEK if not var(ch)]
    if not eksik or not all(map(var, "GgIiSscC")) or not (var("ç") or var("Ç")):
        return d
    # malzemeler: tablo anahtarını içerir, doku anahtarıyla biter
    anahtarlar = []
    for m, my in parcalar.items():
        mb, mboy = my[0]
        if mboy < 64 and m != anahtar and struct.pack("<I", anahtar) in d[mb:mb + mboy]:
            anahtarlar.append(struct.unpack_from("<I", d, mb + mboy - 4)[0])
    doku_ad = "fef" + ad[3:]
    dd = degisen.get(doku_ad, veriler[doku_ad])
    dp = cm._parcalar(dd)
    dokular = {}
    for t in anahtarlar:
        tb, tboy = dp[t][0]
        doku = Doku(dd[tb:tb + tboy])
        if doku.w >= 64:  # küçücük düz renk dokusuna dokunulmaz
            dokular[t] = (doku, doku.coz())

    # harf taşıyan dokular; neredeyse tamamen beyaz olan renk dokusudur
    def beyaz_mi(im):
        return sum(im.histogram()[250:]) > im.width * im.height * 0.9

    harfli = [im for _, im in dokular.values() if not beyaz_mi(im)]
    assert harfli, "font dokusu bulunamadı"
    asil = harfli[-1]
    W, H = asil.size

    def al(ch):
        return _al(asil, kayitlar[sira[ord(ch)]])

    dolu = asil.point(lambda v: 255 if v > 24 else 0)
    ciz = ImageDraw.Draw(dolu)
    for r in kayitlar:
        u0, u1, v0, v1 = struct.unpack_from("<4f", r, 2)
        if 0 <= u0 < u1 <= 1 and 0 <= v0 < v1 <= 1:
            ciz.rectangle((u0 * W - 1, v0 * H - 1, u1 * W + 1, v1 * H + 1), fill=255)
    yeni_harita, yeni_kayitlar = list(harita), list(kayitlar)
    hucreler = []
    for ch in eksik:
        g, olcu, taban = _harf_kur(ch, al, var)
        kw, kh = (g.width + 9) // 8 * 8, (g.height + 9) // 8 * 8
        x, y = _bos_yer(dolu, kw, kh)
        ciz.rectangle((x, y, x + kw - 1, y + kh - 1), fill=255)
        hucreler.append((x, y, kw, kh, g.transpose(Image.FLIP_TOP_BOTTOM)))
        no = len(yeni_kayitlar)
        kayit = bytearray(kayitlar[sira[ord(taban)]])
        struct.pack_into("<H8f", kayit, 0, no,
                         (x + 1.5) / W, (x + g.width + 0.5) / W,
                         (y + 1.5) / H, (y + g.height + 0.5) / H,
                         olcu[0] / W, olcu[1] / H, olcu[2] / W, olcu[3] / H)
        yeni_kayitlar.append(bytes(kayit))
        yeni_harita.append((ord(ch), no))
    for doku, im in dokular.values():
        assert im.size == (W, H)
        renk = beyaz_mi(im)
        im = im.copy()
        for x, y, kw, kh, g in hucreler:
            im.paste(255 if renk else 0, (x, y, x + kw, y + kh))
            if not renk:
                im.paste(g, (x + 1, y + 1))
        kucuk = im.resize((W // 2, H // 2), Image.BOX)
        for x, y, kw, kh, _ in hucreler:
            doku.yaz(im, x, y, kw, kh)
            if doku.mipli:
                doku.yaz(kucuk, x // 2, y // 2, kw // 2, kh // 2)
    degisen[doku_ad] = cm._degistir(dd, {t: dp[t][:1] for t in dokular},
                                    {t: bytes(doku.ham) for t, (doku, _) in dokular.items()})
    # aynı anahtarın boş atıf kopyaları olabilir; yalnız tablonun kendisi değişir
    d = cm._degistir(d, {anahtar: [(bas, boy)]},
                     {anahtar: _tablo_yaz(d[bas:bas + boy], yeni_harita, yeni_kayitlar)})
    degisen[ad] = d
    rapor.append((ad, f"{anahtar:08x}", "".join(eksik), len(yeni_harita), f"{W}x{H}"))
    return d


def yamala(veriler: dict, rapor=None) -> dict:
    """{kayıt adı: veri} alır; değişen kayıtları döndürür."""
    rapor = [] if rapor is None else rapor
    degisen = {}
    for ad, d in veriler.items():
        if not ad.startswith("fff"):
            continue
        tablolar = [a for a, y in cm._parcalar(d).items()
                    if _tablo_oku(d[y[0][0]:y[0][0] + y[0][1]])]
        for anahtar in tablolar:
            d = _ekle_font(d, veriler, degisen, ad, anahtar, rapor)
    return degisen


FONT_KAYITLARI = ["fff19953.bin", "fef19953.bin"]


def kayit_yamalari(b, kayitlar, oku) -> dict:
    """Özgün .bf'ten yazı tipi kayıtlarını okuyup değişenleri döndürür."""
    return yamala({k["ad"]: oku(b, k) for k in kayitlar
                   if k["slot"] and k["ad"] in FONT_KAYITLARI})


def main():
    oid = sys.argv[1]
    repo = Path(__file__).resolve().parent.parent
    oyun = next(repo.glob(f"*[[]{oid}]"))
    sys.path[:0] = [str(oyun / "araclar"), str(repo / "araclar")]
    spec = importlib.util.spec_from_file_location("oyun_yama", oyun / "araclar" / "yama_uret.py")
    y = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(y)
    bf = next((oyun / "yama" / "riivolution" / oid / "files").glob("*.bf"))
    b = bf.read_bytes()
    if hasattr(y, "abe_sabitler"):
        kayitlar = y.abe_kayitlar(b, y.abe_sabitler(b)[0])
    else:
        kayitlar = y.abe_kayitlar(b)
    veriler = {}
    for kt in kayitlar:
        if kt["slot"] and kt["ad"].startswith(("fff", "fef")) and kt["ad"].endswith(".bin") \
                and struct.unpack_from("<I", b, kt["off"] + 12)[0] in (2, 4):
            veriler[kt["ad"]] = y.abe_veri_oku(b, kt)
    rapor = []
    degisen = yamala(veriler, rapor)
    print(rapor or "eksik harf yok")
    if not degisen:
        return
    yeni_bf = y.abe_yeniden_kur(b, kayitlar, degisen)
    gecici = bf.with_suffix(".tmp")
    gecici.write_bytes(yeni_bf)
    os.replace(gecici, bf)
    print(f"{bf.name}: {len(b)} -> {len(yeni_bf)} bayt")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    main()
