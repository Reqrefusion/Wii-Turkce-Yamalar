"""MadWorld başlık etiketlerini harflerine ayırır (oyunun kendi harfleriyle dizmek için).

ETIKETLER: (atlas no, yaklaşık dikdörtgen, özgün İngilizce metin).
Dikdörtgen içindeki beyaz dolgu parçaları bulunur; x aralıkları örtüşenler tek harf sayılır.
"""
from __future__ import annotations

from PIL import Image, ImageDraw, ImageFilter

ETIKETLER = [
    (1, (8, 250, 406, 267), "IMPORTANT NOTICES BEFORE PLAYING MULTIPLAYER"),
    (1, (48, 468, 168, 508), "NOW"),
    (1, (4, 508, 204, 550), "LOADING"),
    (1, (438, 506, 552, 550), "FINISH!"),
    (1, (606, 716, 756, 774), "MADNESS!"),
    (1, (764, 842, 944, 858), "DEATHWATCH RANKING"),
    (1, (441, 958, 572, 983), "REQUIRED"),
    (1, (441, 989, 572, 1015), "FIRST BLOOD"),
    (1, (764, 966, 857, 987), "ENEMIES"),
    (1, (861, 963, 1006, 983), "KILLING BONUS!"),
    (1, (750, 995, 852, 1021), "HARDCORE"),
    (1, (154, 786, 206, 815), "PTS"),
    (2, (228, 555, 356, 573), "ROAD RAMPAGE"),
    (2, (78, 575, 172, 593), "MAN DARTS"),
    (2, (78, 603, 162, 621), "MAN GOLF"),
    (2, (228, 583, 332, 601), "TURBINATOR"),
    (2, (228, 611, 352, 629), "DEATH PRESS II"),
    (2, (368, 555, 488, 573), "MONEY SHOT II"),
    (2, (368, 583, 500, 601), "ROCKET REAMER"),
    (2, (634, 565, 746, 583), "MAN DARTS II"),
    (2, (634, 593, 738, 611), "MONEY SHOT"),
    (2, (816, 567, 926, 585), "DEATH PRESS"),
    (2, (816, 595, 882, 613), "HANABI"),
    (2, (76, 699, 178, 725), "ROUTINE"),
    (2, (80, 735, 174, 763), "MURDER"),
    (2, (262, 743, 330, 769), "ULTRA"),
    (2, (366, 771, 470, 797), "COMBO"),
    (2, (530, 674, 624, 705), "FINISH"),
    (2, (528, 714, 628, 745), "PIERCE EM"),
    (2, (816, 716, 920, 745), "FINISH EM"),
    (2, (634, 723, 738, 741), "BODY COUNT"),
    (2, (752, 723, 808, 741), "SCORE"),
    (2, (924, 716, 1016, 737), "CONTINUE"),
    (2, (638, 747, 734, 773), "EXTREME"),
    (2, (846, 755, 920, 779), "SUPER"),
    (2, (370, 712, 480, 731), "DEATHWATCH"),
    (2, (822, 823, 914, 841), "CHALLENGE"),
    (2, (730, 859, 810, 877), "DAMAGE"),
]


def beyaz(im: Image.Image) -> Image.Image:
    """Beyaz dolgunun gücü: parlaklık × saydamlık (siyah kontur ve boşluk 0)."""
    r, _, _, a = im.split()
    return Image.composite(r, Image.new("L", im.size), a.point(lambda v: 255 if v > 60 else 0))


def parcalar(m: Image.Image) -> list[list[tuple[int, int]]]:
    px, (w, h) = m.load(), m.size
    gor, out = set(), []
    for y in range(h):
        for x in range(w):
            if px[x, y] > 128 and (x, y) not in gor:
                yig, p = [(x, y)], []
                gor.add((x, y))
                while yig:
                    cx, cy = yig.pop()
                    p.append((cx, cy))
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in gor and px[nx, ny] > 128:
                            gor.add((nx, ny))
                            yig.append((nx, ny))
                if len(p) > 3:
                    out.append(p)
    return out


