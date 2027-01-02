"""MadWorld menü dokuları: subscr/subscr000_us.idd (parça) ve subscr/nl_us.idd (dosya).

Etiketler dokudan otomatik bulunur (kutular) ve numarayla çevrilir. Kalın yazılar oyunun
kendi harfleriyle (baslik_harf), ince köşeli yazılar Electrolize (OFL) ile çizilir.
subscr000'da idd_ui.py'nin bütün dosyayı yazan çıktısına dokunulmaz; iki atlas ayrı
parça olarak üzerine yamalanır.

python menu_yazi.py [--onizle onek]
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_kutu as A  # noqa: E402
import baslik_harf as H  # noqa: E402

G, OYUN, ID6 = A.G, A.OYUN, A.ID6
TPL = 0x1000
PARCA = "subscr/subscr000_us_menu.bin"
TAM = "subscr/nl_us.idd"
BEYAZ, SIYAH = (255, 255, 255, 255), (0, 0, 0, 255)

# atlas -> {kutu numarası ya da birleştirilecek numaralar: Türkçe}
CEVIRI = {
    "s0": {
        1: "BİSTRO", 2: "SINIR", (3, 4): "SUMO ARENASI", 5: "AVLU", 6: "SKOR", (7, 8): "ZİNDAN",
        9: "TAPINAK", 10: "SALLA", (11, 12): "GİRİŞ HANGARI", 13: "YUMRUK", 14: "TESİS", 15: "MÜZİK",
        (16, 17): "ROBOT FABRİKASI", 18: "FREN", (19, 20): "ŞERİT", 21: "SIFIRLA", (22, 23): "KULE",
        24: "SAĞLIK", (25, 26, 27): "ÇILGINLIK RİNGİ", 28: "SIFIRLA", 30: "SOKAK", 31: "AÇI",
        (32, 33): "BÜYÜK PATRON", 34: "DEĞİŞTİR", (36, 37): "MERKEZ GARI", 38: "ŞEHİR MERKEZİ",
        40: "SİLAH", (41, 42, 43): "KIRMIZI HAT", (44, 45, 46): "ÇİN SEDDİ SK.", (49, 50): "66. BÖLGE",
        51: "ALTYAZI", (52, 53): "KUMARHANE", 54: "TESTERE", 55: "TERS YUMRUK", (56, 57): "SİNEMATİK SESİ",
        (58, 59): "VARRIGAN ŞEHRİ", 60: "BÖLÜNMÜŞ EKRAN", (61, 62): "ASYA MAHALLESİ", 63: "KONUM",
        (64, 65): "DELİ ŞATO", 66: "SPİKERLER", (67, 68): "AŞIRI ÖLDÜRME FRAGMANI", (69, 70): "YENİ OYUN",
        71: "HIZLAN", (72, 73): "SIRALAMA MAÇI", (74, 75): "KB KAPIŞMASI", 76: "MOTORU SÜR",
        77: "KONTROLLER", 78: "SES", 79: "GÖRÜNTÜ", (80, 81): "KAYIT VERİSİ", 82: "HARİTA",
        83: "EKRAN", 84: "BİLGİ",
    },
    "s1": {
        0: "KONUM", 1: "VARSAYILAN", 2: "TİTREŞİM", 3: "DİL", 4: "ALTYAZI", 5: "TEK OYUNCU",
        6: "DÜŞMANA KİLİTLEN", 7: "SEÇENEKLER", 8: "ÇOK OYUNCULU", 9: "BÖLÜM", (10, 11): "ALAN SEÇİMİ",
        12: "OYUN YÜKLE", 13: "ALAN VERİSİ", 14: "BAŞLIK", (15, 16): "OYUN KAYDI", (17, 18): "OYUN SESİ",
        19: "KOPYALA", 20: "SİL", 21: "GERİ TAKLA", 22: "APARKAT", 23: "SİLAHLAR", 24: "SEÇ",
        (25, 26): "YERDEN AL", 27: "SALDIR", 29: "SIRALAMA", (31, 32): "VERİ YOK", 33: "İNGİLİZCE",
        34: "İTALYANCA", 35: "VARSAYILAN", 36: "ZOR", 37: "İSPANYOLCA", 38: "KAPALI", 39: "FIRLAT",
        40: "BÖLÜM", 41: "KAMERA", 42: "DURAKLAT", 43: "GERİ DÖN", 45: "AYARLA", 46: "SEÇ",
        47: "CEPHANELİK", 49: "ALAY ET", 50: "ALAN", 51: "DEĞİŞTİR", 52: "EŞYA", 53: "HAREKET",
        54: "OYUN", 55: "YAKALA", 56: "ZIPLA", (57, 58): "TAMAM", 59: "BAŞLA", 61: "SAYFA",
        62: "BASILI TUT", 63: "SÜRE", 64: "AÇIK", 70: "DÖN",
    },
    "n0": {
        0: "PATLAYAN VARİL", 1: "İNSAN ÇÖPLÜĞÜ", (2, 3): "SİNEMATİK SESİ", (4, 5): "AŞIRI ÖLDÜRME FRAGMANI",
        6: "UYARI LEVHASI", 7: "SES", 8: "GÖRÜNTÜ", 9: "HARİTA", 10: "EKRAN", 11: "KONUM",
        12: "VARSAYILAN", 13: "ALTYAZI", 14: "TİTREŞİM", 15: "TEK OYUNCU", 16: "DÜŞMANA KİLİTLEN",
        17: "ÇOK OYUNCULU", 18: "BÖLÜM", (19, 20): "ALAN SEÇİMİ", 21: "ALAN VERİSİ", 22: "BAŞLIK",
        (23, 24): "OYUN KAYDI", 25: "KOPYALA", 26: "SALLA", 27: "SİL", 28: "KONTROLLER",
        (29, 30): "YAĞ VARİLİ", (31, 32): "OYUN SESİ", 33: "İNSAN SOBASI", 34: "HIZLAN", 35: "SPİKERLER",
        36: "SEÇENEKLER", 37: "DURAKLAT", 38: "OYUN YÜKLE", 39: "DİL", 40: "FREN", (41, 42): "KAYIT VERİSİ",
        43: "DEĞİŞTİR", 44: "BÖLÜNMÜŞ EKRAN", 45: "MOTORU SÜR", 46: "İNGİLİZCE", 47: "TESTERE",
        48: "YUMRUK", 49: "GERİ TAKLA", 50: "GÜL ÇALISI", 51: "SİLAHLAR", 52: "APARKAT", 53: "İTALYANCA",
        54: "ALTYAZI",
    },
    "n1": {
        0: "TERS YUMRUK", 1: "PATLAK LASTİK", 2: "KONUM", (3, 4): "YENİ OYUN", 5: "SEÇ", (6, 7): "YERDEN AL",
        8: "SALDIR", 9: "VARSAYILAN", 11: "KAMERA", (12, 13): "VERİ YOK", 14: "BÖLÜM", 15: "DÜŞMAN",
        16: "FIRLAT", 19: "FRANSIZCA", 20: "GERİ DÖN", 21: "YÜKSEK", 22: "SEÇ", 24: "AYARLA", 25: "HAREKET",
        26: "ZOR", 27: "DEĞİŞTİR", 28: "SAYFA", 29: "ALAN", 30: "BAŞLA", 31: "ALAY ET", 32: "OYUN",
        33: "DÖN", 35: "SINIR", 36: "YAKALA", 37: "ZIPLA", 38: "MÜZİK", 39: "SIFIRLA", 40: "SKOR",
        41: "AÇI", 43: "SIFIRLA", 44: "BASILI TUT", 45: "SÜRE", 46: "AÇIK", 48: "KAPALI", (49, 50): "TAMAM",
    },
}
INCE = {
    "s0": {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 26, 27, 30, 32,
           33, 34, 36, 37, 38, 40, 41, 42, 43, 44, 45, 46, 49, 50, 51, 52, 53, 56, 57, 58, 59, 61, 62, 63, 64,
           65, 66, 69, 70, 72, 73, 74, 75, 84},
    "s1": {17, 18, 29, 31, 32, 33, 34, 35, 36, 37, 38, 43, 45, 46, 47, 52, 57, 58, 61, 62, 63, 64},
    "n0": {2, 3, 26, 31, 32, 35, 46, 53, 54},
    "n1": {2, 3, 4, 9, 12, 13, 19, 20, 21, 22, 24, 26, 27, 28, 35, 38, 39, 40, 44, 45, 46, 48, 49, 50},
}
# iki etiketin tek kutuda bulunduğu yerler ve ince etiketler: (kutu, Türkçe, ince)
ELLE = {
    "s0": [((357, 28, 434, 38), "ALAN VERİSİ", True)],
    "s1": [((395, 196, 453, 209), "FRANSIZCA", True), ((456, 196, 508, 209), "YÜKSEK", True)],
    "n1": [((202, 36, 270, 49), "İSPANYOLCA", True), ((281, 36, 356, 49), "SIRALAMA", True)],
}
# siyah zeminli satırlar: (kutu, harf boyu, Türkçe, ince)
SIYAH_SATIR = {
    "s0": [((5, 5, 430, 19), 11, "GÖRÜNTÜ ORTADA DURACAK ŞEKİLDE TELEVİZYONUNUZU AYARLAYIN.", False),
           ((5, 29, 333, 43), 11, "EKRAN KONUMUNU AYARLAMA SEÇENEĞİ", False),
           ((5, 53, 265, 70), 13, "TV EKRAN AYARLARINIZI KONTROL EDİN", False),
           ((5, 80, 241, 96), 10, "YALNIZCA BAZI TELEVİZYONLARDA KULLANILABİLİR.", False),
           ((256, 222, 430, 240), 11, "6. BÖLÜM PATRONU", True)],
}


def kutular(im: Image.Image) -> list[tuple[int, int, int, int]]:
    """Yatayda 6 piksele kadar boşluklar kapatılarak bulunan sözcük kutuları."""
    px, (w, h) = im.getchannel("A").point(lambda v: 255 if v > 90 else 0).load(), im.size
    dolu = set()
    for y in range(h):
        son = -99
        for x in range(w):
            if px[x, y]:
                dolu.update((i, y) for i in range(son if 0 < x - son <= 6 else x, x + 1))
                son = x
    gor, out = set(), []
    for bas in sorted(dolu, key=lambda p: (p[1], p[0])):
        if bas in gor:
            continue
        gor.add(bas)
        yig, xs, ys = [bas], [], []
        while yig:
            cx, cy = yig.pop()
            xs.append(cx)
            ys.append(cy)
            for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if n in dolu and n not in gor:
                    gor.add(n)
                    yig.append(n)
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
        if x1 - x0 >= 8 and 6 <= y1 - y0 <= 22:
            out.append((x0, y0, x1 + 1, y1 + 1))
    return sorted(out, key=lambda k: (k[1] // 12, k[0]))


def ek_harfler(lib: dict) -> dict:
    """Başlık atlasında olmayan V ve Z (aynı üslupta çizilir)."""
    # temiz bir V yok (VIDEO'da I ile yapışık): aynı kalın, eğik üslupta çizilir
    boy = lib["N"][1]
    b = Image.new("L", (400, 400))
    ImageDraw.Draw(b).polygon([(60, 0), (170, 0), (165, 250), (285, 0), (385, 0), (200, 399), (75, 399)], fill=255)
    lib["V"] = (b.crop(b.getbbox()).resize((round(boy * 0.82), boy + 2), Image.Resampling.LANCZOS), boy)
    b = Image.new("L", (400, 400))
    ImageDraw.Draw(b).polygon([(75, 0), (385, 0), (370, 85), (190, 310), (330, 310), (305, 399), (0, 399), (15, 315),
                               (200, 90), (60, 90)], fill=255)
    lib["Z"] = (b.crop(b.getbbox()).resize((round(boy * 0.82), boy + 2), Image.Resampling.LANCZOS), boy)
    w, h = round(boy * 0.22), boy + 2
    nokta = Image.new("L", (w + 4, h))
    ImageDraw.Draw(nokta).polygon([(3, h - w), (w + 3, h - w), (w, h - 1), (0, h - 1)], fill=255)
    lib["."] = (nokta, boy)
    return lib


def ince_maske(metin: str, cap: int) -> tuple[Image.Image, int]:
    """(maske, taban çizgisinin maske içindeki y'si); İ, Ş, Ğ atlas_kutu'da birleştirilir."""
    m, tepe = A.yaz(metin, cap)
    return m, tepe + cap


def yaz(yeni, maske, lib, kutu, metin, ince, cap=None, zemin=(0, 0, 0, 0)):
    x0, y0, x1, y1 = kutu
    en, cap = x1 - x0, cap or y1 - y0
    taban = y1 if zemin[3] == 0 else (y0 + y1 + cap) // 2
    if ince:
        m, mt = ince_maske(metin, cap)
    else:
        buyuk = H.diz(lib, metin, cap, kirp=False)
        m = buyuk.resize((max(1, buyuk.width // 4), max(1, buyuk.height // 4)), Image.Resampling.LANCZOS)
        mt = round(1.45 * cap)
    if m.width > en:
        m = m.resize((en, m.height), Image.Resampling.LANCZOS)
    yeni.paste(zemin, kutu)
    maske.paste(255, kutu)
    px, py = x0 + (en - m.width) // 2, taban - mt
    yeni.paste(BEYAZ, (px, py), m)
    maske.paste(255, (px, py), m.point(lambda v: 255 if v > 20 else 0))


def ciz(ad: str, im: Image.Image, lib: dict) -> tuple[Image.Image, Image.Image]:
    k = kutular(im)
    yeni, maske = im.copy(), Image.new("L", im.size)
    isler = []
    for no, metin in CEVIRI[ad].items():
        nolar = no if isinstance(no, tuple) else (no,)
        kk = [k[i] for i in nolar]
        kutu = (min(a[0] for a in kk), min(a[1] for a in kk), max(a[2] for a in kk), max(a[3] for a in kk))
        isler.append((kutu, metin, nolar[0] in INCE[ad]))
    isler += ELLE.get(ad, [])
    # önce bütün eski yazılar silinir, sonra yazılır: işaretler komşu silme ile kesilmez
    for kutu, _, _ in isler:
        yeni.paste((0, 0, 0, 0), kutu)
        maske.paste(255, kutu)
    for kutu, cap, metin, ince in SIYAH_SATIR.get(ad, []):
        yaz(yeni, maske, lib, kutu, metin, ince, cap, SIYAH)
    for kutu, metin, ince in isler:
        x0, y0, x1, y1 = kutu
        if ince:
            m, mt = ince_maske(metin, y1 - y0 - 1)
        else:
            buyuk = H.diz(lib, metin, y1 - y0, kirp=False)
            m = buyuk.resize((max(1, buyuk.width // 4), max(1, buyuk.height // 4)), Image.Resampling.LANCZOS)
            mt = round(1.45 * (y1 - y0))
        if m.width > x1 - x0:
            m = m.resize((x1 - x0, m.height), Image.Resampling.LANCZOS)
        px, py = x0 + (x1 - x0 - m.width) // 2, y1 - mt
        yeni.paste(BEYAZ, (px, py), m)
        maske.paste(255, (px, py), m.point(lambda v: 255 if v > 20 else 0))
    return yeni, maske


def dokular(b: bytes):
    assert b[TPL:TPL + 4] == bytes.fromhex("0020af30")
    n, tab = struct.unpack_from(">II", b, TPL + 4)
    for i in range(2):
        h, pl = struct.unpack_from(">II", b, TPL + tab + i * 8)
        boy, en, fmt, off = struct.unpack_from(">HHII", b, TPL + h)
        assert (en, boy) == (512, 512) and fmt in (8, 9)
        A.TPL = TPL
        yield TPL + off, fmt, A.palet_coz(b, TPL + pl), en * boy // (2 if fmt == 8 else 1)


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        d = G._cikar(ID6, ["+/files/subscr/subscr000_us.idd", f"+/files/{TAM}", f"+/files/{A.DISK}"], Path(t))
        sub = (d / "subscr/subscr000_us.idd").read_bytes()
        nl = (d / TAM).read_bytes()
        core = (d / A.DISK).read_bytes()
    _, tab = struct.unpack_from(">II", core, TPL + 4)
    ozgun = {}
    for no in (1, 2):
        h, pl = struct.unpack_from(">II", core, TPL + tab + no * 8)
        _, _, fmt, off = struct.unpack_from(">HHII", core, TPL + h)
        A.TPL = TPL
        ozgun[no] = G.ac(core[TPL + off:TPL + off + 1024 * 1024 // 2], 1024, 1024, fmt,
                         A.palet_coz(core, TPL + pl)).convert("RGBA")
    lib = ek_harfler(H.kutuphane(ozgun))

    ciktilar, onizleme = {}, {}
    for on, b in (("s", sub), ("n", nl)):
        out = bytearray(b)
        bloklar = []
        for i, (bas, fmt, pal, boy) in enumerate(dokular(b)):
            veri = b[bas:bas + boy]
            im = G.ac(veri, 512, 512, fmt, pal).convert("RGBA")
            bloklar.append((bas, boy, im))
        for i, (bas, fmt, pal, boy) in enumerate(dokular(b)):
            im = bloklar[i][2]
            yeni, maske = ciz(f"{on}{i}", im, lib)
            kod = bytes(G.kodla(yeni, b[bas:bas + boy], fmt, pal, maske))
            assert len(kod) == boy
            out[bas:bas + boy] = kod
            onizleme[f"{on}{i}"] = G.ac(kod, 512, 512, fmt, pal).convert("RGBA")
        ciktilar[on] = (bytes(out), bloklar)

    yama = OYUN / "yama/riivolution"
    out, bloklar = ciktilar["s"]
    bas, son = bloklar[0][0], bloklar[-1][0] + bloklar[-1][1]
    assert bas % 4 == 0
    (yama / ID6 / "files" / PARCA).write_bytes(out[bas:son])
    (yama / ID6 / "files" / TAM).write_bytes(ciktilar["n"][0])
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl_ = "\r\n" if "\r\n" in s else "\n"
    for parca, ek in (
        (PARCA, f'<file disc="/subscr/subscr000_us.idd" external="{ID6}/files/{PARCA}" offset="{bas:#x}" length="{son - bas:#x}" resize="false" />'),
        (TAM, f'<file disc="/{TAM}" external="{ID6}/files/{TAM}" />'),
    ):
        if f"files/{parca}\"" not in s:
            i = s.rindex("\n", 0, s.index("</patch>")) + 1
            s = s[:i] + "    " + ek + nl_ + s[i:]
    xml.write_bytes(s.encode("utf-8"))
    print(PARCA, hex(bas), hex(son - bas), TAM, len(ciktilar["n"][0]))
    if "--onizle" in sys.argv:
        on = sys.argv[sys.argv.index("--onizle") + 1]
        for ad, im in onizleme.items():
            bg = Image.new("RGBA", im.size, (110, 0, 120, 255))
            bg.alpha_composite(im)
            bg.resize((1536, 1536), 0).save(f"{on}{ad}.png")


if __name__ == "__main__":
    main()
