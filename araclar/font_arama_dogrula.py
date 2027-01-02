#!/usr/bin/env python3
"""Yamadaki RFNT fontlarında Türkçe harfleri Wii kütüphanesinin (NW4R) aradığı gibi arar.

Oyun, CMAP zincirinde kodu aralığına alan **ilk** bloğa bakar ve tarama (scan) tablosunda
**ikili arama** yapar. Bu yüzden CMAP'i sözlüğe okuyup "harf var" demek yetmez: sırasız bir
tarama tablosu ya da önceki bir bloğun gölgelediği kod oyunda boş/kutu görünür.

    python -X utf8 araclar/font_arama_dogrula.py [--id ID6]          # salt okunur
    python -X utf8 araclar/font_arama_dogrula.py --onar [--id ID6]   # yerinde onar

Yama dosyalarını Yaz0/LZ10/LZ11 açarak içlerindeki `RFNT`/`RFNA` fontlarını bulur.
Dış çizgili (IA4/IA8) fontlarda Türkçe işaretin çevresinde koyu çizgi yoksa harf açık zeminde
görünmez (ğ, g gibi okunur); bu da aynı komutlarla bulunur ve onarılır.

GFA gibi başka sıkıştırmaların içindeki fontlar kapsam dışıdır.
"""
from __future__ import annotations

import argparse
import struct
from pathlib import Path

import brfnt_tr
import strap_ortak

REPO = Path(__file__).resolve().parents[1]
HARFLER = "çÇğĞıİöÖşŞüÜ"
EKLENEN = dict(zip("ğĞşŞİ", "gGsSI"))  # üreticilerin işaret eklediği harfler ve kökleri


def finf_konumu(f: bytes) -> int:
    """FINF bloğu; RFNA'da ondan önce GLGR bloğu vardır."""
    p = int.from_bytes(f[12:14], "big")
    while p + 8 <= len(f) and f[p:p + 4] != b"FINF":
        boy = int.from_bytes(f[p + 4:p + 8], "big")
        if boy < 8:
            break
        p += boy
    return p


def bloklar(f: bytes):
    """CMAP zinciri: (ilk kod, son kod, yöntem, veri başlangıcı)."""
    finf = finf_konumu(f)
    p = int.from_bytes(f[finf + 24:finf + 28], "big")
    gorulen = set()
    while 8 <= p <= len(f) - 12 and p not in gorulen and f[p - 8:p - 4] == b"CMAP":
        gorulen.add(p)
        bas, son, yontem, _, sonraki = struct.unpack_from(">HHHHI", f, p)
        yield bas, son, yontem, p + 12
        p = sonraki


def bul(f: bytes, zincir: list, kod: int) -> int | None:
    for bas, son, yontem, veri in zincir:
        if not bas <= kod <= son:
            continue
        if yontem == 0:
            g = int.from_bytes(f[veri:veri + 2], "big") + kod - bas
        elif yontem == 1:
            g = int.from_bytes(f[veri + 2 * (kod - bas):veri + 2 * (kod - bas) + 2], "big")
        else:
            alt, ust = 0, int.from_bytes(f[veri:veri + 2], "big") - 1
            g = 0xFFFF
            while alt <= ust:
                orta = (alt + ust) // 2
                c, gid = struct.unpack_from(">HH", f, veri + 2 + 4 * orta)
                if c < kod:
                    alt = orta + 1
                elif c > kod:
                    ust = orta - 1
                else:
                    g = gid
                    break
        return None if g == 0xFFFF else g
    return None


def konumlar(veri: bytes):
    """Düz verideki RFNT ve RFNA (sıkıştırılmış dokulu) font başlıklarının (konum, boy) değerleri."""
    for imza in (b"RFNT\xfe\xff", b"RFNA\xfe\xff"):
        i = 0
        while (i := veri.find(imza, i)) >= 0:
            boy = int.from_bytes(veri[i + 8:i + 12], "big")
            if 64 <= boy <= len(veri) - i:
                yield i, boy
            i += 4


