"""H.A.W.X. 2 yükleme ekranlarındaki İngilizce yazılı resimleri Türkçeleştirir.

    python -X utf8 -B araclar/yukleme_ekranlari.py [--etiketler sayfa.png] [--onizleme klasör]

Kumanda şemalarının zemini, aynı ailenin beş dil kopyasının düşük yüzdeliğinden çıkarılır;
İngilizce kopyadaki yazı kutuları bu zeminle silinip Türkçesi yazılır. Yalnız değişen
CMPR blokları yeniden kodlanır. Kaynaklar diskten %TEMP% altına seçmeli çıkarılır.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

OYUN = Path(__file__).resolve().parents[1]
DEPO = OYUN.parent
sys.path.insert(0, str(DEPO / 'araclar'))
import gorsel_metin as g  # noqa: E402

ID = 'RTAE41'
IMAJ = Path(r'E:\wbfs') / OYUN.name / f'{ID}.wbfs'
KOK = 'data/textures/loading_screens'
KAYNAK = Path(os.environ['TEMP']) / 'opencode/wii/ks' / ID
YAZI_TIPI = r'C:\Windows\Fonts\bahnschrift.ttf'

# İngilizce etiket -> Türkçe; kutular kırpıntılarının kimliğiyle tanınır.
TR = {
    'BLAST': 'ALAN', 'STRIKE': 'SALDIRISI', 'ACCURATE STRIKE': 'NOKTA SALDIRISI', 'MULTI': 'ÇOKLU',
    'ROCKETS': 'ROKETLER', 'MISSILES': 'FÜZELER', 'GUN': 'TOP', 'BRAKE': 'FREN', 'ACCELERATE': 'HIZLAN',
    'SLOW DOWN': 'YAVAŞLA', 'SPEED UP': 'HIZLAN', 'DIVE': 'DALIŞ', 'SLIDE': 'KAYDIR', 'FLIGHT': 'UÇUŞ',
    'HACK': 'SIZMA', 'ZOOM': 'YAKINLAŞ', 'PAUSE': 'DURAKLAT', 'MENU': 'MENÜSÜ', 'AUTOPILOT ON': 'OTOPİLOT AÇIK',
    'TO CONTROL YOUR PLANE': 'UÇAĞI YÖNETMEK İÇİN', 'SWITCH AUTOPILOT OFF': 'OTOPİLOTU KAPATIN',
    'FIRE': 'ATEŞ', 'JOIN': 'KATIL', 'MOVE': 'HAREKET', 'SHIELD': 'KALKAN',
}
KIMLIK = {
    'MOVE': '70ad5c5531 812a348afd 873da09c6e d966a65e6f', 'SHIELD': 'bd85cb1a4b e2922a70e3 2e133a8746 067d2ef981',
    'FIRE': 'c7e72b3469 ae9ea5838d 3b43aba2b2', 'JOIN': '364241e5ce 2c863ead4a be2811944c 21fca95fde',
    'BLAST': 'a3d3175b0c 548ff59fcd',
    'STRIKE': '65aa79793f 77596d8568',
    'MULTI': '3c025c3d75 883a2c3502 653c6b26d0 44ad41148d 885a6c6f47 f2aee347dc',
    'ROCKETS': 'c8d7a31c2c f26df4d430 b413a83850 c38b7785f8',
    'MISSILES': '235dd4ee62 b31e4ace61 38e36faacc 0f7dbe6436 3f45936cbd 674a8c2816 35db9e7373 58d591dace 2861845334 95709a1ac6 20ccef554c 2ed8f4ea05 07e85deda1 dbfe721ad6 15237ad893 edea39df8a',
    'GUN': 'bad884d721 94fec1780b b2f318494e 59762d53f8',
    'ACCURATE STRIKE': '263bc84cd3 4c05ad9358',
    'SLOW DOWN': 'f103e7400d 48cb5467e4 a02b1dbd47 1aaaa22b2e',
    'BRAKE': '8bcbcc188a 8064a6710a c0b51b9d45 ea3c2de406 1c59fa2b91 7158421a22 0a8cccb2a5 5ce2b0de9a 0dbe7032c5',
    'HACK': 'dbc0c1b8f6 4e5a0f3fd6 91bdd0e372 f3a5dd297d 22892530d0 5a12cd72d9',
    'ZOOM': '0eefa3f6a6 2a811982dd 96ad5cd27b',
    'FLIGHT': 'acc6213c88 bd8b1099d6 745568d337 e207ff6bc8',
    'SLIDE': 'da6aaa3072 12f63af2a7',
    'PAUSE': '036da8b3f8 99e3594ab2 127882f241 87e43a383d 275d9b1a01 28179549cc 219d1cbe92 0fabf71064',
    'MENU': 'f41bf4eb6d 98efafb1ca b4ac556bfd 8696cf0f46 2d669ff3d1 99a0ce62d4 d84909670d d96daf659c',
    'AUTOPILOT ON': '7bca0a8fa7 4f277b7c58',
    'TO CONTROL YOUR PLANE': 'd66e98cea0 0883095a99',
    'SWITCH AUTOPILOT OFF': '181e0af8f6 334d997c5d',
    'ACCELERATE': '0f6f80290d bd0ce3b256 5eb1967317 8e2834cde2 52a8416253 e6299dbeec',
    'SPEED UP': '0e8a06c810 becc336679 684b0bf94e 26ac858130',
    'DIVE': 'cec13cbe40 3e14b36115 a8c00ea007',
}

ADI = {h: en for en, liste in KIMLIK.items() for h in liste.split()}


def kaynak_cikar() -> Path:
    hedef = KAYNAK / 'files' / KOK
    if not hedef.is_dir():
        subprocess.run([str(DEPO / 'araclar/wit/wit.exe'), 'extract', str(IMAJ), '--psel', 'data', '--pmode', 'none',
                        '-q', '-o', '--files', f'+/files/{KOK}', '--dest', str(KAYNAK)], check=True)
    return hedef


def baslik(d: bytes) -> tuple:
    tablo = struct.unpack_from('>I', d, 8)[0]
    ib = struct.unpack_from('>I', d, tablo)[0]
    h, w, bicim, veri = struct.unpack_from('>HHII', d, ib)
    assert bicim == 14, 'CMPR bekleniyordu'
    return w, h, veri


def ac(yol: Path) -> Image.Image:
    d = yol.read_bytes()
    w, h, veri = baslik(d)
    return g.ac(d[veri:], w, h, 14, None).convert('RGB')


def zemin(klasor: Path, aile: str, genis: str) -> np.ndarray:
    dosyalar = sorted(p for p in klasor.glob('controls/*.tpl')
                      if re.fullmatch(rf'{aile}_[efgis]\d*{genis}', p.stem))
    assert len(dosyalar) >= 5, (aile, genis)
    yigin = np.stack([np.asarray(ac(p)) for p in dosyalar])
    return np.percentile(yigin, 12, axis=0).astype(np.uint8)


def _uzunlari_sil(m: np.ndarray) -> np.ndarray:
    """Açıklama çizgilerini (uzun yatay/dikey koşular) maskeden çıkarır."""
    yatay = ndimage.binary_opening(m, np.ones((1, 26)))
    dikey = ndimage.binary_opening(m, np.ones((22, 1)))
    yatay = ndimage.binary_dilation(yatay, np.ones((3, 1)))
    return m & ~yatay & ~dikey


def kutular(im: Image.Image, plaka: np.ndarray) -> list:
    a = np.asarray(im).astype(int)
    fark = (a - plaka.astype(int)).sum(axis=2) > 105
    m = _uzunlari_sil(fark)
    genis = ndimage.binary_dilation(m, np.ones((1, 17)))
    etiket, n = ndimage.label(genis)
    sonuc = []
    for i, dilim in enumerate(ndimage.find_objects(etiket), 1):
        ys, xs = np.nonzero(m[dilim] & (etiket[dilim] == i))
        if not len(ys):
            continue
        x0, x1 = dilim[1].start + xs.min(), dilim[1].start + xs.max() + 1
        y0, y1 = dilim[0].start + ys.min(), dilim[0].start + ys.max() + 1
        if 9 <= y1 - y0 <= 19 and x1 - x0 >= 18:
            sonuc.append((int(x0), int(y0), int(x1), int(y1)))
    return sorted(sonuc, key=lambda k: (k[1], k[0]))


def kimlik(im: Image.Image, plaka: np.ndarray, k: tuple) -> str:
    x0, y0, x1, y1 = k
    fark = (np.asarray(im)[y0:y1, x0:x1].astype(int) - plaka[y0:y1, x0:x1].astype(int)).sum(axis=2) > 150
    kucuk = Image.fromarray((fark * 255).astype(np.uint8)).resize((max(1, (x1 - x0) // 4), 4), Image.Resampling.BOX)
    return hashlib.sha1(bytes(1 if v > 100 else 0 for v in kucuk.tobytes())).hexdigest()[:10]


def semalar(klasor: Path):
    """(dosya, görüntü, zemin, kutular) üretir: tüm İngilizce kumanda şemaları."""
    plakalar: dict = {}
    for p in sorted(klasor.glob('controls/*.tpl')):
        es = re.fullmatch(r'(c|cm|cp)_e(\d+)(_w)?', p.stem)
        if not es:
            continue
        anahtar = es[1], es[3] or ''
        if anahtar not in plakalar:
            plakalar[anahtar] = zemin(klasor, *anahtar)
        im = ac(p)
        yield p, im, plakalar[anahtar], kutular(im, plakalar[anahtar])


def yazi(metin: str, boy: int, aralik: float, olcek_x: float) -> tuple:
    """Büyük harf yüksekliği `boy` piksel olan yazı maskesi ve taban çizgisinin maske içi y'si."""
    K = 4
    f = ImageFont.truetype(YAZI_TIPI, 100)
    h = f.getbbox('H', anchor='ls')
    f = ImageFont.truetype(YAZI_TIPI, round(100 * boy * K / -h[1]))
    iz = aralik * boy * K
    gen = int(sum(f.getlength(c) + iz for c in metin)) + 8 * K
    m = Image.new('L', (gen, boy * K * 2), 0)
    c = ImageDraw.Draw(m)
    x = 2 * K
    taban = boy * K * 3 // 2
    for ch in metin:
        c.text((x, taban), ch, font=f, fill=255, anchor='ls')
        x += f.getlength(ch) + iz
    m = m.crop((2 * K, 0, int(x - iz) + 2, m.height))
    return (m.resize((max(1, round(m.width * olcek_x / K)), m.height // K), Image.Resampling.LANCZOS), taban // K)


def sigdir(metin: str, boy: int, sinir: int) -> tuple:
    for aralik in (0.22, 0.17, 0.12, 0.08):
        m, t = yazi(metin, boy, aralik, 1.0)
        if m.width <= sinir:
            return m, t
    return yazi(metin, boy, 0.08, sinir / m.width)


def bos_alan(plaka: np.ndarray, k: tuple, yon: int) -> int:
    """Kutudan `yon` tarafına, kumanda çizimine (parlak/sarı pikseller) kadar olan boşluk."""
    x0, y0, x1, y1 = k
    x = x1 if yon > 0 else x0 - 1
    n = 0
    while 12 <= x < plaka.shape[1] - 12:
        sutun = plaka[y0:y1, x].astype(int)
        if ((sutun.sum(axis=1) > 450) | (sutun[:, 0] - sutun[:, 2] > 60)).any():
            break
        x += yon
        n += 1
    return n


def sil(im: Image.Image, k: tuple) -> None:
    """Yazı kutusunu, üstündeki ve altındaki zemin satırları arasında sütun sütun geçişle doldurur."""
    x0, y0, x1, y1 = k
    a = np.asarray(im).astype(float)
    # En koyu örnek zemindir: açıklama çizgisi ve komşu yazı zeminden açıktır.
    ust = a[y0 - 4:y0, x0:x1].min(axis=0)
    alt = a[y1:y1 + 3, x0:x1].min(axis=0)
    oran = np.linspace(0, 1, y1 - y0)[:, None, None]
    im.paste(Image.fromarray((ust * (1 - oran) + alt * oran).round().astype(np.uint8)), (x0, y0))


def etiket_yaz(im: Image.Image, plaka: np.ndarray, kutu_listesi: list, hep_saga: bool = False) -> int:
    ozgun = np.asarray(im).astype(int).copy()
    isler = []
    for k in kutu_listesi:
        en = ADI.get(kimlik(im, plaka, k))
        # Kumanda çizimine denk gelen kutular (beyaz alan) etiket değildir.
        x0, y0, x1, y1 = k
        if en and (ozgun[y0:y1, x0:x1].min(axis=2) > 235).mean() < 0.3:
            isler.append((k, en))
    for (x0, y0, x1, y1), en in isler:
        kirp = ozgun[y0:y1, x0:x1].reshape(-1, 3)
        fark = (kirp - plaka[y0:y1, x0:x1].reshape(-1, 3)).sum(axis=1)
        renk = tuple(int(v) for v in np.median(kirp[fark >= np.percentile(fark, 93)], axis=0))
        sil(im, (x0 - 2, y0 - 2, x1 + 2, y1 + 1))
        sag_yasli = hep_saga or x0 > 340
        pay = bos_alan(plaka, (x0, y0, x1, y1), -1 if sag_yasli else 1)
        sinir = (x1 - x0) + max(0, pay - 5)
        m, taban = sigdir(TR[en], y1 - y0, sinir)
        x = x1 - m.width if sag_yasli else x0
        im.paste(Image.new('RGB', m.size, renk), (x, y1 - taban), m)
    return len(isler)


def kaydet(p: Path, im: Image.Image, hedef: Path) -> None:
    """Yalnız değişen 4×4 blokları yeniden kodlar."""
    d = p.read_bytes()
    w, h, veri = baslik(d)
    eski = ac(p)
    degisen = Image.fromarray(((np.asarray(im).astype(int) != np.asarray(eski).astype(int)).any(axis=2) * 255).astype(np.uint8))
    boy = (w + 7) // 8 * ((h + 7) // 8) * 32
    govde = g.kodla(im.convert('RGBA'), d[veri:veri + boy], 14, None, degisen)
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(d[:veri] + govde + d[veri + boy:])


def uyari_yaz(im: Image.Image) -> None:
    """info_e: beyaz zemindeki Nunchuk uyarı satırı."""
    a = np.asarray(im).astype(int)
    koyu = (a[:105].sum(axis=2) < 500)
    ys, xs = np.nonzero(koyu)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    assert 8 <= y1 - y0 <= 24, (x0, y0, x1, y1)
    zemin_rengi = tuple(int(v) for v in np.median(a[y0 - 6:y0 - 2, x0:x1].reshape(-1, 3), axis=0))
    ImageDraw.Draw(im).rectangle((x0 - 3, y0 - 3, x1 + 2, y1 + 2), fill=zemin_rengi)
    m, taban = sigdir('OYNAMAK İÇİN BİR NUNCHUK VE BİR Wii REMOTE GEREKİR', int(y1 - y0), im.width - 60)
    im.paste(Image.new('RGB', m.size, (45, 45, 55)), ((im.width - m.width) // 2, int(y1) - taban), m)


def xml_ekle(adlar: list) -> None:
    xml = OYUN / 'yama/riivolution' / f'{ID}.xml'
    veri = xml.read_bytes()
    nl = b'\r\n' if b'\r\n' in veri else b'\n'
    satirlar = [f'<file disc="/{KOK}/{ad}" external="{ID}/files/{KOK}/{ad}" />'.encode() for ad in adlar]
    bas = veri.index(b'<patch id="tr_patch"')
    i = veri.rindex(b'\n', 0, veri.index(b'</patch>', bas)) + 1
    ek = b''.join(b'    ' + x + nl for x in satirlar if x not in veri)
    xml.write_bytes(veri[:i] + ek + veri[i:])


def uret(onizleme: str | None = None) -> None:
    klasor = kaynak_cikar()
    cikti = OYUN / 'yama/riivolution' / ID / 'files' / KOK
    adlar: list = []
    kullanilan: set = set()

    def yaz(p: Path, im: Image.Image) -> None:
        ad = p.relative_to(klasor).as_posix()
        kaydet(p, im, cikti / ad)
        adlar.append(ad)
        if onizleme:
            ac(cikti / ad).save(Path(onizleme) / (p.stem + '.png'))

    for p, im, plaka, ks in semalar(klasor):
        kullanilan.update(ADI.get(kimlik(im, plaka, k)) for k in ks)
        if etiket_yaz(im, plaka, ks):
            yaz(p, im)
    for genis in ('', '_w'):
        plaka = np.percentile(np.stack([np.asarray(ac(klasor / f'controls/controller_topmode_{d}{genis}.tpl'))
                                        for d in 'efgis']), 12, axis=0).astype(np.uint8)
        p = klasor / f'controls/controller_topmode_e{genis}.tpl'
        im = ac(p)
        assert etiket_yaz(im, plaka, kutular(im, plaka), True) == 10, 'üstten görünüm etiketleri eksik'
        yaz(p, im)
        p = klasor / f'info_e{genis}.tpl'
        im = ac(p)
        uyari_yaz(im)
        yaz(p, im)
    eksik = set(TR) - kullanilan - {'FIRE', 'JOIN', 'MOVE', 'SHIELD'}
    assert not eksik, eksik
    xml_ekle(adlar)
    print(len(adlar), 'yükleme ekranı yazıldı')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--etiketler', help='benzersiz etiket kırpıntılarını bu resme yazar')
    ap.add_argument('--onizleme', help='üretilen ekranların PNG kopyaları')
    a = ap.parse_args()
    klasor = kaynak_cikar()
    if a.etiketler:
        gorulen: dict = {}
        for p, im, plaka, ks in semalar(klasor):
            for k in ks:
                gorulen.setdefault(kimlik(im, plaka, k), [im.crop(k), 0, p.stem, k])[1] += 1
        sayfa = Image.new('RGB', (4 * 420, (len(gorulen) + 3) // 4 * 24), 'black')
        for n, (h, (kirp, adet, ad, k)) in enumerate(sorted(gorulen.items(), key=lambda t: t[1][3][1])):
            x, y = n % 4 * 420, n // 4 * 24
            sayfa.paste(kirp, (x, y + 2))
            ImageDraw.Draw(sayfa).text((x + 250, y + 4), f'{h} x{adet} {ad}', fill='yellow')
        sayfa.save(a.etiketler)
        print(len(gorulen), 'benzersiz kutu')
    else:
        uret(a.onizleme)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
