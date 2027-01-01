#!/usr/bin/env python3
"""Wii Party mini oyun duyurularını ("Finish!", "Game Over" ...) oyunun yazı tipiyle Türkçe dizer.

Dolgu renk geçişi her dokunun özgününden örneklenir; özgün dosyalar E:/wbfs'den okunur.
Çıktı gorsel_resim/wiiparty_d*.png ve gorsel_metin.json içindeki SUPP01 "resim" kayıtları.
"""
import colorsys
import struct
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

import brfnt_tr as B
import gorsel_metin as G
import strap_ortak as S
from wiiparty_menu_yazi import ARAC, satir_maskesi

# doku adı: [(sol, sağ, hiza, taban, büyük harf boyu, [(metin, renk)])]
# renk: m mavi, k kırmızı, t turuncu, y yeşil, p pembe, s siyah
MG = "/locale/en_EU/layout/"
SATIR = "orta"


def tek(renk: str, metin: str):
    return [(None, None, SATIR, None, None, [(metin, renk)])]


KAYITLAR = {
    ("inst", "ok"): tek("s", "TAMAM"),
    ("inst", "telop_liar_vibration"): tek("k", "Titreşim Zamanı"),
    ("mg_score/mg501", "telop_point"): [
        (4, 140, SATIR, 0, None, [("puan", "m")]), (152, 250, SATIR, 0, None, [("puan", "m")]),
        (4, 140, SATIR, 1, None, [("puan", "m")]), (152, 250, SATIR, 1, None, [("puan", "m")])],
    ("mg_score/mg502", "telop_miss"): tek("m", "olmadı..."),
    ("mg_score/mg502", "telop_mr_clear"): tek("m", "başarılı!"),
    ("mg_score/mg502", "telop_stage"): tek("m", "Bölüm"),
    ("mg_score/mg504", "telop_stage_s"): tek("s", "Bölüm"),
    ("mg_select", "telop_kind_of_battle"): [
        (None, None, SATIR, n, None, [(m, "p")]) for n, m in enumerate(
            ["4 Oyunculu", "MİNİ OYUN", "Çift", "MİNİ OYUN", "1'e 1", "MİNİ OYUN", "1'e 3", "MİNİ OYUN",
             "Sıra için oyna", "Boy için oyna"])],
    ("mg_telop", "telop_clear_2"): tek("y", "Başardın!"),
    ("mg_telop", "telop_finish"): tek("t", "Bitti!"),
    ("mg_telop", "telop_game_over"): tek("k", "Oyun Bitti"),
    ("mg_telop", "telop_start"): tek("m", "Başla!"),
    ("mg_telop", "telop_time_over"): tek("k", "Süre Doldu"),
    # Aradaki boşluğa oyun sayı/resim koyar; iki yan kendi hizasında kalır.
    ("mg_telop_p", "clear_text"): [(6, 124, "sag", None, None, [("Kap", "m")]),
                                   (257, 474, "sol", None, None, [("puan!", "m")])],
    ("mg_telop_p", "goal_text"): [(None, None, SATIR, None, None, [("Hedefe ", "k"), ("koş!", "m")])],
    ("mg_telop_p", "goal_text1"): [(1, 306, "sag", None, None, [("Süre sınırı:", "m")]),
                                   (393, 553, "sol", None, None, [("saniye", "k"), ("!", "m")])],
    ("mg_telop_p", "telop_text_06"): [(None, None, SATIR, None, None, [("Hedefe ", "k"), ("koş!", "m")])],
    ("mg_telop_p", "telop_text_07"): tek("k", "Kaç!"),
    ("mg_telop_p", "telop__text_00"): [(1, 93, "sag", None, None, [("Git", "m")]),
                                       (272, 498, "sol", None, None, [("metre!", "m")])],
    ("mg_telop_p", "telop__text_01"): tek("k", "Buluşun!"),
    ("mg_telop_p", "telop__text_02"): [(None, None, SATIR, None, None, [("Muzları ", "k"), ("çıkar!", "m")])],
    ("mg_telop_p", "telop__text_03"): [(40, 212, "sag", None, None, [("Bul:", "m")]),
                                       (403, 419, "sol", None, None, [("!", "m")])],
    ("mg_telop_p", "telop__text_04"): [(None, None, SATIR, None, None, [("Anahtarı ", "k"), ("al!", "m")])],
    ("mg_telop_p", "telop__text_05"): [(1, 137, "sag", None, None, [("Yap", "m")]),
                                       (266, 498, "sol", None, None, [("atlayış!", "k")])],
}


