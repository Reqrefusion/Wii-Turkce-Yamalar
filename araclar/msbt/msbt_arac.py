#!/usr/bin/env python3
"""Wii MSBT (.msbt / .msbt.lz) çeviri aracı.

Standart kütüphane dışında bağımlılık yoktur. Görevler:

- `dokum`   : MSBT dosyasını CSV tablosuna döker (anahtar, kaynak dil, TR).
- `paketle` : CSV'deki TR sütununu şablon MSBT'ye yazıp yeni MSBT üretir.
- `dogrula` : Üretilen MSBT'yi CSV ve şablonla karşılaştırır.
- `bilgi`   : Dosya hakkında özet bilgi verir.

Yalnızca TXT2 bölümü yeniden yazılır; LBL1/ATR1/TSY1 gibi bölümler şablondan
bayt bayt korunur. Girdi `.lz` ile bitiyorsa LZ10/LZ11 açılır; çıktı `.lz`
ile bitiyorsa şablonla aynı sıkıştırma türünde paketlenir.

MSBT biçim etiketleri (0x000E / 0x000F) CSV'de kayıpsız görünür token olarak
tutulur: `MSBT:0E<grup><tür><uzunluk><argümanlar>` veya yalnız bayt `MSBT:0E`.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lz77  # noqa: E402

_HEX = set("0123456789abcdefABCDEF")


def _hex_mi(s: str) -> bool:
    return all(c in _HEX for c in s)


def etiket_coz(metin: str, pos: int):
    """`pos` konumunda MSBT:... etiketi varsa (bitis, (tur, grup, tur_kodu, arguman)) döndür.

    Uzunluk alanı okunarak argüman sınırı belirlenir; böylece etiketten hemen sonra
    gelen hex görünümlü düz metin (ör. "Add", "Failed") yanlışlıkla yutulmaz.
    """
    if not metin.startswith("MSBT:", pos):
        return None
    p = pos + 5
    if metin.startswith("0F", p) and p + 10 <= len(metin) and _hex_mi(metin[p + 2 : p + 10]):
        return p + 10, ("0F", metin[p + 2 : p + 6], metin[p + 6 : p + 10], b"")
    if metin.startswith("0E", p) and p + 14 <= len(metin) and _hex_mi(metin[p + 2 : p + 14]):
        g, t, l = metin[p + 2 : p + 6], metin[p + 6 : p + 10], metin[p + 10 : p + 14]
        uz = int(l, 16)
        son = p + 14 + 2 * uz
        if son <= len(metin) and _hex_mi(metin[p + 14 : son]):
            return son, ("0E", g, t, bytes.fromhex(metin[p + 14 : son]))
    if metin.startswith("0E", p):
        return p + 2, ("0E_tek", "", "", b"")
    return None


def etiketleri_bul(metin: str) -> list[tuple[int, int, tuple]]:
    """Metindeki ⟦MSBT:...⟧ (veya parantezsiz MSBT:...) etiketlerini bulur."""
    sonuc = []
    pos = 0
    while True:
        i = metin.find("MSBT:", pos)
        if i < 0:
            break
        bas = i
        parantezli = i > 0 and metin[i - 1] == "⟦"
        r = etiket_coz(metin, i)
        if r:
            son, bilgi = r
            if parantezli and metin[son : son + 1] == "⟧":
                bas = i - 1
                son += 1
            sonuc.append((bas, son, bilgi))
            pos = son
        else:
            pos = i + 5
    return sonuc


@dataclass
class Bolum:
    magic: str
    offset: int
    veri_baslangic: int
    boyut: int
    hizal_son: int
    baslik_sonu: bytes
    ham: bytes
    dolgu: int


@dataclass
class MSBT:
    veri: bytes
    endian: str
    kodlama: int
    bolumler: list[Bolum]
    etiketler: list[str]
    metinler_ham: list[bytes]


def u16(veri: bytes, off: int, e: str) -> int:
    return struct.unpack_from(e + "H", veri, off)[0]


def u32(veri: bytes, off: int, e: str) -> int:
    return struct.unpack_from(e + "I", veri, off)[0]


def p16(v: int, e: str) -> bytes:
    return struct.pack(e + "H", v)


def p32(v: int, e: str) -> bytes:
    return struct.pack(e + "I", v)


def _lz_ac(ham: bytes, ad: str) -> tuple[bytes, int]:
    """Ham veriyi ve varsa sıkıştırma türünü (0x10/0x11) döndürür."""
    if ad.lower().endswith(".lz"):
        return lz77.ac(ham), ham[0]
    return ham, 0


def ayristir(ham: bytes, ad: str = "", sikistirma: int = 0) -> MSBT:
    veri = ham
    if len(veri) < 0x20 or veri[:8] != b"MsgStdBn":
        raise ValueError("MSBT değil: MsgStdBn imzası yok")
    bom = veri[8:10]
    if bom == b"\xff\xfe":
        endian = "<"
    elif bom == b"\xfe\xff":
        endian = ">"
    else:
        raise ValueError(f"Bilinmeyen BOM: {bom.hex()}")
    kodlama = veri[0x0C]
    if kodlama not in (0, 1):
        raise ValueError(f"Desteklenmeyen kodlama baytı: {kodlama}")
    bolum_sayisi = u16(veri, 0x0E, endian)
    pos = 0x20
    bolumler: list[Bolum] = []
    for _ in range(bolum_sayisi):
        if pos + 0x10 > len(veri):
            raise ValueError(f"Kesik bölüm başlığı: {pos:#x}")
        magic = veri[pos : pos + 4].decode("ascii")
        boyut = u32(veri, pos + 4, endian)
        son = pos + 0x10 + boyut
        hizal_son = (son + 0x0F) & ~0x0F
        if son > len(veri):
            raise ValueError(f"{magic} bölümü dosya sonunu aşıyor")
        if hizal_son > len(veri):
            hizal_son = son
        dolgu = veri[son] if son < hizal_son else 0xAB
        bolumler.append(
            Bolum(magic, pos, pos + 0x10, boyut, hizal_son, veri[pos + 8 : pos + 16], veri[pos:hizal_son], dolgu)
        )
        pos = hizal_son
    if pos != len(veri):
        raise ValueError(f"Çözümlenen uzunluk {pos:#x} != dosya uzunluğu {len(veri):#x}")

    smap = {b.magic: b for b in bolumler}
    if "LBL1" not in smap or "TXT2" not in smap:
        raise ValueError("LBL1 veya TXT2 bölümü yok")

    txt = smap["TXT2"]
    sayi = u32(veri, txt.veri_baslangic, endian)
    if sayi > 200000:
        raise ValueError(f"TXT2 sayısı makul değil: {sayi}")
    ofsetler = [u32(veri, txt.veri_baslangic + 4 + i * 4, endian) for i in range(sayi)]
    if ofsetler and ofsetler[0] < 4 + 4 * sayi:
        raise ValueError("TXT2 ofset tablosu metin verisiyle çakışıyor")
    metinler: list[bytes] = []
    for i, off in enumerate(ofsetler):
        nxt = ofsetler[i + 1] if i + 1 < sayi else txt.boyut
        if off > nxt or nxt > txt.boyut:
            raise ValueError(f"Geçersiz TXT2 ofseti: {i}")
        metinler.append(veri[txt.veri_baslangic + off : txt.veri_baslangic + nxt])

    lbl = smap["LBL1"]
    grup_sayisi = u32(veri, lbl.veri_baslangic, endian)
    etiketler: list[Optional[str]] = [None] * sayi
    for g in range(grup_sayisi):
        adet = u32(veri, lbl.veri_baslangic + 4 + g * 8, endian)
        rel = u32(veri, lbl.veri_baslangic + 8 + g * 8, endian)
        q = lbl.veri_baslangic + rel
        for _ in range(adet):
            n = veri[q]
            q += 1
            ad = veri[q : q + n].decode("ascii")
            q += n
            idx = u32(veri, q, endian)
            q += 4
            if idx >= sayi:
                raise ValueError(f"Etiket {ad} geçersiz dizin {idx}")
            if etiketler[idx] is not None:
                raise ValueError(f"Yinelenen etiket dizini {idx}")
            etiketler[idx] = ad
    if any(x is None for x in etiketler):
        eksik = [i for i, x in enumerate(etiketler) if x is None][:10]
        raise ValueError(f"TXT2 dizinlerinin etiketi yok: {eksik}")
    return MSBT(veri, endian, kodlama, bolumler, [str(x) for x in etiketler], metinler)


def dosya_oku(ham_yol: Path) -> tuple[MSBT, int]:
    ham = ham_yol.read_bytes()
    veri, sik = _lz_ac(ham, ham_yol.name)
    return ayristir(veri, ham_yol.name, sik), sik


def ham_metin(ham: bytes, endian: str, kodlama: int) -> str:
    """TXT2 kaydını CSV metnine çevirir; kontrol etiketleri token olur."""
    if kodlama == 0:
        if ham.endswith(b"\x00"):
            ham = ham[:-1]
        return ham.decode("utf-8")
    out: list[str] = []
    i = 0
    while i + 2 <= len(ham):
        c = u16(ham, i, endian)
        if c == 0:
            break
        if c == 0x000E:
            if i + 8 <= len(ham):
                grup = u16(ham, i + 2, endian)
                tur = u16(ham, i + 4, endian)
                uz = u16(ham, i + 6, endian)
                if i + 8 + uz <= len(ham):
                    arg = ham[i + 8 : i + 8 + uz]
                    out.append(f"⟦MSBT:0E{grup:04X}{tur:04X}{uz:04X}{arg.hex().upper()}⟧")
                    i += 8 + uz
                    continue
            out.append("⟦MSBT:0E⟧")
            i += 2
        elif c == 0x000F:
            if i + 6 > len(ham):
                raise ValueError("Kesik 0x000F etiketi")
            grup = u16(ham, i + 2, endian)
            tur = u16(ham, i + 4, endian)
            out.append(f"⟦MSBT:0F{grup:04X}{tur:04X}⟧")
            i += 6
        else:
            if 0xD800 <= c <= 0xDBFF and i + 4 <= len(ham):
                c2 = u16(ham, i + 2, endian)
                bs = ham[i : i + 4] if 0xDC00 <= c2 <= 0xDFFF else ham[i : i + 2]
            else:
                bs = ham[i : i + 2]
            i += len(bs)
            out.append(bs.decode("utf-16le" if endian == "<" else "utf-16be"))
    # CSV'de hücre içi satır sonu yerine görünür \n kullan (3DS deposundaki tablolarla aynı kural)
    return "".join(out).replace("\r\n", "\\n").replace("\n", "\\n").replace("\r", "\\r")


def metin_ham(metin: str, endian: str, kodlama: int) -> bytes:
    """CSV metnini TXT2 kaydına (sonlandırıcı 0x0000 dahil) çevirir."""
    if kodlama == 0:
        return metin.encode("utf-8") + b"\x00"
    out = bytearray()
    onceki = 0
    for bas, son, (tur, g, t, arg) in etiketleri_bul(metin):
        duz = metin[onceki:bas]
        if "\x0e" in duz or "\x0f" in duz:
            raise ValueError("Düz metinde ham kontrol karakteri olamaz")
        out += _duz_kodla(duz, endian)
        if tur == "0E":
            out += p16(0x000E, endian) + p16(int(g, 16), endian) + p16(int(t, 16), endian) + p16(len(arg), endian) + arg
        elif tur == "0E_tek":
            out += p16(0x000E, endian)
        else:
            out += p16(0x000F, endian) + p16(int(g, 16), endian) + p16(int(t, 16), endian)
        onceki = son
    kuyruk = metin[onceki:]
    if "\x0e" in kuyruk or "\x0f" in kuyruk:
        raise ValueError("Düz metinde ham kontrol karakteri olamaz")
    out += _duz_kodla(kuyruk, endian)
    out += p16(0, endian)
    return bytes(out)


def _duz_kodla(duz: str, endian: str) -> bytes:
    """Düz metni kodlar; `\\n` ve `\\r` kaçışlarını gerçek satır sonuna çevirir."""
    duz = duz.replace("\\n", "\n").replace("\\r", "\r")
    return duz.encode("utf-16le" if endian == "<" else "utf-16be")


def kur(m: MSBT, yeni_metinler: list[str]) -> bytes:
    """Yalnız TXT2 bölümünü yeniden yazarak MSBT üretir."""
    if len(yeni_metinler) != len(m.metinler_ham):
        raise ValueError("Mesaj sayısı uyuşmuyor")
    ham_liste = [metin_ham(t, m.endian, m.kodlama) for t in yeni_metinler]
    sayi = len(ham_liste)
    tablo = 4 + 4 * sayi
    ofsetler = []
    calisan = tablo
    for h in ham_liste:
        ofsetler.append(calisan)
        calisan += len(h)
    txt = bytearray()
    txt += p32(sayi, m.endian)
    for off in ofsetler:
        txt += p32(off, m.endian)
    for h in ham_liste:
        txt += h

    out = bytearray(m.veri[:0x20])
    for b in m.bolumler:
        if b.magic != "TXT2":
            out += b.ham
            continue
        sb = bytearray()
        sb += b"TXT2"
        sb += p32(len(txt), m.endian)
        sb += b.baslik_sonu
        sb += txt
        sb += bytes([b.dolgu]) * ((-len(sb)) % 16)
        out += sb
    out[0x12:0x16] = p32(len(out), m.endian)
    return bytes(out)


def token_imzasi(metin: str) -> list[str]:
    return sorted(s for _, _, (tur, g, t, arg) in etiketleri_bul(metin) for s in [
        "MSBT:0E_tek" if tur == "0E_tek" else (f"MSBT:{tur}:{g.upper()}:{t.upper()}:{arg.hex().upper()}")
    ])


# --- CSV ---------------------------------------------------------------------

def csv_oku(yol: Path) -> tuple[list[str], list[dict]]:
    with yol.open("r", encoding="utf-8-sig", newline="") as f:
        okuyucu = csv.DictReader(f)
        alanlar = list(okuyucu.fieldnames or [])
        satirlar = list(okuyucu)
    return alanlar, satirlar


def sutun_sec(alanlar: list[str], adaylar: list[str]) -> Optional[str]:
    kucuk = {a.strip().lower(): a for a in alanlar}
    for a in adaylar:
        if a in kucuk:
            return kucuk[a]
    return None


# --- Komutlar ----------------------------------------------------------------

def cmd_dokum(args) -> int:
    girdi = Path(args.girdi)
    m, _ = dosya_oku(girdi)
    satirlar = []
    for etiket, ham in zip(m.etiketler, m.metinler_ham):
        kaynak = ham_metin(ham, m.endian, m.kodlama)
        satirlar.append({"anahtar": etiket, args.kaynak_sutun: kaynak, "TR": ""})
    cikti = Path(args.cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    with cikti.open("w", encoding="utf-8-sig", newline="") as f:
        yaz = csv.DictWriter(f, fieldnames=["anahtar", args.kaynak_sutun, "TR"], lineterminator="\n")
        yaz.writeheader()
        yaz.writerows(satirlar)
    print(f"{len(satirlar)} mesaj döküldü -> {cikti}")
    return 0


def cmd_paketle(args) -> int:
    sablon_yolu = Path(args.sablon)
    m, sik = dosya_oku(sablon_yolu)
    alanlar, satirlar = csv_oku(Path(args.csv))
    tr_sutun = sutun_sec(alanlar, ["tr", "tr_turkish", "turkish", "turkce", "türkçe"])
    anahtar_sutun = sutun_sec(alanlar, ["anahtar", "key", "label", "id"])
    if not tr_sutun or not anahtar_sutun:
        print(f"HATA: CSV'de anahtar/TR sütunu yok. Sütunlar: {alanlar}", file=sys.stderr)
        return 1
    tr_map = {}
    for s in satirlar:
        k = (s.get(anahtar_sutun) or "").strip()
        if k:
            tr_map[k] = s.get(tr_sutun) or ""
    yeni: list[str] = []
    eksik = 0
    for etiket, ham in zip(m.etiketler, m.metinler_ham):
        orijinal = ham_metin(ham, m.endian, m.kodlama)
        tr = tr_map.get(etiket, "")
        if tr is None or tr == "":
            eksik += 1
            yeni.append(orijinal)
        else:
            yeni.append(tr)
    veri = kur(m, yeni)
    cikti = Path(args.cikti)
    cikti.parent.mkdir(parents=True, exist_ok=True)
    if cikti.name.lower().endswith(".lz"):
        if args.bicim == "lz11" or (args.bicim == "otomatik" and sik == lz77.LZ11):
            cikti.write_bytes(lz77.sikistir_lz11(veri))
        elif args.bicim == "lz10" or (args.bicim == "otomatik" and sik == lz77.LZ10):
            cikti.write_bytes(lz77.sikistir_lz10(veri))
        elif args.bicim == "otomatik" and sik == 0:
            cikti.write_bytes(lz77.sikistir_lz11(veri))
        else:
            print(f"HATA: bilinmeyen biçim {args.bicim}", file=sys.stderr)
            return 1
    else:
        cikti.write_bytes(veri)
    print(f"{len(yeni)} mesaj; {len(yeni) - eksik} çevrildi, {eksik} kaynaktan korundu -> {cikti}")
    return 0


def cmd_dogrula(args) -> int:
    sablon, _ = dosya_oku(Path(args.sablon))
    uretilen, _ = dosya_oku(Path(args.uretilen))
    if sablon.etiketler != uretilen.etiketler:
        print("HATA: etiket listesi değişmiş", file=sys.stderr)
        return 1
    alanlar, satirlar = csv_oku(Path(args.csv))
    tr_sutun = sutun_sec(alanlar, ["tr", "tr_turkish", "turkish", "turkce", "türkçe"])
    anahtar_sutun = sutun_sec(alanlar, ["anahtar", "key", "label", "id"])
    if not tr_sutun or not anahtar_sutun:
        print("HATA: CSV sütunları tanınmadı", file=sys.stderr)
        return 1
    tr_map = {(s.get(anahtar_sutun) or "").strip(): (s.get(tr_sutun) or "") for s in satirlar}
    hata = 0
    for i, (etiket, ham) in enumerate(zip(uretilen.etiketler, uretilen.metinler_ham)):
        uretilen_metin = ham_metin(ham, uretilen.endian, uretilen.kodlama)
        beklenen = tr_map.get(etiket, "")
        if beklenen:
            if uretilen_metin != beklenen:
                hata += 1
                if hata <= 10:
                    print(f"HATA {etiket}: beklenen {beklenen!r}, bulunan {uretilen_metin!r}", file=sys.stderr)
            seb = ham_metin(sablon.metinler_ham[i], sablon.endian, sablon.kodlama)
            if token_imzasi(beklenen) != token_imzasi(seb):
                hata += 1
                if hata <= 10:
                    print(f"UYARI {etiket}: etiket tokenları kaynakla farklı", file=sys.stderr)
    if hata:
        print(f"{hata} sorun bulundu", file=sys.stderr)
        return 1
    print(f"OK: {len(uretilen.etiketler)} mesaj doğrulandı.")
    return 0


def cmd_bilgi(args) -> int:
    m, sik = dosya_oku(Path(args.girdi))
    bilgi = {
        "dosya": str(args.girdi),
        "sikistirma": hex(sik) if sik else "yok",
        "endian": m.endian,
        "kodlama": m.kodlama,
        "bolumler": [b.magic for b in m.bolumler],
        "mesaj_sayisi": len(m.etiketler),
        "etiketler": m.etiketler,
    }
    if args.json:
        print(json.dumps(bilgi, ensure_ascii=False, indent=2))
    else:
        print(f"Sıkıştırma: {bilgi['sikistirma']}, endian: {m.endian}, kodlama: {m.kodlama}")
        print(f"Bölümler: {', '.join(bilgi['bolumler'])}")
        print(f"Mesaj sayısı: {len(m.etiketler)}")
        for etiket, ham in list(zip(m.etiketler, m.metinler_ham))[:20]:
            print(f"  {etiket}: {ham_metin(ham, m.endian, m.kodlama)!r}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Wii MSBT çeviri aracı")
    alt = ap.add_subparsers(dest="komut", required=True)

    d = alt.add_parser("dokum", help="MSBT -> CSV")
    d.add_argument("--girdi", required=True)
    d.add_argument("--cikti", required=True)
    d.add_argument("--kaynak-sutun", default="EN")
    d.set_defaults(fn=cmd_dokum)

    p = alt.add_parser("paketle", help="CSV + şablon -> MSBT")
    p.add_argument("--csv", required=True)
    p.add_argument("--sablon", required=True)
    p.add_argument("--cikti", required=True)
    p.add_argument("--bicim", choices=["otomatik", "lz10", "lz11"], default="otomatik")
    p.set_defaults(fn=cmd_paketle)

    g = alt.add_parser("dogrula", help="Üretilen MSBT'yi CSV ve şablonla karşılaştır")
    g.add_argument("--csv", required=True)
    g.add_argument("--sablon", required=True)
    g.add_argument("--uretilen", required=True)
    g.set_defaults(fn=cmd_dogrula)

    b = alt.add_parser("bilgi", help="MSBT özeti")
    b.add_argument("--girdi", required=True)
    b.add_argument("--json", action="store_true")
    b.set_defaults(fn=cmd_bilgi)

    args = ap.parse_args()
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
