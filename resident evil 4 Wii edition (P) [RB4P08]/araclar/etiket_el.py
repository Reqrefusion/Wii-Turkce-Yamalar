"""RE4 arayüz etiketleri: sonuç ekranı, sonraki bölüm şeridi, görev başlangıcı, kamera ipuçları
ve dükkân düğmeleri. Doku tam yamalı bir dosyadaysa o dosyada, değilse ofsetli parça olarak yazılır.

python etiket_el.py [--onizle onek]
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import resim_el as R

G, ID6, YAMA = R.G, R.ID6, R.YAMA
W = "C:/Windows/Fonts/"
MICHROMA = str(R.OYUN / "varliklar/font/Michroma-Regular.ttf")
MAGIC = bytes.fromhex("0020af30")
BEYAZ, SIYAH, ALTIN = (235, 235, 235), (10, 10, 10), (205, 196, 170)


def e(kutu, metin, boy, font, renk=BEYAZ, hiza="orta", kontur=0, sil="acik"):
    return dict(kutu=kutu, metin=metin, boy=boy, font=font, renk=renk, hiza=hiza, kontur=kontur, sil=sil)


SONUC = [e(k, m, 17, W + "timesi.ttf", hiza=h, kontur=1) for k, m, h in (
    ((540, 118, 626, 136), "Sonuç", "sag"), ((262, 141, 447, 160), "Öldürülen düşman :", "sag"),
    ((370, 165, 447, 184), "Puan :", "sag"), ((262, 189, 447, 208), "En uzun seri :", "sag"),
    ((360, 213, 447, 232), "Derece :", "sag"), ((393, 279, 540, 297), "En yüksek puan", "sol"))]


def ipucu(kutu, metin, boy):
    return e(kutu, metin, boy, W + "courbi.ttf", hiza="sol", kontur=2, sil="saydam")


def dugme(kutu, metin, boy):
    return e(kutu, metin, boy, W + "palai.ttf", ALTIN, kontur=1)


# (dosya, en, boy) -> işler
ETIKET = {
    ("omk_r0", 640, 360): SONUC,
    ("chap06", 319, 23): [e((12, 2, 307, 21), "SIRADAKİ:  SON BÖLÜM", 16, W + "arialbd.ttf", (30, 28, 24), sil="koyu")],
    ("id400", 214, 21): [e((0, 0, 214, 21), "GÖREV BAŞLADI", 14, MICHROMA, kontur=2, sil="saydam")],
    ("id400", 142, 28): [e((0, 0, 142, 28), "art arda", 18, MICHROMA, hiza="sol", kontur=2, sil="saydam")],
    ("ss_cap", 512, 32): [ipucu((91, 2, 232, 30), "Kamerayı çevir", 19), ipucu((303, 2, 366, 30), "Yaklaştır", 19),
                          ipucu((397, 2, 466, 30), "Ses", 19)],
    ("ss_cap", 256, 32): [ipucu((40, 2, 200, 30), "Ayrıntı", 22)],
    ("ss_shop", 512, 128): [dugme((74, 16, 142, 50), "Sat", 27), dugme((176, 16, 240, 50), "Al", 27),
                            dugme((274, 13, 342, 55), "Geliştir", 21), dugme((170, 82, 244, 108), "Vazgeç", 21)],
}


def tpller(b: bytes) -> list[int]:
    yerler, p = [], b.find(MAGIC)
    while p >= 0:
        yerler.append(p)
        p = b.find(MAGIC, p + 4)
    return yerler


def dokular(b: bytes):
    """(TPL sırası, en, boy, biçim, TPL içi veri ofseti)"""
    for i, p in enumerate(tpller(b)):
        n, tablo = struct.unpack_from(">II", b, p + 4)
        if not (0 < n < 200 and tablo == 12):
            continue
        for k in range(n):
            bas = struct.unpack_from(">I", b, p + tablo + k * 8)[0]
            boy, en, fmt, off = struct.unpack_from(">HHII", b, p + bas)
            yield i, en, boy, fmt, off


def yalniz_etiket(a: bytes, b: bytes) -> bool:
    """İki kaynak parçası yalnız bu aracın çizdiği etiket dokularında mı farklı?"""
    if len(a) != len(b):
        return False
    yerler, kalan = tpller(a), bytearray(b)
    for i, en, boy, fmt, off in dokular(a):
        if any(k[1:] == (en, boy) for k in ETIKET) and fmt == 14:
            o = yerler[i] + off
            boyut = -(-en // 8) * 8 * (-(-boy // 8) * 8) // 2
            kalan[o:o + boyut] = a[o:o + boyut]
    return bytes(kalan) == a


def ciz(im: Image.Image, isler: list):
    a = np.array(im)
    maske = np.zeros(a.shape[:2], bool)
    for i in isler:
        x0, y0, x1, y1 = i["kutu"]
        if i["sil"] == "saydam":
            a[y0:y1, x0:x1] = 0
            maske[y0:y1, x0:x1] = True
        else:
            m = R.maske_bul(a[..., :3], i["kutu"], R.ACIK if i["sil"] == "acik" else R.MUREKKEP, False)
            a[..., :3] = R.doldur(a[..., :3], m)
            maske |= m
    yeni = Image.fromarray(a)
    for i in isler:
        x0, y0, x1, y1 = i["kutu"]
        k = i["kontur"]
        f = ImageFont.truetype(i["font"], i["boy"] * 4)
        bb = f.getbbox(i["metin"], stroke_width=k * 4)
        katman = Image.new("RGBA", (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8))
        ImageDraw.Draw(katman).text((4 - bb[0], 4 - bb[1]), i["metin"], font=f, fill=i["renk"] + (255,),
                                    stroke_width=k * 4, stroke_fill=SIYAH + (255,))
        katman = katman.resize((katman.width // 4, katman.height // 4), Image.Resampling.LANCZOS)
        if katman.width > x1 - x0:
            katman = katman.resize((x1 - x0, katman.height), Image.Resampling.LANCZOS)
        px = {"sol": x0, "sag": x1 - katman.width, "orta": (x0 + x1 - katman.width) // 2}[i["hiza"]]
        py = (y0 + y1 - katman.height) // 2
        tam = Image.new("RGBA", yeni.size)
        tam.paste(katman, (px, py))
        yeni = Image.alpha_composite(yeni, tam)
        maske |= np.array(tam)[..., 3] > 20
    return yeni, Image.fromarray((maske * 255).astype(np.uint8))


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    xml = YAMA / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    tam = {}
    for satir in s.splitlines():
        if 'disc="/SS/eng/' in satir and "offset=" not in satir:
            tam[satir.split('disc="')[1].split('"')[0]] = YAMA / satir.split('external="')[1].split('"')[0]
    adlar = ["chap06", "id400", "ss_cap", "ss_shop", "omk_r0", "omk_r1"]
    sayi, cizilen = 0, {}
    with tempfile.TemporaryDirectory() as t:
        kok = G._cikar(ID6, [f"+/files/SS/eng/{a}.dat" for a in adlar], Path(t))
        for ad in adlar:
            b = (kok / f"SS/eng/{ad}.dat").read_bytes()
            yerler = tpller(b)
            disk = f"/SS/eng/{ad}.dat"
            hedef = bytearray(tam[disk].read_bytes()) if disk in tam else None
            yeni_yerler = tpller(bytes(hedef)) if hedef is not None else yerler
            for i, en, boy, fmt, off in dokular(b):
                isler = ETIKET.get(("omk_r0" if ad == "omk_r1" else ad, en, boy))
                if not isler or fmt != 14:
                    continue
                o = yerler[i] + off
                boyut = -(-en // 8) * 8 * (-(-boy // 8) * 8) // 2
                eski = b[o:o + boyut]
                im = G.ac(eski, en, boy, fmt, None).convert("RGBA")
                # 640x360 olanlardan yalnız "Result" alt çizgisi taşıyanlar sonuç ekranıdır
                if en == 640 and np.array(im)[134:142, 570:620, :3].mean(axis=(1, 2)).max() < 120:
                    continue
                if eski not in cizilen:
                    yeni, maske = ciz(im, isler)
                    cizilen[eski] = bytes(G.kodla(yeni, eski, fmt, None, maske))
                    if onizle:
                        G.ac(cizilen[eski], en, boy, fmt, None).save(f"{onizle}{len(cizilen):02d}.png")
                kod = cizilen[eski]
                assert len(kod) == len(eski)
                sayi += 1
                if hedef is not None:
                    yo = yeni_yerler[i] + off
                    hedef[yo:yo + len(kod)] = kod
                    continue
                ad_p = f"{ID6}/overlays/ssel_{ad}.{o:x}.bin"
                (YAMA / ad_p).write_bytes(kod)
                if ad_p not in s:
                    satir = (f'    <file disc="{disk}" external="{ad_p}" offset="0x{o:x}" '
                             f'length="0x{len(kod):x}" resize="false" />')
                    j = s.rindex(nl, 0, s.index("</patch>")) + len(nl)
                    s = s[:j] + satir + nl + s[j:]
            if hedef is not None:
                tam[disk].write_bytes(hedef)
    xml.write_bytes(s.encode("utf-8"))
    print("doku:", sayi, "benzersiz:", len(cizilen))


if __name__ == "__main__":
    main()