def fontlar(veri: bytes):
    try:
        veri = strap_ortak.coz(veri)[0]
    except (IndexError, ValueError):
        pass
    for i, boy in konumlar(veri):
        yield veri[i:i + boy]


def birlesik(f: bytes) -> dict:
    """Tüm CMAP bloklarının amaçlanan eşlemesi; sonraki blok öncekini ezer."""
    m = {}
    for bas, son, yontem, veri in bloklar(f):
        if yontem == 0:
            g = int.from_bytes(f[veri:veri + 2], "big")
            m.update((c, g + c - bas) for c in range(bas, son + 1))
        elif yontem == 1:
            for c in range(bas, son + 1):
                g = int.from_bytes(f[veri + 2 * (c - bas):veri + 2 * (c - bas) + 2], "big")
                if g != 0xFFFF:
                    m[c] = g
        else:
            for i in range(int.from_bytes(f[veri:veri + 2], "big")):
                c, g = struct.unpack_from(">HH", f, veri + 2 + 4 * i)
                if g != 0xFFFF:
                    m[c] = g
    return m


def golgede(f: bytes) -> str:
    """Fontta tanımlı olduğu hâlde oyunun aramasıyla bulunamayan Türkçe harfler."""
    zincir, m = list(bloklar(f)), birlesik(f)
    return "".join(c for c in HARFLER if ord(c) in m and bul(f, zincir, ord(c)) != m[ord(c)])


def _rfna_birlestir(f: bytes) -> bytes:
    """RFNA: blok sayısını ve boyutu koruyarak tarama kayıtlarını ilk bloğa toplar, kalanını boş bırakır.

    GLGR bloğunun blok sayısına bağlı olup olmadığı bilinmediği için blok silinmez; ikinci ve
    sonraki tarama blokları hiçbir Türkçe ya da metin kodunu kapsamayan boş tabloya dönüşür.
    """
    hedef = birlesik(f)
    zincir = list(bloklar(f))
    tarama = sorted(veri - 20 for _, _, y, veri in zincir if y == 2)
    sabit = [(b, s, y, veri) for b, s, y, veri in zincir if y != 2]
    boylar = [int.from_bytes(f[p + 4:p + 8], "big") for p in tarama]
    if any(p + n != q for p, n, q in zip(tarama, boylar, tarama[1:])):
        raise ValueError("Tarama blokları bitişik değil")
    kalan = {c: g for c, g in hedef.items() if not any(b <= c <= s for b, s, _, _ in sabit)}
    kodlar = sorted(kalan)
    bos = struct.pack(">HHHHIH", 0xFFFF, 0xFFFF, 2, 0, 0, 0)
    bos_boy = 24
    ilk_boy = sum(boylar) - bos_boy * (len(tarama) - 1)
    govde = struct.pack(">HHHHIH", kodlar[0], kodlar[-1], 2, 0, 0, len(kodlar))
    govde += b"".join(struct.pack(">HH", c, kalan[c]) for c in kodlar)
    if 8 + len(govde) > ilk_boy:
        raise ValueError("Birleşik tablo eski bloklara sığmıyor")
    yeni = bytearray(f)
    p = tarama[0]
    basliklar = []
    for sira, boy in enumerate([ilk_boy] + [bos_boy] * (len(tarama) - 1)):
        icerik = govde if sira == 0 else bos
        yeni[p:p + boy] = b"CMAP" + struct.pack(">I", boy) + icerik + bytes(boy - 8 - len(icerik))
        basliklar.append(p)
        p += boy
    veriler = [veri for _, _, _, veri in sabit] + [q + 20 for q in basliklar]
    struct.pack_into(">I", yeni, finf_konumu(f) + 24, veriler[0] - 12)
    for onceki, sonraki in zip(veriler, veriler[1:]):
        struct.pack_into(">I", yeni, onceki - 4, sonraki - 12)
    struct.pack_into(">I", yeni, veriler[-1] - 4, 0)
    sonuc = bytes(yeni)
    z = list(bloklar(sonuc))
    yanlis = [c for c, g in hedef.items() if bul(sonuc, z, c) != g]
    if yanlis or len(sonuc) != len(f):
        raise ValueError(f"Onarım doğrulanamadı: {[hex(c) for c in yanlis[:5]]}")
    return sonuc


