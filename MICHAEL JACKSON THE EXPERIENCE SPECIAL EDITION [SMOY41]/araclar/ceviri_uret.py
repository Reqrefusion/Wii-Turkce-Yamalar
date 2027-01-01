#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SMOY41 ceviri/metinler.csv ureticisi (kaynak MJ.bf + sozluk dosyalari).

Girdiler:
  kaynak MJ.bf (TEMP/opencode/wii/SMOY41/kaynak/DATA/files/MJ.bf)
  ceviri/tutorial_satirlari.tsv : 28017c7e.bin altyazi satirlari (sira -> TR)
  ceviri/kredi_sozlugu.py       : 28017c79.bin kredi dizeleri (EN -> TR)
  bu dosyadaki UI_TR             : arayuz / sistem / video adi dizeleri
Cikti: ceviri/metinler.csv (Dosya, Nesne, Sira, Key, EN, TR)
"""
from __future__ import annotations

import csv
import os
import re
import sys
from collections import Counter
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OYUN / "araclar"))
sys.path.insert(0, str(OYUN / "ceviri"))
from yama_uret import abe_kayitlar, abe_sabitler, abe_veri_oku, metin_oku  # noqa: E402
from kredi_sozlugu import CRED  # noqa: E402

ID6 = "SMOY41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "MJ.bf"
HEDEFLER = ["28017c60", "28017c65", "28017c6a", "28017c6f", "28017c74", "28017c79", "28017c7e"]
TUT = OYUN / "ceviri" / "tutorial_satirlari.tsv"
CSV = OYUN / "ceviri" / "metinler.csv"

UI_TR = {
    # --- 28017c60 sistem / kayit mesajlari
    "Saving. Please do not touch the POWER Button or RESET.": "Kaydediliyor. Lütfen POWER Düğmesine veya RESET'e dokunmayın.",
    "/S10/There is not enough available space in the Wii System Memory.\nCreate 1 block of free space either by moving data to an SD Card or deleting data in the Wii console's Data Management screen.": "/S10/Wii Sistem Belleğinde yeterli boş alan yok.\nVerileri SD Karta taşıyarak veya Wii konsolunun Veri Yönetimi ekranından veri silerek 1 blok boş alan oluşturun.",
    "/S7/Continue without saving": "/S7/Kaydetmeden devam et",
    "/S7/Return to the Wii Menu Data Management screen": "/S7/Wii Menüsü Veri Yönetimi ekranına dön",
    "/S10/There is not enough available space in the Wii System Memory.\nEither move data to an SD Card or delete data in the Wii console's Data Management screen.": "/S10/Wii Sistem Belleğinde yeterli boş alan yok.\nVerileri SD Karta taşıyın veya Wii konsolunun Veri Yönetimi ekranından veri silin.",
    "The file cannot be used because the data is corrupted.": "Veriler bozuk olduğu için dosya kullanılamıyor.",
    "Continue without saving//loading": "Kaydetmeden//yüklemeden devam et",
    "Delete file": "Dosyayı sil",
    "The Wii System Memory has been damaged.\nRefer to the Wii Operations Manual for details.": "Wii Sistem Belleği hasar görmüş.\nAyrıntılar için Wii Kullanım Kılavuzu'na bakın.",
    "Could not access the Wii System Memory.\nRefer to the Wii Operations Manual for details.\n": "Wii Sistem Belleğine erişilemedi.\nAyrıntılar için Wii Kullanım Kılavuzu'na bakın.\n",
    "An error occurred while accessing the Wii System Memory.\nRefer to the Wii Operations Manual for details.": "Wii Sistem Belleğine erişilirken bir hata oluştu.\nAyrıntılar için Wii Kullanım Kılavuzu'na bakın.",
    "Please insert the Michael Jackson The Experience disc.": "Lütfen Michael Jackson The Experience diskini takın.",
    "The disc could not be read. Refer to the Wii Operations Manual for details.": "Disk okunamadı. Ayrıntılar için Wii Kullanım Kılavuzu'na bakın.",
    "An error has occurred.\n\nPress the EJECT Button, remove the disc, and turn off the power to the console. Please read the Wii Operations Manual for further instructions.\n": "Bir hata oluştu.\n\nEJECT Düğmesine basın, diski çıkarın ve konsolun gücünü kapatın. Daha fazla bilgi için lütfen Wii Kullanım Kılavuzu'nu okuyun.\n",
    "Your current progress will be lost.\nAre you sure you want to restart?": "Mevcut ilerlemeniz kaybolacak.\nYeniden başlatmak istediğinizden emin misiniz?",
    "Yes": "Evet",
    "No": "Hayır",
    "Your current progress will be lost.\nAre you sure you want to return to the Main menu?": "Mevcut ilerlemeniz kaybolacak.\nAna menüye dönmek istediğinizden emin misiniz?",
    "texte non appelé": "metin çağrılmadı",
    "Back": "Geri",
    "blocks": "blok",
    "block": "blok",
    "Error Code": "Hata Kodu",
    "Your\xa0current\xa0progress\xa0will\xa0be\xa0lost.\nAre\xa0you\xa0sure\xa0you\xa0want\xa0to\xa0return\xa0to\xa0the\xa0Song\xa0Selection?": "Mevcut\xa0ilerlemeniz\xa0kaybolacak.\nŞarkı\xa0Seçimine\xa0dönmek\xa0istediğinizden\xa0emin\xa0misiniz?",
    "Please disconnect the Nunchuk.": "Lütfen Nunchuk'u çıkarın.",
    "Are you sure you want to return to the Video Selection?": "Video Seçimine dönmek istediğinizden emin misiniz?",
    "Bad (Special Edition) - 2001": "Bad (Özel Sürüm) - 2001",
    # --- 28017c65 oyun / oyuncu / zorluk / mod
    "/S0.25/Press √ to skip": "/S0.25/Atlamak için √ tuşuna basın",
    "Player 1": "Oyuncu 1",
    "Player": "Oyuncu",
    "/S0.4/Press\n/s0.05/ \n/s0.45/√ \n/s0.05/ \n/S0.3/to /CBAFF00/START": "/S0.4/Başlatmak\n/s0.05/ \n/s0.45/√ \n/s0.05/ \n/S0.3/için /CBAFF00/BASIN",
    "/S0.4/Press\n/s0.05/ \n/s0.45/√\n/s0.05/ \n/S0.3/to JOIN": "/S0.4/Katılmak\n/s0.05/ \n/s0.45/√\n/s0.05/ \n/S0.3/için BASIN",
    "/f5//s0.65/BExit": "/f5//s0.65/BÇıkış",
    "/f5//s0.65/A5More": "/f5//s0.65/A5Daha fazla",
    "OK": "Tamam",
    "Please enter your name": "Lütfen adınızı girin",
    "Game mode": "Oyun modu",
    "/S1.3/Always hold the Wii Remote firmly in your right hand,\nexactly as shown here. Mirror the dancer’s movements \non-screen as if he//she was your own reflection.\nCopy the dancer's movements as closely as possible.": "/S1.3/Wii Remote'u her zaman sağ elinizde, burada gösterildiği gibi sıkıca tutun.\nEkrandaki dansçının hareketlerini sanki o sizin//kendi\naynada yansımanızmış gibi taklit edin.\nDansçının hareketlerini olabildiğince yakından kopyalayın.",
    "Select your dancer": "Dansçınızı seçin",
    "Everyone follows Michael's choreography.": "Herkes Michael'ın koreografisini izler.",
    "Choose one of the choreographies and pair up for a duo!": "Koreografilerden birini seçin ve ikili olmak için eşleşin!",
    "Follow Michael's choreography or join the back up dancers.": "Michael'ın koreografisini izleyin ya da yedek dansçılara katılın.",
    "P1 press here to <br />Start Game": "P1 oyunu başlatmak için <br />buraya basın",
    "Difficulty": "Zorluk",
    "Easy": "Kolay",
    "Medium": "Orta",
    "Hard": "Zor",
    "Inhuman": "İnsanüstü",
    "Classic": "Klasik",
    "Duo": "İkili",
    "Crew": "Grup",
    "Michael's Choreography": "Michael'ın Koreografisi",
    "Back Up's Choreography": "Yedek Dansçı Koreografisi",
    "Partner's Choreography": "Partner Koreografisi",
    # --- 28017c6a / 28017c6f / 28017c79 arayuz
    "Press": "Basın",
    "to start": "başlamak için",
    "/S19/Options": "/S19/Seçenekler",
    "/S19/Dance": "/S19/Dans",
    "√ to join": "√ katılmak için",
    "Start": "Başla",
    "/S13/Resume": "/S13/Devam et",
    "/S13/Main menu": "/S13/Ana menü",
    "/S13/Retry": "/S13/Yeniden dene",
    "/S13/Song selection": "/S13/Şarkı seçimi",
    "Pause": "Duraklat",
    "Retry": "Yeniden dene",
    "Continue": "Devam et",
    "Cancel": "İptal",
    "Ok": "Tamam",
    "Press √ to continue": "Devam etmek için √ basın",
    "Settings": "Ayarlar",
    "Credits": "Krediler",
    "/S10/Lyrics ": "/S10/Şarkı sözleri ",
    "/S10/Pictograms": "/S10/Piktogramlar",
    "Press\n√\nto JOIN": "Katılmak için\n√\nbasın",
    "Quit": "Çık",
    "st": ".",
    "nd": ".",
    "rd": ".",
    "th": ".",
    "Score": "Puan",
    "Press π to quit": "Çıkmak için π basın",
    "/Fw0.7//l2/Hold the Wii Remote firmly in your /C00FF00/right /CFFFFFF/hand as shown on screen.": "/Fw0.7//l2/Wii Remote'u ekranda gösterildiği gibi /C00FF00/sağ /CFFFFFF/elinizde sıkıca tutun.",
    "Follow the dancer on screen\nas if it were your reflection \nin a mirror.": "Ekrandaki dansçıyı\naynada yansımanızmış gibi \ntakip edin.",
    "Good job!": "Aferin!",
    "Contest winners": "Yarışma kazananları",
    "Done": "Bitti",
    "Your current progress will be lost.\nAre you sure you want to quit?": "Mevcut ilerlemeniz kaybolacak.\nÇıkmak istediğinizden emin misiniz?",
    "/S19/Dance School": "/S19/Dans Okulu",
    "Exclusive code": "Özel kod",
    "New Exclusive track unlocked": "Yeni özel parça açıldı",
    "Click to play directely\n": "Doğrudan oynamak için tıklayın\n",
    "Wrong code.\nRetype the code carefully.": "Yanlış kod.\nKodu dikkatlice yeniden yazın.",
    "Earn": "Kazan",
    "≈ to unlock": "≈ açmak için",
    "Score ": "Puan ",
    "≈ on every song to unlock": "≈ her şarkıda açmak için",
    "Next bonus unlocks in": "Sonraki bonusun açılmasına",
    "Best score!": "En iyi puan!",
    "Enter the name of": "Adını girin:",
    "pts": "puan",
    "Training video unlocked!": "Eğitim videosu açıldı!",
    "Training videos unlocked!": "Eğitim videoları açıldı!",
    "Congratulations!": "Tebrikler!",
    "High Scores": "Yüksek Puanlar",
    "Skip": "Atla",
    "/S10/Videos in Mirror mode": "/S10/Ayna modunda videolar",
    "/S10/\"How To\" Screen": "/S10/\"Nasıl Yapılır\" Ekranı",
    "Play all songs to unlock": "Açmak için tüm şarkıları çalın",
    "Score 5 ≈ on any song to unlock": "Açmak için herhangi bir şarkıda 5 ≈ puan kazanın",
    "Play": "Oynat",
    "Play again": "Tekrar oynat",
    "Special Edition": "Özel Sürüm",
    # --- antrenman videolari (28017c6f / 28017c74)
    "Iconic Posing": "İkonik Poz",
    "Introduction": "Giriş",
    "Warm Up with Brahim": "Brahim ile Isınma",
    "Warm Up with Maryss": "Maryss ile Isınma",
    "Warm Up with Travis": "Travis ile Isınma",
    "Introduction - 2": "Giriş - 2",
}

TS = re.compile(r"^(\[[^\]]*\]\s?)(.*)$", re.S)


def main():
    b = KAYNAK.read_bytes()
    sayi, _ = abe_sabitler(b)
    ad2kt = {kt["ad"]: kt for kt in abe_kayitlar(b, sayi) if kt["slot"]}
    veriler = {}
    for h in HEDEFLER:
        d = abe_veri_oku(b, ad2kt[h + ".bin"])
        veriler[h] = metin_oku(d)
        if metin_oku(d) is None:
            raise SystemExit(h)

    # tutorial satir sozlugu: ceviri/tutorial_satirlari.tsv (EN<TAB>TR, tam satir)
    satirlar = set()
    for o in veriler["28017c7e"]:
        if o["kind"] == "stub":
            continue
        for off in o["phys"]:
            for ln in o["phys"][off].split("\n"):
                m = TS.match(ln)
                satirlar.add(m.group(2) if m else ln)
    satir_sozluk = {}
    for ln in TUT.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        en, sep, tr = ln.partition("\t")
        if not sep or en not in satirlar:
            raise SystemExit(f"tutorial sozlugunde kaynakta olmayan satir: {en!r}")
        satir_sozluk[en] = tr
    print("tutorial: kaynakta tekil satir", len(satirlar), "sozluk", len(satir_sozluk))

    def tut_cevir(s: str) -> str:
        out = []
        for ln in s.split("\n"):
            m = TS.match(ln)
            pre, tail = (m.group(1), m.group(2)) if m else ("", ln)
            out.append(pre + satir_sozluk.get(tail, tail))
        return "\n".join(out)

    rows = []
    for h in HEDEFLER:
        for oi, o in enumerate(veriler[h]):
            if o["kind"] == "stub":
                continue
            for ei, (k, off, _extra) in enumerate(o["entries"]):
                en = o["phys"][off]
                if h == "28017c7e":
                    tr = UI_TR[en] if en in UI_TR else tut_cevir(en)
                elif h == "28017c79" and oi == 1:
                    tr = CRED.get(en, en)
                else:
                    tr = UI_TR.get(en, en)
                rows.append({"Dosya": h, "Nesne": str(oi), "Sira": str(ei),
                             "Key": f"{k:08X}", "EN": en, "TR": tr})
    with CSV.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["Dosya", "Nesne", "Sira", "Key", "EN", "TR"])
        w.writeheader()
        w.writerows(rows)
    deg = sum(1 for r in rows if r["EN"] != r["TR"])
    print(f"yazildi: {CSV} ({len(rows)} satir, {deg} ceviri)")


if __name__ == "__main__":
    main()