def harfler(im: Image.Image, kutu: tuple[int, int, int, int]) -> list[Image.Image]:
    """Soldan sağa harf maskeleri (her biri etiketin tam boyunda, yalnız o harf)."""
    m = beyaz(im.crop(kutu))
    gruplar: list[list] = []  # [x0, x1, pikseller]
    for p in sorted(parcalar(m), key=lambda q: min(x for x, _ in q)):
        x0, x1 = min(x for x, _ in p), max(x for x, _ in p) + 1
        g = gruplar[-1] if gruplar else None
        if g and min(g[1], x1) - max(g[0], x0) > 0.6 * min(g[1] - g[0], x1 - x0):
            g[0], g[1] = min(g[0], x0), max(g[1], x1)
            g[2] += p
        else:
            gruplar.append([x0, x1, list(p)])
    out = []
    px = m.load()
    for x0, x1, p in gruplar:
        sec = set(p)
        for x, y in p:  # yumuşak kenar pikselleri
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= n[0] < m.width and 0 <= n[1] < m.height:
                    sec.add(n)
        ys = [y for _, y in p]
        g = Image.new("L", (x1 - x0 + 2, max(ys) - min(ys) + 3))
        q = g.load()
        for x, y in sec:
            i, j = x - x0 + 1, y - min(ys) + 1
            if 0 <= i < g.width and 0 <= j < g.height:
                q[i, j] = px[x, y]
        g.info["x"], g.info["y"] = x0 - 1, min(ys) - 1
        out.append(g)
    return out


# özgün metin -> Türkçesi (bıçak yazı tipinde Z ve V yok; bu harfleri içeren sözcük seçilmedi)
TURKCE = {
    "IMPORTANT NOTICES BEFORE PLAYING MULTIPLAYER": "ÇOK OYUNCULU OYUNDAN ÖNCE ÖNEMLİ UYARILAR",
    "NOW": "OYUN", "LOADING": "YÜKLENİYOR", "FINISH!": "BİTİR!", "MADNESS!": "ÇILGINLIK!",
    "DEATHWATCH RANKING": "DEATHWATCH SIRALAMASI", "REQUIRED": "GEREKLİ", "FIRST BLOOD": "İLK KAN",
    "ENEMIES": "DÜŞMAN", "KILLING BONUS!": "ÖLDÜRME PRİMİ!", "HARDCORE": "SERT", "PTS": "PUAN",
    "ROAD RAMPAGE": "YOL ÇILGINLIĞI", "MAN DARTS": "İNSAN DARTI", "MAN GOLF": "İNSAN GOLFU",
    "DEATH PRESS II": "ÖLÜM PRESİ II", "MONEY SHOT II": "CAN ALICI ATIŞ II",
    "ROCKET REAMER": "ROKET OYUCU", "MAN DARTS II": "İNSAN DARTI II", "MONEY SHOT": "CAN ALICI ATIŞ",
    "DEATH PRESS": "ÖLÜM PRESİ", "ROUTINE": "SIRADAN", "MURDER": "CİNAYET", "COMBO": "KOMBO",
    "FINISH": "BİTİR", "PIERCE EM": "ŞİŞLE!", "FINISH EM": "İŞİNİ BİTİR", "BODY COUNT": "CESET SAYISI",
    "SCORE": "SKOR", "CONTINUE": "SÜRDÜR", "EXTREME": "AŞIRI", "SUPER": "SÜPER",
    "CHALLENGE": "KAPIŞMA", "DAMAGE": "HASAR",
}
KAVISLI = {"FINISH!": 22, "MADNESS!": 24, "PIERCE EM": 14, "FINISH EM": 14}  # harf boyu
TABAN = {"Ç": "C", "Ş": "S", "Ğ": "G", "İ": "I", "Ö": "O", "Ü": "U"}
# harf sayısı tutmayan etiketten tek tek alınan harfler: (etiket sırası, parça sırası) -> harf
TEK = {(0, -3): "Y", (7, 0): "F"}