def sinif(c) -> str | None:
    r, g, b, a = c
    if a < 200:
        return None
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if s < 0.45 or v < 0.35:
        return None
    h *= 360
    if 190 <= h < 260:
        return "m"
    if 70 <= h < 180:
        return "y"
    if 15 <= h < 55:
        return "t"
    if 300 <= h < 342:
        return "p"
    return "k" if h >= 342 or h < 15 else None


def runs(v):
    out = []
    for i, d in enumerate(v):
        if d:
            if out and out[-1][1] == i:
                out[-1][1] = i + 1
            else:
                out.append([i, i + 1])
    return out


def olc(im: Image.Image, renk: str, y0: int, y1: int):
    """Satırın (taban çizgisi, büyük harf boyu, yükseklik→renk geçişi) değerleri."""
    px = im.load()
    satirlar = {}
    for y in range(y0, y1):
        if renk == "s":
            c = [px[x, y] for x in range(im.width) if px[x, y][3] > 200 and max(px[x, y][:3]) < 90]
        else:
            c = [px[x, y] for x in range(im.width) if sinif(px[x, y]) == renk]
        if c:
            c.sort(key=sum)
            satirlar[y] = c
    en_cok = max(len(c) for c in satirlar.values())
    ust = min(y for y, c in satirlar.items() if len(c) >= 2)
    taban = max(y for y, c in satirlar.items() if len(c) > en_cok * 0.35) + 1
    gecis = [satirlar[y][len(satirlar[y]) // 2][:3] for y in range(ust, taban) if y in satirlar]
    return taban, taban - ust, gecis


def ciz(f, parcalar, gecisler, cap: float, en_fazla: int):
    """(RGBA görsel, taban çizgisinin görsel içindeki y'si). 4 kat çizilip küçültülür."""
    k = 4
    h = satir_maskesi(f, "H").getbbox()
    olcek = cap * k / (h[3] - h[1])
    metin = "".join(m for m, _ in parcalar)
    maske = satir_maskesi(f, metin)
    x0, _, x1, _ = maske.getbbox()
    cerceve = max(2, round(cap / 10)) * k
    golge = max(1, round(cap / 12)) * k
    sinir = en_fazla * k - 2 * cerceve
    if sinir < (x1 - x0) * olcek * 0.82:  # aşırı sıkıştırmak yerine biraz küçült
        olcek = sinir / ((x1 - x0) * 0.82)
    gen = min(int((x1 - x0) * olcek), sinir)
    yuk = int(maske.height * olcek)
    buyuk = maske.crop((x0, 0, x1, maske.height)).resize((gen, yuk), Image.LANCZOS)
    tuval = Image.new("L", (gen + 2 * cerceve, yuk + 2 * cerceve + golge))
    tuval.paste(buyuk, (cerceve, cerceve))
    kalin = max(3, int(cap / 14) * 2 + 3)
    dolgu = tuval.filter(ImageFilter.MaxFilter(kalin))
    dis = dolgu.filter(ImageFilter.MaxFilter(2 * cerceve - 1))
    taban = cerceve + h[3] * olcek
    boya = Image.new("RGB", tuval.size)
    # Renk sınırları harf konumlarından bulunur.
    sinirlar, on = [], ""
    for m, renk in parcalar:
        on += m
        w = satir_maskesi(f, on).getbbox()[2]
        sinirlar.append((int(cerceve + (w - x0) * olcek * gen / ((x1 - x0) * olcek)), renk))
    sol = 0
    for n, (sag, renk) in enumerate(sinirlar):
        sag = tuval.width if n == len(sinirlar) - 1 else sag + k
        gecis = gecisler[renk]
        for y in range(tuval.height):
            t = (y - (taban - cap * k)) / (cap * k)
            c = gecis[min(len(gecis) - 1, max(0, int(t * len(gecis))))]
            boya.paste(c, (sol, y, sag, y + 1))
        sol = sag
    siyah_yazi = parcalar[0][1] == "s"
    sonuc = Image.new("RGBA", tuval.size, (20, 20, 30, 0))
    if not siyah_yazi:
        g = Image.new("L", tuval.size)
        g.paste(dis, (0, golge))
        sonuc.paste((20, 20, 30, 255), (0, 0), g)
    sonuc.paste((255, 255, 255, 255), (0, 0), dis)
    sonuc.paste(boya, (0, 0), dolgu)
    return sonuc.resize((tuval.width // k, tuval.height // k), Image.LANCZOS), taban / k


def uret() -> None:
    arsiv = S.oyun_klasoru("SUPP01") / "yama/riivolution/SUPP01/files/system/window/text_box.arc.lz"
    f = B.Font(S.coz(arsiv.read_bytes())[0])
    dosyalar = sorted({f"{MG}{a}.arc.lz" for a, _ in KAYITLAR})
    yazilar = {}
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar("SUPP01", [f"+/files{d}" for d in dosyalar], Path(gecici))
        for (arc, ad), ogeler in KAYITLAR.items():
            duz = S.coz((kok / f"{MG}{arc}.arc.lz".lstrip("/")).read_bytes())[0]
            uyeler = {yol.split("/")[-1]: o for yol, _, o, _ in S.yapraklar(duz)}
            o0 = next(v for k, v in uyeler.items() if k == f"{ad}.tpl")
            anahtar, o, z, w, h, fmt, palet = next(d for d in G.dokular(duz) if o0 <= d[1] < o0 + 0x100 or d[1] == o0)
            im = G.ac(duz[o:o + z], w, h, fmt, palet)
            alfa = im.getchannel("A").point(lambda v: 255 if v > 100 else 0)
            bantlar = runs([alfa.crop((0, y, w, y + 1)).getbbox() is not None for y in range(h)])
            yeni = Image.new("RGBA", (w, h), (255, 255, 255, 0))
            for sol, sag, hiza, bant, _, parcalar in ogeler:
                y0, y1 = bantlar[bant] if bant is not None else (0, h)
                bolge = im if sol is None else im.crop((sol, 0, sag, h))
                olculer = {renk: olc(bolge, renk, y0, y1) for _, renk in parcalar}
                taban = olculer[parcalar[0][1]][0]
                cap = max(v[1] for v in olculer.values())
                gecisler = {r: v[2] for r, v in olculer.items()}
                if sol is None:
                    p, t = ciz(f, parcalar, gecisler, cap, w - 4)
                    x = (w - p.width) // 2
                else:
                    p, t = ciz(f, parcalar, gecisler, cap, sag - sol if hiza != SATIR else sag - sol)
                    if hiza == "sag":
                        x = sag - p.width
                    elif hiza == "sol":
                        x = sol
                    else:
                        x = (sol + sag - p.width) // 2
                x = max(0, min(w - p.width, x))
                kutu = p.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
                p, t = p.crop((0, kutu[1], p.width, kutu[3])), t - kutu[1]
                yeni.alpha_composite(p, (x, max(0, min(h - p.height, round(taban - t)))))
            dosya = f"gorsel_resim/wiiparty_d_{ad}.png"
            yeni.save(ARAC / dosya)
            yazilar[anahtar] = {"resim": dosya}
    m = G.manifest()
    oyun = m["SUPP01"]
    oyun["yazilar"].update(yazilar)
    oyun["desen"] = sorted(set(oyun["desen"]) | {f"+/files{d}" for d in dosyalar})
    G.kaydet(m)
    print(len(yazilar), "doku")


if __name__ == "__main__":
    uret()
