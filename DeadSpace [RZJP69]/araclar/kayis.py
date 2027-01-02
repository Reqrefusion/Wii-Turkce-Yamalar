"""Açılış güvenlik ekranları: i_wiistrap.edb içindeki 512x512 CMPR dokular (mip zinciriyle).

İngilizce ekranlar: bilek kayışı A/B ve iki Wii Zapper ekranı (her biri sol+sağ doku), iki Nunchuk ekranı (tek doku).
yama_uret çağırır. Tek başına: python kayis.py <Filelist.bin/000 klasörü> -> yalnız bu parçayı ve XML satırını yazar.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / 'araclar'))
import gorsel_metin as g  # noqa: E402
from kayis_ciz import ciz, _sablon, DUZ, MAVI  # noqa: E402

AD = 'RZJP69/files/Filelist.000.strap'
MIP = [max(8, 512 >> i) for i in range(10)]
BOY = sum(m * m // 2 for m in MIP)  # bir dokunun mip zinciriyle boyu
ARIAL = 'C:/Windows/Fonts/arial.ttf'
KALIN = 'C:/Windows/Fonts/arialbd.ttf'
KIRMIZI, KOYU = (215, 25, 32, 255), (70, 70, 72, 255)


def _kayis(tur):
    kutular = {'A': [(462, 238, 800, 290), (231, 374, 800, 456)],
               'B': [(484, 238, 806, 340), (231, 374, 800, 456)]}[tur]

    def ciz_(tuval, maske):
        for (_, *kalan), kutu in zip(_sablon(tur, True), kutular):
            ciz(tuval, 1.0, (kutu, *kalan))
            maske.paste(255, kutu)
    return ciz_


def _zapper(tuval, maske):
    for (x0, y0, x1, y1), yazi, satirlar in (
            ((236, 58, 409, 81), DUZ, [[('Wii Zapper Kullanımı', KOYU)]]),
            ((560, 163, 791, 213), DUZ, [[('Wii Kumandasını Wii Zapper\'a', KIRMIZI)],
                                         [('tam olarak yerleştirin.', KIRMIZI)]]),
            ((560, 255, 791, 332), DUZ, [[('Nunchuk kullanırken bilek', KOYU)],
                                         [('kayışını bağlantı', KOYU)],
                                         [('kancasından geçirin.', KOYU)]]),
            ((232, 390, 800, 444), KALIN, [[('Bilek kayışını takıp sıkın.', MAVI)],
                                           [('Wii Zapper\'ı ve Nunchuk\'ı sıkıca tutun, bırakmayın.', MAVI)]])):
        kutu = (x0, y0 + 8, x1, y1 + 8)
        ciz(tuval, 0.85, (kutu, yazi, satirlar))
        maske.paste(255, kutu)


def _nunchuk(ust):
    def ciz_(tuval, maske):
        x0, y0, x1, y1 = kutu = (60, ust, 452, ust + 90)
        px = tuval.load()
        for y in range(y0, y1):             # degrade zemin: iki uç arasında ara değer
            a, z = px[x0 - 1, y], px[x1, y]
            for x in range(x0, x1):
                o = (x - x0 + 1) / (x1 - x0 + 1)
                px[x, y] = tuple(round(p + (q - p) * o) for p, q in zip(a, z))
        yazi = ImageFont.truetype(ARIAL, 33)
        d = ImageDraw.Draw(tuval)
        for i, satir in enumerate(('Bu oyunu oynamak için', 'Nunchuk gereklidir.')):
            y = y0 + 22 + i * 45
            d.text((258, y + 2), satir, font=yazi, fill=(0, 20, 50, 255), anchor='mm')
            d.text((256, y), satir, font=yazi, fill=(255, 255, 255, 255), anchor='mm')
        maske.paste(255, kutu)
    return ciz_


# (doku konumları [soldan sağa], çizici)
EKRANLAR = (((0x2FE0,), _nunchuk(346)), ((0x83CA0,), _nunchuk(346)),
            ((0x2DB60, 0x586E0), _zapper), ((0x159620, 0x1841A0), _zapper),
            ((0xAE820, 0xD93A0), _kayis('A')), ((0x103F20, 0x12EAA0), _kayis('B')))
# parça sektör (2048) sınırlarına hizalanır: hizasız büyük parçada açılış ekranı beyaz kalıyordu
ILK = min(o for d, _ in EKRANLAR for o in d) // 2048 * 2048
SON = (max(o for d, _ in EKRANLAR for o in d) + BOY + 2047) // 2048 * 2048


def parca(liste: bytes, arsiv) -> tuple[int, bytes]:
    """(Filelist.000 içindeki konum, yeni baytlar). arsiv: Filelist.000 yolu."""
    from yama_uret import entries
    kayit = entries(liste)['x:/dspace/binary/_bin_wii/i_wiistrap.edb'][1]
    bas = kayit[5] + ILK
    with open(arsiv, 'rb') as f:
        f.seek(bas)
        veri = bytearray(f.read(SON - ILK))
    assert len(veri) == SON - ILK
    for konumlar, cizici in EKRANLAR:
        ofs = [o - ILK for o in konumlar]
        tuval = Image.new('RGBA', (512 * len(ofs), 512))
        for i, o in enumerate(ofs):
            tuval.paste(g.ac(bytes(veri[o:o + 131072]), 512, 512, 14, None).convert('RGBA'), (i * 512, 0))
        maske = Image.new('L', tuval.size)
        cizici(tuval, maske)
        for i, o in enumerate(ofs):
            kare = (i * 512, 0, i * 512 + 512, 512)
            im, m = tuval.crop(kare), maske.crop(kare)
            for boy in MIP[:7]:     # 4 pikselden küçük düzeylerde yazı zaten seçilmiyor
                uz = boy * boy // 2
                kucuk = im if boy == 512 else im.resize((boy, boy), Image.LANCZOS)
                km = m if boy == 512 else m.resize((boy, boy), Image.BOX).point(lambda v: 255 if v else 0)
                veri[o:o + uz] = g.kodla(kucuk, bytes(veri[o:o + uz]), 14, None, km)
                o += uz
    return bas, bytes(veri)


def yaz(liste: bytes, arsiv, cikti: Path) -> None:
    ofs, veri = parca(liste, arsiv)
    (cikti / AD).write_bytes(veri)
    xml = cikti / 'RZJP69.xml'
    metin = b''.join(s for s in xml.read_bytes().splitlines(True) if AD.encode() not in s)
    nl = b'\r\n' if b'\r\n' in metin else b'\n'
    satir = (f'    <file disc="/Filelist.000" external="{AD}" offset="{hex(ofs)}" '
             f'length="{hex(len(veri))}" resize="false" />').encode() + nl
    i = metin.rindex(b'\n', 0, metin.rindex(b'</patch>')) + 1
    xml.write_bytes(metin[:i] + satir + metin[i:])
    print('güvenlik ekranları', hex(ofs), len(veri))


if __name__ == '__main__':
    kaynak = Path(sys.argv[1])
    yaz((kaynak / 'Filelist.bin').read_bytes(), kaynak / 'Filelist.000', ROOT / 'yama/riivolution')