def kutuphane(ims: dict) -> dict:
    """harf -> (maske, kaynak boyu): kavisli olmayan, harf sayısı tutan en büyük kaynaktan."""
    lib: dict = {}
    for no, kutu, metin in ETIKETLER:
        if metin in KAVISLI:
            continue
        g, duz = harfler(ims[no], kutu), metin.replace(" ", "")
        if len(g) != len(duz):
            continue
        boy = sorted(x.height for x in g)[len(g) // 2] - 2
        for c, m in zip(duz, g):
            if c not in lib or boy > lib[c][1]:
                lib[c] = (m, boy)
    for (sira, i), c in TEK.items():
        no, kutu, _ = ETIKETLER[sira]
        g = harfler(ims[no], kutu)
        lib.setdefault(c, (g[i], g[i].height - 2))
    return lib


def diz(lib: dict, metin: str, cap: float, kirp: bool = True) -> Image.Image:
    """4 kat büyük maske; işaretler için üstte ve altta pay bırakılır."""
    H = cap * 4
    parca, x = [], 0.0
    for c in metin:
        if c == " ":
            x += 0.38 * H
            continue
        m, boy = lib[TABAN.get(c, c)]
        o = H / boy
        g = m.resize((max(1, round(m.width * o)), max(1, round(m.height * o))), Image.Resampling.LANCZOS)
        parca.append((c, g, x, o))
        x += g.width - 1.2 * o + 0.06 * H
    ust, alt = 0.45 * H, 0.22 * H
    out = Image.new("L", (round(x + 0.4 * H), round(ust + H + alt)))
    d = ImageDraw.Draw(out)
    for c, g, x0, o in parca:
        out.paste(255, (round(x0), round(ust + H + o - g.height)), g)
        orta, egim = x0 + g.width / 2, 0.14 * H

        def nokta(cx):
            w, h, y = 0.2 * H, 0.18 * H, ust - 0.3 * H
            d.polygon([(cx - w / 2 + 0.05 * H, y), (cx + w / 2 + 0.05 * H, y), (cx + w / 2, y + h),
                       (cx - w / 2, y + h)], fill=255)

        if c == "İ":
            nokta(orta + egim)
        elif c in "ÖÜ":
            nokta(orta + egim - 0.15 * H)
            nokta(orta + egim + 0.15 * H)
        elif c == "Ğ":
            d.arc([orta + egim - 0.25 * H, ust - 0.5 * H, orta + egim + 0.25 * H, ust - 0.1 * H], 20, 160,
                  fill=255, width=max(2, round(0.13 * H)))
        elif c in "ÇŞ":
            t = ust + H
            d.polygon([(orta - 0.05 * H, t - 0.05 * H), (orta + 0.14 * H, t - 0.05 * H),
                       (orta + 0.02 * H, t + 0.2 * H), (orta - 0.2 * H, t + 0.2 * H),
                       (orta - 0.17 * H, t + 0.11 * H), (orta - 0.04 * H, t + 0.11 * H)], fill=255)
    b = out.getbbox()
    return out.crop(b if kirp else (b[0], 0, b[2], out.height))


def ciz(ozgun: dict, no: int, yeni: Image.Image, maske: Image.Image, lib: dict) -> list[str]:
    """Bir atlastaki etiketleri Türkçeleriyle değiştirir; dizilen metinleri döndürür."""
    yapilan = []
    for n, kutu, metin in ETIKETLER:
        if n != no or metin not in TURKCE:
            continue
        tr = TURKCE[metin]
        parca = ozgun[no].crop(kutu)
        alfa = parca.getchannel("A").point(lambda v: 255 if v > 30 else 0)
        bx = alfa.getbbox()
        x0, y0, x1, y1 = kutu[0] + bx[0], kutu[1] + bx[1], kutu[0] + bx[2], kutu[1] + bx[3]
        en, boy = x1 - x0, y1 - y0
        siyah = sum(1 for p in parca.getdata() if p[3] > 200 and p[0] < 60)
        dolu = sum(1 for v in alfa.getdata() if v)
        kontur = (2 if boy > 22 else 1) if siyah > 0.12 * dolu else 0
        kavis = KAVISLI.get(metin)
        h = round(kavis * 1.25) if kavis else boy - 2 * kontur
        m = diz(lib, tr, h / 1.3)
        gen = min(en - 2 * kontur, round(m.width * h / m.height))
        m = m.resize((gen, h), Image.Resampling.LANCZOS)
        tuval = Image.new("L", (en, boy))
        px = (en - gen) // 2
        if kavis:
            sarkma = max(0, boy - 2 * kontur - h)
            for i in range(gen):
                u = (i - gen / 2) / (gen / 2)
                tuval.paste(m.crop((i, 0, i + 1, h)), (px + i, kontur + round(sarkma * u * u)))
        else:
            tuval.paste(m, (px, (boy - h) // 2))
        bos = Image.new("RGBA", (en, boy), (0, 0, 0, 0))
        if kontur:
            bos.paste((0, 0, 0, 255), (0, 0), tuval.filter(ImageFilter.MaxFilter(2 * kontur + 1)))
        bos.paste(Image.new("RGBA", (en, boy), (255, 255, 255, 255)), (0, 0), tuval)
        yeni.paste(bos, (x0, y0))
        maske.paste(255, (x0, y0, x1, y1))
        yapilan.append(tr)
    return yapilan