def onar(f: bytes) -> bytes:
    """Tarama bloklarını, aynı yeri kaplayan sıralı tek blokta birleştirir; boyut değişmez."""
    if f[:4] == b"RFNA":
        return _rfna_birlestir(f)
    hedef = birlesik(f)
    zincir = list(bloklar(f))
    tarama = sorted(veri - 20 for _, _, y, veri in zincir if y == 2)
    sabit = [(b, s, y, veri) for b, s, y, veri in zincir if y != 2]
    ilk = tarama[0]
    son = ilk
    for p in tarama:
        if p != son or f[p:p + 4] != b"CMAP":
            raise ValueError("Tarama blokları bitişik değil")
        son = p + int.from_bytes(f[p + 4:p + 8], "big")
    yeni = bytearray(f)
    kalan = dict(hedef)
    for bas, bitis, yontem, veri in sabit:  # önce gelen bloklar aralıklarını sahiplenir
        for c in range(bas, bitis + 1):
            if c not in kalan:
                continue
            if yontem == 1:
                struct.pack_into(">H", yeni, veri + 2 * (c - bas), kalan[c])
            elif int.from_bytes(f[veri:veri + 2], "big") + c - bas != kalan[c]:
                raise ValueError(f"Doğrudan blok {c:#x} kodunu gölgeliyor")
            del kalan[c]
    kodlar = sorted(kalan)
    govde = struct.pack(">HHHHIH", kodlar[0], kodlar[-1], 2, 0, 0, len(kodlar))
    govde += b"".join(struct.pack(">HH", c, kalan[c]) for c in kodlar)
    boy = son - ilk
    if 8 + len(govde) > boy:
        raise ValueError("Birleşik tablo eski bloklara sığmıyor")
    yeni[ilk:son] = b"CMAP" + struct.pack(">I", boy) + govde + bytes(boy - 8 - len(govde))
    # Zincir: sabit bloklar kendi sırasında, ardından birleşik tarama bloğu.
    finf = finf_konumu(f)
    veriler = [veri for _, _, _, veri in sabit] + [ilk + 20]
    struct.pack_into(">I", yeni, finf + 24, veriler[0] - 12)
    for onceki, sonraki in zip(veriler, veriler[1:]):
        struct.pack_into(">I", yeni, onceki - 4, sonraki - 12)
    struct.pack_into(">I", yeni, veriler[-1] - 4, 0)
    struct.pack_into(">H", yeni, 14, int.from_bytes(f[14:16], "big") - len(tarama) + 1)
    sonuc = bytes(yeni)
    z = list(bloklar(sonuc))
    yanlis = [c for c, g in hedef.items() if bul(sonuc, z, c) != g]
    if yanlis or len(sonuc) != len(f):
        raise ValueError(f"Onarım doğrulanamadı: {[hex(c) for c in yanlis[:5]]}")
    return sonuc


def _ciplak(a: list, l: list) -> list:
    """Dış çizgisiz kalan pikseller: parlak ve opak olup doğrudan saydama değenler."""
    boy, en = len(a), len(a[0])
    return [(y, x) for y in range(boy) for x in range(en) if a[y][x] > 9 and l[y][x] > 9 and any(
        0 <= y + j < boy and 0 <= x + i < en and a[y + j][x + i] < 4
        for j, i in ((0, 1), (1, 0), (0, -1), (-1, 0)))]


def _font_ac(f: bytes):
    try:
        o = brfnt_tr.Font(f)
    except Exception:  # desteklenmeyen doku biçimi (I4 dışı sıkıştırmalar vb.)
        return None
    return o if o.fmt in (2, 3) else None


def _isaret(o, c: str, kok: str) -> list:
    """Kök harfte boş olup Türkçe harfte parlak olan pikseller (eklenen işaret)."""
    a0 = brfnt_tr.glyph_planes(o, o.cmap[ord(kok)])[0]
    a, l = brfnt_tr.glyph_planes(o, o.cmap[ord(c)])[:2]
    return [(y, x) for y in range(len(a)) for x in range(len(a[0])) if a0[y][x] < 4 and a[y][x] > 9 and l[y][x] > 9]


