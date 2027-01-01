#!/usr/bin/env python3
"""Wii Party'nin kalan İngilizce resim yazıları (sonuç, duyuru ve olay adları).

Stil: "a" özgün renk geçişi + beyaz çerçeve, "s" siyah + beyaz çerçeve, "si" aynısı eğik ve sola yaslı,
"b" düz beyaz maske, "k0" düz siyah maske. Listelerde satır sayısı sabit aralıklıdır.
"""
import tempfile
from pathlib import Path

from PIL import Image, ImageFilter

import brfnt_tr as B
import gorsel_metin as G
import strap_ortak as S
from wiiparty_duyuru_yazi import runs
from wiiparty_menu_yazi import ARAC, satir_maskesi

KOK = "/locale/en_EU/layout/"
SIRA = [f"{n}." for n in range(1, 11)]
LISTE_ADLARI = [
    "Oyun Adası", "Çark Yarışı", "Dünya Turu", "Mii Eşleştirme", "Denge: İkiye Katlama",
    "Arkadaşlık Testi", "Kart Eşleştirme", "Arkadaş Yarışması", "", "Saatli Bomba", "",
    "Kelime Bombası", "Hayvan Bulmaca", "Hızlı Kart Kapma", "Sakla ve Bul", "Bingo",
    "Denge: Zamana Karşı", "Ters Kurallar", "Tek Oyuncu", "Kapışma"]
OLAYLAR = ["UFO", "UFO Filosu", "Buluşma", "Hortum", "Para Toplama", "Hediye Zamanı", "Para Bölüşme",
           "Para Dağıtımı", "Karın Ağrısı", "Kart Kapmaca", "Hırsız", "Balon Patlatma"]

# arşiv: {doku: (stil, metin | [satırlar], sabit satır sayısı ya da None)}
KAYITLAR = {
    "mr_score/common": {
        "rank": ("a", SIRA[:4], 5),  # beşinci satır taç simgesi: özgün kalır
        "telop_losstime_turn": ("a", "Uzatma", None),
        "telop_turn": ("a", "Tur", None)},
    "mr_score/opening": {"mr_name": ("si", LISTE_ADLARI, 20)},
    "mr_score/wmr_031": {"telop_happening_text": ("a", OLAYLAR, 20)},
    "mr_score/wmr_052": {
        "rank02": ("s", SIRA, 10),
        "telop_people_miss": ("a", "Dengede Mii yok!", None),
        "telop_safe_2": ("a", "dengede!", None)},
    "mr_score/wmr_062": {"telop_rank_clear": ("a", ["A Seviyesi", "B Seviyesi", "C Seviyesi", "D Seviyesi"], 4)},
    "mr_score/wmr_083": {"telop_remainder_person": ("s", "Kalan çift:", None)},
    "mr_score/wmr_711": {"telop_lap_miss": ("a", ["Patladığı tur:", "Patladığı tur:"], None)},
    "mr_score/wmr_713": {
        "telop_answer_example": ("a", "Örnekler", None),
        "telop_times_miss": ("a", "Patlayan sözcük:", None)},
    "mr_score/wmr_731": {
        "telop_more": ("a", "Kalan", None),
        "telop_second": ("a", "Saniye", None),
        "telop_win_lose_s": ("a", ["Zafer!", "Olmadı"], None)},
    "mr_telop/common": {
        "telop_champion": ("a", "Zafer!", None),
        "telop_final_round": ("a", "Son Set", None),
        "telop_finished": ("a", "tamam", None),
        "telop_game_finished": ("a", "Oyun Bitti", None),
        "telop_game_start": ("a", "Başla", None),
        "telop_goal": ("a", "Zafer!", None),
        "telop_last_turn": ("a", "Son Tur", None),
        "telop_result_announcement": ("a", "Sonuç Zamanı", None),
        "telop_retire": ("a", "Olmadı", None),
        "telop_win": ("a", "Zafer!", None)},
    "mr_telop/mr_adventure_road": {
        "telop_challenge_time": ("a", "Mücadele Zamanı", None),
        "telop_happening": ("a", "Sürpriz Zamanı", None),
        "telop_last_challenge": ("a", "Son Mücadele", None),
        "telop_same_number_bonus": ("a", "İki Katı!", None)},
    "mr_telop/mr_balance_ship": {"telop_safe": ("a", "Dengede", None)},
    "mr_telop/mr_bowwow_karuta": {
        "telop_correct_answer": ("a", "Doğru!", None),
        "telop_reach_2": ("b", "Bir kaldı!", None),
        "telop_reach_c_2": ("k0", "Bir kaldı!", None)},
    "mr_telop/mr_hide_remocon": {
        "telop_discovery": ("a", "Bulundu!", None),
        "telop_hide_remocon": ("a", "Saklanma Zamanı", None),
        "telop_wii_remocon_discover": ("a", [f"Wii Remote {n} bulundu!" for n in range(1, 5)], 4)},
    "mr_telop/mr_kokontozai_bomb": {"telop_lap": ("a", "Tur", None)},
    "mr_telop/mr_lier_hunter": {
        "telop_hunter_chance": ("a", "Av Zamanı", None),
        "telop_liar_announce": ("a", "Hileci Kim?", None)},
    "mr_telop/mr_matching_mii": {
        "telop_combo": ("a", ["Kombo", "Renk Kombosu"], None),
        "telop_pair_get": ("b", "Eşleşme!", None),
        "telop_pair_get_c": ("k0", "Eşleşme!", None),
        "telop_person": ("a", "Mii Sayısı", None),
        "telop_plutinum_pair_get": ("a", "Platin Çift!", None)},
    "mr_telop/mr_mii_jong": {
        "telop_clear_mii": ("a", "Silici Mii", None),
        "telop_reach": ("b", "Bir kaldı!", None),
        "telop_reach_c": ("k0", "Bir kaldı!", None),
        "telop_trade_mii": ("a", "Takas Mii", None),
        "telop_wild_mii": ("b", "Joker Mii", None),
        "telop_wild_mii_c": ("b", "Joker Mii", None)},
    "mr_telop/mr_minigame_bingo": {"telop_minigame_ball": ("a", "Mini Oyun!", None)},
    "mr_telop/mr_my_feeling": {
        "telop_correct_answer_announce": ("a", "Cevap Zamanı", None),
        "telop_last_question": ("a", "Son Soru", None),
        "telop_question": ("a", "Soru", None)},
    "mr_telop/mr_pair_checker": {"telop_synchro_test": ("a", "Soru Testi", None)},
}


