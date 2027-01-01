#!/usr/bin/env python3
"""Wii-Türkçe-Yamalar çeviri kalite tarayıcısı.

Tüm proje klasörlerindeki CSV/TSV çeviri tablolarını tarar ve şu adayları
raporlar:

- eksik     : kaynak metin dolu, Türkçe hedef boş
- ayni      : Türkçe hedef kaynakla birebir aynı (isim/marka olabilir)
- japonca   : Türkçe hedefte kana/kanji kalıntısı
- mojibake  : Türkçe hedefte bozuk kodlama izleri (Ã, Å, â€, ï¿½ ...)
- token     : yer tutucu/kontrol kodu kümesi kaynakla uyuşmuyor
- degisken  : hedefte satır sonu dışı kontrol karakteri veya U+FFFD

Denetim, hedef sütunu yalnız İngilizceye değil dosyadaki tüm dil sütunlarına
(EU_English, EU_French, JP_Japanese, JPN ...) karşı yapılır: bir satır herhangi
bir dilde dolu olup Türkçesi boşsa eksik sayılır; yer tutucu yapısı öncelikli kaynakla karşılaştırılır.

Kullanım:
    python araclar/kalite_tarama.py
    python araclar/kalite_tarama.py --proje "Kirby Planet Robobot"
    python araclar/kalite_tarama.py --fix-mojibake
    python araclar/kalite_tarama.py --json raporlar/kalite.json --md raporlar/kalite.md

Varsayılan olarak hiçbir dosya değiştirilmez. --fix-mojibake yalnızca yeniden
yazımı bayt bayt güvenli olan dosyalarda mojibake düzeltmesi uygular.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

# --- Sabitler ---------------------------------------------------------------

ATLANAN_KLASORLER = {".git", "__pycache__", ".venv", "venv", "node_modules", "araclar", "raporlar"}

# Yazı tipi / karakter tablosu dosyaları çeviri tablosu değildir.
FONT_DOSYA_RE = re.compile(r"(fnt|font|glyph|glif|cmap|charset|karakter|kerning|width)", re.IGNORECASE)

# Kısa, uzun ve bölgesel yerel dil adları. Hash/offset/marker/box gibi
# kayıt metadata'sı dil metni DEĞİLDİR; yalnız açık metin sütunları seçilir.
KAYNAK_SUTUNLARI = [
    "eu_english", "us_english", "english", "en", "eng", "en_ocr",
    "en_text", "en_us", "en_uk", "eu_eng", "us_eng", "eng_eu", "english_eur",
    "english_usa", "uk", "us", "uken", "engl", "source", "original", "src", "engeu",
    "jp_japanese", "japanese", "jp", "ja", "jpn", "japn",
]
DIL_ADLARI = {"en", "eng", "english", "engl", "uken", "uk", "us",
    "de", "ge", "ger", "german", "fr", "fra", "fre", "frn", "fren", "french",
    "es", "sp", "spa", "span", "spanish", "it", "ita", "ital", "italian",
    "nl", "ned", "dutch", "ja", "jp", "jpn", "japn", "japanese",
    "zh", "cn", "chn", "tw", "chinese", "ko", "kr", "kor", "kore", "korean",
    "ru", "rus", "russian", "pt", "por", "ptbr", "portuguese", "pl", "polish",
    "da", "danish", "sv", "no", "fi", "mexican", "nafr", "nasp"}

def kaynak_sutunu_mu(ad: str) -> bool:
    if ad in KAYNAK_SUTUNLARI or ad in DIL_ADLARI:
        return True
    # Bölge dili veya açık _text alanı; metadata suffix'leri bilinçli dışarıda.
    parts = ad.split("_")
    return (len(parts) == 2 and (
        (parts[0] in {"eu", "us", "uk", "jp", "pal", "ntsc"} and parts[1] in DIL_ADLARI)
        or (parts[0] in DIL_ADLARI and parts[1] in {"eu", "us", "uk", "eur", "usa", "pal", "ntsc", "text"})
    ))

HEDEF_SUTUNLARI = [
    "tr_turkish", "turkish", "tr", "turkce", "türkçe",
    "tur", "turkish_current", "turkish_final", "tr_manual", "tr_text", "tr_tr",
]

KATEGORILER = ["eksik", "ayni", "japonca", "mojibake", "token", "degisken", "kapsam_disi", "harf", "bitisik", "gorunmez", "sutun", "mesafe"]

# U+30FB is a layout/selection bullet in multiple native Wii titles, not a Japanese letter.
JAPONCA_RE = re.compile(r"[\u3040-\u30fa\u30fc-\u30ff\u31f0-\u31ff\u3400-\u4dbf\u4e00-\u9fff]")
MOJIBAKE_RE = re.compile(r"(?:Ã[\u0080-\u00bf]|Å[\u0080-\u00bf]|â€|ï¿½|Ð[\u0080-\u00bf]|Ñ[\u0080-\u00bf]|\ufffd)")
TOKEN_RE = re.compile(
    r"""
    \{[^{}\n]*\}          # {0}, {#232A}, {p}
    | \[[^\[\]\n]*\]      # [VAR BE02]
    | <(?!br\b|hr\b)[^<>\n]{1,20}>  # <br>, <hr> düzen etiketi sayılmaz
    | MSBT:0E[0-9A-F]+    # MSBT biçim etiketi
    | &&\d+
    | %(?:\d+\$)?[-+0\#]*\d*(?:\.\d+)?(?:ll|l|h)?[sdiuxf]
    | \\n
    """,
    re.VERBOSE | re.IGNORECASE,
)


# --- Veri yapıları ----------------------------------------------------------

@dataclass
class Ornek:
    dosya: str
    anahtar: str
    kaynak: str
    hedef: str
    kategori: str
    hedef_sutun: str = ""


@dataclass
class ProjeSonucu:
    proje: str
    dosya: int = 0
    satir: int = 0
    sayaclar: Counter = field(default_factory=Counter)
    ornekler: dict[str, list[Ornek]] = field(default_factory=lambda: defaultdict(list))
    atlanan: list[str] = field(default_factory=list)
    duzeltilen: int = 0


# --- Yardımcılar ------------------------------------------------------------

def dosya_kodla(raw: bytes) -> tuple[str, bool]:
    """Dosya kodlamasını tahmin et; (kodlama, BOM var mı) döndür."""
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", True
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        # UTF-16 (LE/BE); "utf-16" kodeği BOM'a göre bayt sırasını seçer.
        return "utf-16", True
    for kodlama in ("utf-8", "cp1254", "cp1252", "shift_jis", "latin-1"):
        try:
            raw.decode(kodlama)
            return kodlama, False
        except UnicodeDecodeError:
            continue
    return "latin-1", False


def ayirici_bul(yol: Path, ilk_satir: str) -> str:
    if yol.suffix.lower() == ".tsv":
        return "\t"
    # Başlıkta en çok geçen ayırıcı en güvenilir işarettir; eşitlikte ilk aday kazanır.
    return max((",", ";", "\t", "|"), key=ilk_satir.count)


def normalize(metin: str) -> str:
    return re.sub(r"\s+", " ", metin).strip()


def csv_alan_siniri_ayarla() -> int:
    """Çok büyük hücreler için csv alan sınırını yükselt; eski sınırı döndür."""
    eski = csv.field_size_limit()
    sinir = sys.maxsize
    while True:
        try:
            csv.field_size_limit(sinir)
            return eski
        except OverflowError:
            # Windows'ta C long 32 bit olabilir; taşmayan en büyük değere in.
            sinir //= 10


def tokenler(metin: str) -> Counter:
    return Counter(TOKEN_RE.findall(metin))


def mojibake_duzelt(metin: str) -> str | None:
    """Yaygın çift kodlama bozulmalarını onar; emin değilse None döndür."""
    if not MOJIBAKE_RE.search(metin):
        return None
    for kaynak_kod in ("latin-1", "cp1252"):
        try:
            onarilmis = metin.encode(kaynak_kod).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if "\ufffd" in onarilmis:
            continue
        eski = len(MOJIBAKE_RE.findall(metin))
        yeni = len(MOJIBAKE_RE.findall(onarilmis))
        if yeni < eski:
            return onarilmis
    return None


def sutunlari_bul(baslik: list[str]) -> tuple[dict[str, int], dict[str, int]]:
    """Başlık satırından kaynak ve hedef sütun indekslerini çıkar."""
    kaynaklar: dict[str, int] = {}
    hedefler: dict[str, int] = {}
    for i, ad in enumerate(baslik):
        temiz = normalize(ad).lower()
        if kaynak_sutunu_mu(temiz) and temiz not in kaynaklar:
            kaynaklar[temiz] = i
        if (temiz in HEDEF_SUTUNLARI or temiz.startswith("tr_")
                or "turk" in temiz or temiz == "tr") and temiz not in hedefler:
            hedefler[temiz] = i
    return kaynaklar, hedefler


def en_iyi_kaynak(kaynaklar: dict[str, int]) -> int | None:
    for ad in KAYNAK_SUTUNLARI:
        if ad in kaynaklar:
            return kaynaklar[ad]
    return next(iter(kaynaklar.values()), None)


def en_iyi_hedef(hedefler: dict[str, int]) -> tuple[str, int] | None:
    """Aynı dosyadaki çok sayıda sürüm sütunundan kanonik olanı seç."""
    if not hedefler:
        return None
    for ad in ("tr_turkish", "turkish", "turkce", "türkçe", "tr", "tr_tr", "tr_text"):
        if ad in hedefler:
            return ad, hedefler[ad]
    surumlu = []
    for ad, i in hedefler.items():
        eslesme = re.search(r"_v(\d+)$", ad)
        surumlu.append((int(eslesme.group(1)) if eslesme else -1, ad, i))
    surumlu.sort(reverse=True)
    return surumlu[0][1], surumlu[0][2]


HARF = re.compile(r"(?<=[^\W\d_])\?+(?=[^\W\d_])|(?<!\w)\?+[^\W\d_]|[^\W\d_]\?{2,}")
BITISIK = re.compile(r"%s[^\W\d_]")
MESAFE = re.compile(r"\b([0-9]+) +miles?\b", re.I)
MIL = re.compile(r"\b([0-9]+) +mil\b", re.I)

def satir_denetle(kaynaklar: list[str], hedef: str) -> list[str]:
    """Bir hedefi tüm dil sütunlarına karşı denetler."""
    bulgular: list[str] = []
    dolu_kaynaklar = [k for k in kaynaklar if normalize(k)]
    varsa_hedef = bool(normalize(hedef))

    if dolu_kaynaklar and not varsa_hedef:
        return ["eksik"]
    if not varsa_hedef:
        return bulgular

    if any(normalize(k) == normalize(hedef) and len(normalize(k)) >= 3
           and re.search(r"[a-zçğıöşü]", k) for k in dolu_kaynaklar):
        bulgular.append("ayni")
    # Preserved <PAD=...> native controller control is not Japanese dialogue.
    # Strip only identical complete control sequences matched to a real source.
    pad = re.compile(r"<PAD=[^<>\r\n]*>")
    pad_tokens = pad.findall(hedef)
    lexical_target = (pad.sub("", hedef) if pad_tokens and
                      any(pad.findall(source) == pad_tokens for source in dolu_kaynaklar)
                      else hedef)
    if JAPONCA_RE.search(lexical_target):
        bulgular.append("japonca")
    if MOJIBAKE_RE.search(hedef):
        bulgular.append("mojibake")
    kaynak = dolu_kaynaklar[0] if dolu_kaynaklar else ""
    if hedef != kaynak:
        if HARF.search(hedef) or hedef.count("?") > kaynak.count("?") and re.search(r"[^\W\d_]\?(?:\s|$)", hedef):
            bulgular.append("harf")
        if "%s " in kaynak and BITISIK.search(hedef):
            bulgular.append("bitisik")
        if any(hedef.count(c)>kaynak.count(c) for c in ("\u200b", "\ufeff")):
            bulgular.append("gorunmez")
        miles = MESAFE.findall(kaynak)
        if miles and MIL.search(hedef) and miles != MIL.findall(hedef):
            bulgular.append("mesafe")
    if kaynak and tokenler(kaynak) != tokenler(hedef):
        bulgular.append("token")
    def native_controls(metin: str) -> tuple[str, ...]:
        return tuple(k for k in metin if ord(k) < 32 and k not in "\n\r\t")
    # A preserved native control is not a damaged translation. Native game
    # validators still enforce exact layout/order and the canonical source.
    target_controls = native_controls(hedef)
    if "\ufffd" in hedef or target_controls != native_controls(kaynak):
        bulgular.append("degisken")
    return bulgular


# --- Native proje kapsamı ---------------------------------------------------

def kapsam_disi_bos_hedef_mi(proje: str, baslik: list[str], satir: list[str], hedef: str) -> bool:
    # SB3P08 native MSG üreticisi yalnız entry içindeki eng dilini değiştirir.
    # Boş non-EN kopyalar bilinçli korunur. Dolu hedefler asla gizlenmez.
    if not proje.endswith("[SB3P08]") or normalize(hedef):
        return False
    try:
        i = baslik.index("entry")
        d = satir[i].replace(chr(92), "/").split("/")
    except (ValueError, IndexError):
        return False
    return bool(set(d) & {"ger", "fre", "spa", "ita"}) and "eng" not in d


# --- Tarama ----------------------------------------------------------------

def projeleri_bul(kok: Path) -> list[Path]:
    return sorted(
        p for p in kok.iterdir()
        if p.is_dir() and p.name not in ATLANAN_KLASORLER and not p.name.startswith(".")
    )


def dosyayi_tara(yol: Path, proje_koku: Path, proje: ProjeSonucu, ornek_siniri: int, duzelt: bool) -> None:
    raw = yol.read_bytes()
    if not raw.strip():
        return
    kodlama, _ = dosya_kodla(raw)
    try:
        metin = raw.decode(kodlama)
    except UnicodeDecodeError:
        proje.atlanan.append(f"{yol.name}: kodlama çözülemedi")
        return

    metin_satirlari = metin.splitlines()
    ilk_satir = metin_satirlari[0] if metin_satirlari else ""
    ayirici = ayirici_bul(yol, ilk_satir)

    try:
        satirlar = list(csv.reader(io.StringIO(metin, newline=""), delimiter=ayirici))
    except csv.Error:
        proje.atlanan.append(f"{yol.name}: CSV ayrıştırılamadı")
        return
    if len(satirlar) < 2:
        return

    baslik = satirlar[0]
    kaynaklar, hedefler = sutunlari_bul(baslik)
    if yol.name == "locale_u.csv" and "E" in baslik and "U" in baslik:
        kaynaklar = {"en": baslik.index("E"), "us": baslik.index("U")}
    if not hedefler or not kaynaklar:
        return
    kaynak_i = en_iyi_kaynak(kaynaklar)
    hedef_secim = en_iyi_hedef(hedefler)
    if kaynak_i is None or hedef_secim is None:
        return
    hedef_adi, hedef_i = hedef_secim
    kaynak_indeksleri = [kaynak_i] + sorted(set(kaynaklar.values()) - {kaynak_i})

    proje.dosya += 1
    degisti = False
    duzeltme_sayisi = 0
    # Düzeltme kapalıyken ikinci bir satır listesi tutmaya gerek yok (büyük CSV).
    yeni_satirlar = [baslik] if duzelt else []

    for no, satir in enumerate(satirlar[1:], start=2):
        satir = list(satir)
        kaynak = satir[kaynak_i] if kaynak_i < len(satir) else ""
        tum_kaynaklar = [satir[i] if i < len(satir) else "" for i in kaynak_indeksleri]
        anahtar = satir[0] if satir else str(no)
        if satir and len(satir) != len(baslik):
            proje.sayaclar["sutun"] += 1
            proje.atlanan.append(f"{yol.name}: kayıt {no} sütun sayısı farklı")
        if hedef_i >= len(satir):
            if duzelt:
                yeni_satirlar.append(satir)
            continue
        hedef = satir[hedef_i]
        proje.satir += 1
        if kaynak.strip() and kapsam_disi_bos_hedef_mi(proje.proje, baslik, satir, hedef):
            proje.sayaclar["kapsam_disi"] += 1
            if duzelt:
                yeni_satirlar.append(satir)
            continue
        for kategori in satir_denetle(tum_kaynaklar, hedef):
            proje.sayaclar[kategori] += 1
            if len(proje.ornekler[kategori]) < ornek_siniri:
                proje.ornekler[kategori].append(Ornek(
                    dosya=str(yol.relative_to(proje_koku)),
                    anahtar=normalize(anahtar)[:60],
                    kaynak=normalize(kaynak)[:160],
                    hedef=normalize(hedef)[:160],
                    kategori=kategori,
                    hedef_sutun=hedef_adi,
                ))
        if duzelt and MOJIBAKE_RE.search(hedef):
            onarilmis = mojibake_duzelt(hedef)
            if onarilmis is not None:
                satir[hedef_i] = onarilmis
                duzeltme_sayisi += 1
                degisti = True
        if duzelt:
            yeni_satirlar.append(satir)

    if degisti:
        # Yalnızca yeniden yazım orijinali birebir üretiyorsa dosyaya dokun.
        tampon = io.StringIO(newline="")
        yazici = csv.writer(tampon, delimiter=ayirici, lineterminator="\r\n" if "\r\n" in metin else "\n")
        for satir in satirlar:
            yazici.writerow(satir)
        if tampon.getvalue().encode(kodlama) == raw:
            tampon = io.StringIO(newline="")
            yazici = csv.writer(tampon, delimiter=ayirici, lineterminator="\r\n" if "\r\n" in metin else "\n")
            for satir in yeni_satirlar:
                yazici.writerow(satir)
            yol.write_bytes(tampon.getvalue().encode(kodlama))
            proje.duzeltilen += duzeltme_sayisi
        else:
            proje.atlanan.append(f"{yol.name}: biçim birebir korunamadı, otomatik düzeltme atlandı")


# --- Rapor -----------------------------------------------------------------

def sayi(deger: int) -> str:
    """Sayıyı Türkçe binlik ayırıcıyla biçimle (1.234)."""
    return f"{deger:,}".replace(",", ".")


def markdown_uret(sonuclar: list[ProjeSonucu], toplam: Counter, tarih: str) -> str:
    satirlar = [
        f"# Çeviri Kalite Taraması — {tarih}",
        "",
        "Bu belge `araclar/kalite_tarama.py` tarafından otomatik üretilmiştir. "
        "Listelenen kayıtlar aday bulgudur, doğrulanmış hata değildir: "
        "isim, marka ve bilinçli bırakılmış aynı metinler `ayni` kategorisinde "
        "normaldir; `token` farkı çoğu zaman renk etiketi konumundan kaynaklanır.",
        "",
        "## Özet",
        "",
        "| Kategori | Kayıt |",
        "|---|---:|",
    ]
    etiketler = {
        "eksik": "Eksik hedef (kaynak dolu)",
        "ayni": "Kaynakla aynı",
        "japonca": "Japonca kalıntı",
        "mojibake": "Bozuk kodlama",
        "token": "Yer tutucu farkı",
        "degisken": "Kontrol karakteri / U+FFFD",
        "kapsam_disi": "Bilerek korunan kaynak dili",
        "harf": "Olası harf kaybı (?)", "bitisik": "Değişkene bitişik sözcük",
        "gorunmez": "Ek görünmez karakter", "sutun": "Hücre sayısı farklı",
        "mesafe": "Mil değeri farklı",
    }
    for kategori in KATEGORILER:
        satirlar.append(f"| {etiketler[kategori]} | {sayi(toplam[kategori])} |")

    satirlar += [
        "",
        "## Proje bazında",
        "",
        "| Proje | Dosya | Satır | " + " | ".join(etiketler[k].split(" (")[0] for k in KATEGORILER) + " |",
        "|---|---:|---:|" + "---:|" * len(KATEGORILER),
    ]
    for sonuc in sorted(sonuclar, key=lambda s: -sum(s.sayaclar.values())):
        if not sonuc.dosya:
            continue
        degerler = [
            sayi(sonuc.sayaclar[k]) if sonuc.sayaclar[k] else "–"
            for k in KATEGORILER
        ]
        satirlar.append(
            f"| {sonuc.proje} | {sonuc.dosya} | {sayi(sonuc.satir)} | "
            + " | ".join(degerler) + " |"
        )

    satirlar += ["", "## Örnek bulgular", ""]
    for sonuc in sorted(sonuclar, key=lambda s: -(s.sayaclar["eksik"] + s.sayaclar["mojibake"] + s.sayaclar["japonca"] + s.sayaclar["token"])):
        ilginç = {k: v for k, v in sonuc.ornekler.items() if k != "ayni" and v}
        if not ilginç:
            continue
        satirlar.append(f"### {sonuc.proje}")
        satirlar.append("")
        for kategori, ornekler in ilginç.items():
            satirlar.append(f"**{etiketler[kategori]}**")
            satirlar.append("")
            for o in ornekler[:3]:
                satirlar.append(f"- `{o.dosya}` / `{o.anahtar}`")
                satirlar.append(f"  - Kaynak: {o.kaynak[:120]}")
                satirlar.append(f"  - Hedef: {o.hedef[:120]}")
            satirlar.append("")

    atlananlar = [(s.proje, a) for s in sonuclar for a in s.atlanan]
    if atlananlar:
        satirlar += ["## Atlanan dosyalar", ""]
        for proje, not_ in atlananlar[:60]:
            satirlar.append(f"- {proje}: {not_}")
        if len(atlananlar) > 60:
            satirlar.append(f"- … ve {len(atlananlar) - 60} kayıt daha")
        satirlar.append("")

    return "\n".join(satirlar) + "\n"


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description="Wii-Türkçe-Yamalar çeviri kalite taraması")
    ayristirici.add_argument("--kok", type=Path, default=Path(__file__).resolve().parent.parent,
                            help="Depo kökü (varsayılan: betiğin iki üstü)")
    ayristirici.add_argument("--proje", help="Yalnızca adı bu metni içeren projeyi tara")
    ayristirici.add_argument("--json", type=Path, help="JSON rapor çıktı yolu")
    ayristirici.add_argument("--md", type=Path, help="Markdown rapor çıktı yolu")
    ayristirici.add_argument("--ornek-siniri", type=int, default=5, help="Kategori başına örnek sayısı")
    ayristirici.add_argument("--fix-mojibake", action="store_true",
                            help="Güvenli olan dosyalarda mojibake düzeltmesi uygula")
    secenekler = ayristirici.parse_args(argv)

    kok: Path = secenekler.kok
    if not kok.is_dir():
        print(f"Kök klasör bulunamadı: {kok}", file=sys.stderr)
        return 2

    eski_csv_siniri = csv_alan_siniri_ayarla()
    sonuclar: list[ProjeSonucu] = []
    for proje_yolu in projeleri_bul(kok):
        if secenekler.proje and secenekler.proje.lower() not in proje_yolu.name.lower():
            continue
        sonuc = ProjeSonucu(proje=proje_yolu.name)
        klasor = proje_yolu / "ceviri"
        if not klasor.is_dir():
            continue
        for yol in sorted(klasor.rglob("*")):
            if not yol.is_file() or yol.suffix.lower() not in {".csv", ".tsv"}:
                continue
            if any(parca in ATLANAN_KLASORLER for parca in yol.relative_to(kok).parts):
                continue
            try:
                dosyayi_tara(yol, proje_yolu, sonuc, secenekler.ornek_siniri, secenekler.fix_mojibake)
            except (OSError, UnicodeError) as hata:
                sonuc.atlanan.append(f"{yol.name}: {hata}")
        sonuclar.append(sonuc)
    csv.field_size_limit(eski_csv_siniri)

    if secenekler.proje and not sonuclar:
        print(f"Uyarı: '{secenekler.proje}' ile eşleşen proje bulunamadı.", file=sys.stderr)

    toplam: Counter = Counter()
    for sonuc in sonuclar:
        toplam.update(sonuc.sayaclar)

    print(f"{len(sonuclar)} proje tarandı.")
    for kategori in KATEGORILER:
        print(f"  {kategori:<10} {toplam[kategori]:>8}")
    duzeltilen = sum(s.duzeltilen for s in sonuclar)
    if secenekler.fix_mojibake:
        print(f"  düzeltilen {duzeltilen:>8}")

    if secenekler.json:
        secenekler.json.parent.mkdir(parents=True, exist_ok=True)
        veri = {
            "toplam": {kategori: toplam[kategori] for kategori in KATEGORILER},
            "projeler": [
                {
                    "proje": s.proje,
                    "dosya": s.dosya,
                    "satir": s.satir,
                    "sayaclar": dict(s.sayaclar),
                    "duzeltilen": s.duzeltilen,
                    "atlanan": s.atlanan,
                    "ornekler": [
                        o.__dict__ for liste in s.ornekler.values() for o in liste
                    ],
                }
                for s in sonuclar
            ],
        }
        secenekler.json.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")

    if secenekler.md:
        from datetime import date
        metin = markdown_uret(sonuclar, toplam, date.today().isoformat())
        secenekler.md.parent.mkdir(parents=True, exist_ok=True)
        secenekler.md.write_text(metin, encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