def _alt_satir(o, kok: str) -> int:
    """Kök harfin dolgusunun indiği en alt satır."""
    a, l = brfnt_tr.glyph_planes(o, o.cmap[ord(kok)])[:2]
    return max((y for y in range(len(a)) for x in range(len(a[0])) if a[y][x] > 9 and l[y][x] > 9), default=len(a))


def _soluk_cengel(o) -> str:
    """Çengeli, aynı fonttaki ğ işaretinin yarısından cılız kalan ş/Ş."""
    if not all(ord(c) in o.cmap for c in "gğ"):
        return ""
    olcut = len(_isaret(o, "ğ", "g")) / 2
    return "".join(c for c, kok in (("ş", "s"), ("Ş", "S"))
                   if ord(c) in o.cmap and ord(kok) in o.cmap
                   and sum(1 for y, _ in _isaret(o, c, kok) if y > _alt_satir(o, kok)) < olcut)


def cizgisiz(f: bytes) -> str:
    """Kök harfine göre belirgin biçimde dış çizgisiz pikseli olan Türkçe harfler."""
    o = _font_ac(f)
    if o is None:
        return ""
    def say(c):
        return len(_ciplak(*brfnt_tr.glyph_planes(o, o.cmap[ord(c)])[:2]))
    soluk = _soluk_cengel(o)
    return "".join(c for c, kok in EKLENEN.items()
                   if ord(c) in o.cmap and ord(kok) in o.cmap and (c in soluk or say(c) - say(kok) > 6))