def uyar(c, stil: str) -> bool:
    r, g, b, a = c
    if a <= 200:
        return False
    if stil == "b":
        return min(r, g, b) > 200
    if stil in ("s", "si", "k0"):
        return max(r, g, b) < 90
    return min(r, g, b) < 200 and max(r, g, b) > 80


def doygun(c) -> bool:
    r, g, b, a = c
    en, az = max(r, g, b), min(r, g, b)
    return a > 200 and en > 90 and (en - az) > en * 0.45


def olc(bolge: Image.Image, stil: str):
    """Satırın (taban, büyük harf boyu, renk geçişi, sol, sağ) ölçüleri; yazı yoksa None."""
    px = bolge.load()
    satirlar, xs = {}, []
    noktalar = [px[x, y] for y in range(bolge.height) for x in range(bolge.width)]
    # Soluk renkli yazıda (gümüş, mor-gri) doygunluk süzgeci harfleri kaçırır.
    canli = stil == "a" and sum(map(doygun, noktalar)) > 0.5 * max(1, sum(uyar(c, stil) for c in noktalar))
    for y in range(bolge.height):
        x = [i for i in range(bolge.width) if (doygun(px[i, y]) if canli else uyar(px[i, y], stil))]
        if len(x) >= 2:
            satirlar[y] = sorted((px[i, y] for i in x), key=sum)
            xs += x
    if not satirlar:
        return None
    en_cok = max(map(len, satirlar.values()))
    ust = min(satirlar)
    taban = max(y for y, c in satirlar.items() if len(c) > en_cok * 0.3) + 1
    gecis = [satirlar[y][len(satirlar[y]) // 2][:3] for y in range(ust, taban)
             if y in satirlar and len(satirlar[y]) > en_cok * 0.3]
    gecis = [sorted(gecis[max(0, i - 1):i + 2], key=sum)[len(gecis[max(0, i - 1):i + 2]) // 2] for i in range(len(gecis))]
    return taban, taban - ust, gecis, min(xs), max(xs) + 1


def ciz(f, metin: str, stil: str, cap: float, gecis, en_fazla: int):
    k = 4
    h = satir_maskesi(f, "H").getbbox()
    olcek = cap * k / (h[3] - h[1])
    maske = satir_maskesi(f, metin)
    x0, _, x1, _ = maske.getbbox()
    duz = stil in ("b", "k0")
    cerceve = (1 if duz else max(1, round(cap / 10))) * k
    golge = 0 if duz else max(1, round(cap / 12)) * k
    sinir = en_fazla * k - 2 * cerceve
    if sinir < (x1 - x0) * olcek * 0.82:
        olcek = sinir / ((x1 - x0) * 0.82)
    gen = min(int((x1 - x0) * olcek), sinir)
    yuk = int(maske.height * olcek)
    buyuk = maske.crop((x0, 0, x1, maske.height)).resize((gen, yuk), Image.LANCZOS)
    tuval = Image.new("L", (gen + 2 * cerceve, yuk + 2 * cerceve + golge))
    tuval.paste(buyuk, (cerceve, cerceve))
    dolgu = tuval.filter(ImageFilter.MaxFilter(max(3, int(cap / 14) * 2 + 3)))
    taban = cerceve + h[3] * olcek
    if duz:
        renk = (255, 255, 255) if stil == "b" else (0, 0, 0)
        sonuc = Image.new("RGBA", tuval.size, renk + (0,))
        sonuc.paste(renk + (255,), (0, 0), dolgu)
    else:
        dis = dolgu.filter(ImageFilter.MaxFilter(2 * cerceve - 1))
        boya = Image.new("RGB", tuval.size)
        for y in range(tuval.height):
            t = (y - (taban - cap * k)) / (cap * k)
            boya.paste(gecis[min(len(gecis) - 1, max(0, int(t * len(gecis))))], (0, y, tuval.width, y + 1))
        sonuc = Image.new("RGBA", tuval.size, (20, 20, 30, 0))
        g = Image.new("L", tuval.size)
        g.paste(dis, (0, golge))
        sonuc.paste((20, 20, 30, 255), (0, 0), g)
        sonuc.paste((255, 255, 255, 255), (0, 0), dis)
        sonuc.paste(boya, (0, 0), dolgu)
    sonuc = sonuc.resize((tuval.width // k, tuval.height // k), Image.LANCZOS)
    if stil == "si":
        egim = 0.2
        ek = int(sonuc.height * egim)
        sonuc = sonuc.transform((sonuc.width + ek, sonuc.height), Image.AFFINE, (1, egim, -ek, 0, 1, 0), Image.BICUBIC)
        if sonuc.width > en_fazla:
            sonuc = sonuc.resize((en_fazla, sonuc.height), Image.LANCZOS)
    kutu = sonuc.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    return sonuc.crop((0, kutu[1], sonuc.width, kutu[3])), taban / k - kutu[1]


def doku(f, im: Image.Image, stil: str, metin, sabit):
    w, h = im.size
    satirlar = [metin] if isinstance(metin, str) else metin
    if sabit:
        bantlar = [(round(h * n / sabit), round(h * (n + 1) / sabit)) for n in range(sabit)]
    elif len(satirlar) == 1:
        bantlar = [(0, h)]
    else:
        a = im.getchannel("A").point(lambda v: 255 if v > 100 else 0)
        bantlar = runs([a.crop((0, y, w, y + 1)).getbbox() is not None for y in range(h)])
        if len(bantlar) != len(satirlar):
            raise ValueError(f"{len(bantlar)} bant, {len(satirlar)} satır")
    yeni = Image.new("RGBA", im.size, (255, 255, 255, 0))
    if len(satirlar) < len(bantlar):  # kalan bantlar (simge) özgün kalır
        y = bantlar[len(satirlar)][0]
        yeni.paste(im.crop((0, y, w, h)), (0, y))
    for s, (y0, y1) in zip(satirlar, bantlar):
        olcu = olc(im.crop((0, y0, w, y1)), stil)
        if olcu is None or not s:
            continue
        taban, cap, gecis, sol, sag = olcu
        p, t = ciz(f, s, stil, cap, gecis, w - 2)
        x = max(0, min(w - p.width, sol - 2 if stil == "si" else (sol + sag - p.width) // 2))
        ust = max(y0, min(y1 - p.height, round(y0 + taban - t)))
        yeni.alpha_composite(p, (x, max(0, min(h - p.height, ust))))
    return yeni


def uret() -> None:
    arsiv = S.oyun_klasoru("SUPP01") / "yama/riivolution/SUPP01/files/system/window/text_box.arc.lz"
    f = B.Font(S.coz(arsiv.read_bytes())[0])
    dosyalar = sorted(f"{KOK}{a}.arc.lz" for a in KAYITLAR)
    yazilar = {}
    with tempfile.TemporaryDirectory() as gecici:
        kok = G._cikar("SUPP01", [f"+/files{d}" for d in dosyalar], Path(gecici))
        for arc, ogeler in KAYITLAR.items():
            duz = S.coz((kok / f"{KOK}{arc}.arc.lz".lstrip("/")).read_bytes())[0]
            uyeler = {yol.split("/")[-1]: o for yol, _, o, _ in S.yapraklar(duz)}
            dokular = list(G.dokular(duz))
            for ad, (stil, metin, sabit) in ogeler.items():
                o0 = uyeler[f"{ad}.tpl"]
                anahtar, o, z, w, h, fmt, palet = min((d for d in dokular if d[1] >= o0), key=lambda d: d[1])
                dosya = f"gorsel_resim/wiiparty_t_{arc.split('/')[-1]}_{ad}.png"
                doku(f, G.ac(duz[o:o + z], w, h, fmt, palet), stil, metin, sabit).save(ARAC / dosya)
                yazilar[anahtar] = {"resim": dosya}
    m = G.manifest()
    oyun = m["SUPP01"]
    oyun["yazilar"].update(yazilar)
    oyun["desen"] = sorted(set(oyun["desen"]) | {f"+/files{d}" for d in dosyalar})
    G.kaydet(m)
    print(len(yazilar), "doku")


if __name__ == "__main__":
    uret()