def _kalinlik(a: list, l: list) -> int:
    """Kök harfin dış çizgi kalınlığı: dolgu kenarından saydama uzaklığın ortancası (1–4)."""
    boy, en = len(a), len(a[0])
    uzakliklar = []
    for y in range(boy):
        for x in range(1, en - 1):
            if l[y][x] > 9 and a[y][x] > 9 and l[y][x - 1] <= 9:
                uzaklik = next((d for d in range(1, 6) if x - d < 0 or a[y][x - d] < 4), 6)
                uzakliklar.append(uzaklik - 1)
    return max(1, min(4, sorted(uzakliklar)[len(uzakliklar) // 2])) if uzakliklar else 1


def cizgi_onar(f: bytes) -> bytes:
    """Dış çizgisiz işaretlerin çevresine, kök harfteki kalınlıkta koyu çizgi ekler."""
    harfler = cizgisiz(f)
    if not harfler:
        return f
    o = _font_ac(f)
    soluk = _soluk_cengel(o)
    for c in harfler:
        r = _kalinlik(*brfnt_tr.glyph_planes(o, o.cmap[ord(EKLENEN[c])])[:2])
        a, l = brfnt_tr.glyph_planes(o, o.cmap[ord(c)])[:2]
        boy, en = len(a), len(a[0])
        cevre = lambda y, x: ((j, i) for j in range(max(0, y - r), min(boy, y + r + 1))
                              for i in range(max(0, x - r), min(en, x + r + 1)))
        if c in soluk:  # saç teli çengeli 3×3 fırçayla kalınlaştır
            kok_a = brfnt_tr.glyph_planes(o, o.cmap[ord(EKLENEN[c])])[0]
            alt = _alt_satir(o, EKLENEN[c])
            iz = [(y, x) for y in range(alt + 1, boy) for x in range(en) if kok_a[y][x] < 4 and a[y][x] > 3
                  and l[y][x] > 3]
            for y, x in iz:
                for j in range(max(alt + 1, y - 1), min(boy, y + 2)):
                    for i in range(max(0, x - 1), min(en, x + 2)):
                        if kok_a[j][i] < 4:
                            a[j][i] = l[j][i] = 15
        tohum = {(j, i) for y, x in _ciplak(a, l) for j, i in cevre(y, x) if l[j][i] > 9 and a[j][i] > 9}
        yeni_a, yeni_l = [s[:] for s in a], [s[:] for s in l]
        for y, x in tohum:
            for j, i in cevre(y, x):
                if a[j][i] < 4 and l[j][i] <= 9:
                    yeni_l[j][i] = 0
                yeni_a[j][i] = max(yeni_a[j][i], l[y][x])
        brfnt_tr.write_planes(o, o.cmap[ord(c)], [yeni_a, yeni_l])
    o.f[o.ptr:o.ptr + len(o.tex)] = o.tex
    sonuc = bytes(o.f[:len(f)])
    if len(sonuc) != len(f):
        raise ValueError("Dış çizgi onarımı font boyunu değiştirdi")
    return sonuc


def dosya_onar(veri: bytes):
    """(yeni dosya baytları, onarılan font sayısı); sıkıştırma türü korunur."""
    try:
        duz, paketle = strap_ortak.coz(veri)
    except (IndexError, ValueError):
        duz, paketle = veri, lambda d: d
    yeni, adet = bytearray(duz), 0
    for i, boy in konumlar(duz):
        font = duz[i:i + boy]
        sonuc = cizgi_onar(onar(font) if golgede(font) else font)
        if sonuc != font:
            yeni[i:i + boy] = sonuc
            adet += 1
    if not adet:
        return veri, 0
    cikti = paketle(bytes(yeni))
    if strap_ortak.coz(cikti)[0] != bytes(yeni) and cikti != bytes(yeni):
        raise ValueError("Yeniden sıkıştırma geri açılamadı")
    return cikti, adet


def yama_dosyalari(id6: str | None = None):
    for riivo in sorted(REPO.glob("*/yama/riivolution*")):
        oyun = riivo.parents[1].name
        kimlik = oyun[-7:-1]
        if id6 and kimlik != id6:
            continue
        for p in sorted(riivo.rglob("*")):
            if p.is_file() and p.suffix.lower() != ".xml" and p.stat().st_size < 64 << 20:
                yield kimlik, riivo, p


def icinde_font_olabilir(veri: bytes) -> bool:
    return b"RFNT" in veri or b"RFNA" in veri or veri[:4] in (b"Yaz0", b"LZ77") or (len(veri) > 4 and veri[0] in (0x10, 0x11))


def ekle(id6: str) -> int:
    """Üretici betikler yamayı yazdıktan sonra çağırır; onarılan font sayısını döndürür."""
    toplam = 0
    for _, _, p in yama_dosyalari(id6):
        veri = p.read_bytes()
        if icinde_font_olabilir(veri):
            yeni, adet = dosya_onar(veri)
            if adet:
                p.write_bytes(yeni)
                toplam += adet
    import aksan_onar  # ç, ö, ü, İ biçim onarımı
    aksan_onar.oyun_onar(id6, True)
    import nokta_onar  # ı / İ noktası
    nokta_onar.oyun(id6)
    return toplam


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", action="append")
    ap.add_argument("--onar", action="store_true", help="Gölgede kalan ya da dış çizgisiz harfleri olan fontları yerinde onar")
    args = ap.parse_args()
    hatali = 0
    for id6, riivo, p in (x for i in args.id or [None] for x in yama_dosyalari(i)):
        veri = p.read_bytes()
        if not icinde_font_olabilir(veri):
            continue
        bozuk = [(golgede(f), cizgisiz(f)) for f in fontlar(veri)]
        bozuk = [b for b in bozuk if any(b)]
        if not bozuk:
            continue
        yol = p.relative_to(riivo).as_posix()
        if args.onar:
            try:
                yeni, adet = dosya_onar(veri)
                p.write_bytes(yeni)
                print(f"{id6} onarıldı: {adet} font {yol}")
            except ValueError as e:
                hatali += 1
                print(f"{id6} ONARILAMADI {yol}: {e}")
        else:
            hatali += 1
            print(f"{id6} gölgede={bozuk[0][0]} çizgisiz={bozuk[0][1]} font={len(bozuk)} {yol}")
    print(f"sorunlu dosya: {hatali}")
    return 1 if hatali else 0


if __name__ == "__main__":
    raise SystemExit(main())
