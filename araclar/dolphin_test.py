#!/usr/bin/env python3
"""Riivolution yamasını Dolphin'de açar, 4 saniyede bir pencere görüntüsü alır, logu tarar.

    python -X utf8 araclar/dolphin_test.py <saniye> <etiket> <ID6> [<ID6> ...]

Yalnız Windows (pywin32 + Pillow). Ayrıntılar: araclar/README.md, "dolphin_test.py".
"""
from pathlib import Path
import subprocess, sys, tempfile, time, json, shutil, os, re, threading
import xml.etree.ElementTree as ET
import win32gui, win32process, win32con, win32ui, ctypes
from PIL import Image

BASE = Path(tempfile.gettempdir()) / 'opencode' / 'wii' / 'dt'
DOL = Path(os.environ.get('DOL_EXE', BASE.parent / 'dolphin' / 'Dolphin-x64' / 'Dolphin.exe'))
REPO = Path(__file__).resolve().parents[1]
WBFS = Path(os.environ.get('WII_WBFS', 'E:/wbfs'))

DOLPHIN_INI = '''[Core]
EnableCheats = True
GFXBackend = Vulkan
EmulationSpeed = 0.0
CPUThread = True
EnableSaveStates = False
[Interface]
ConfirmStop = False
UsePanicHandlers = False
[Movie]
DumpFrames = False
DumpFramesSilent = True
[DSP]
Muted = True
Backend = No Audio Output
DSPThread = True
[Input]
BackgroundInput = True
[Analytics]
PermissionAsked = True
Enabled = False
[Display]
RenderToMain = False
RenderWindowWidth = 640
RenderWindowHeight = 480
'''

LOGGER_INI = '''[Options]
WriteToFile = True
Verbosity = 4
[Logs]
BOOT = True
CORE = True
DISCIO = True
DVDINTERFACE = True
MASTER_LOG = True
IOS_WIIMOTE = True
IOS = True
PAD = True
'''

WIIMOTE_INI = '''[Wiimote1]
Source = 1
Extension = Nunchuk
Buttons/A = `timer(1.2) > 0.90`
'''

def find_game(gid):
    xml = None
    for p in REPO.glob('*/yama/riivolution/' + gid + '.xml'):
        xml = p
        break
    if xml is None:
        raise SystemExit('XML yok: ' + gid)
    wbfs = None
    for p in WBFS.glob('*/' + gid + '.wbfs'):
        wbfs = p
        break
    if wbfs is None:
        raise SystemExit('WBFS yok: ' + gid)
    return xml, wbfs

def options_for(xml):
    opts = []
    for s in ET.parse(xml).iter('section'):
        for o in s.findall('option'):
            choices = o.findall('choice')
            opts.append({'section-name': s.get('name'), 'option-name': o.get('name'), 'choice': 1 if choices else 0})
    return opts

def tus_betigi(plan, yol):
    """DOL_TUSLAR="12:A 15:Down 18:A 20:@0,-0.5" -> Felk Dolphin betiği (--script).

    saniye:tuş (A B One Two Plus Minus Home Up Down Left Right) 8 kare basılı kalır;
    saniye:@x,y o andan sonra kumanda imlecini (-1..1) orada tutar.
    """
    adimlar = []
    for parca in plan.split():
        sn, ne = parca.split(':', 1)
        deger = tuple(float(v) for v in ne[1:].split(',')) if ne.startswith('@') else ne
        adimlar.append((round(float(sn) * 60), deger))
    iz = (yol.parent / 'tus.log').as_posix()
    yol.write_text(f'''from dolphin import controller, event
def iz(*a):
    with open({iz!r}, 'a', encoding='utf-8') as f:
        print(*a, file=f)
iz('basladi')
ADIMLAR = {adimlar!r}
kare, imlec = 0, None
while True:
    await event.frameadvance()
    kare += 1
    for bas, ne in ADIMLAR:
        if isinstance(ne, tuple):
            if kare >= bas:
                imlec = ne
        elif bas <= kare < bas + 8:
            controller.set_wiimote_buttons(0, {{ne: True}})
    if imlec:
        controller.set_wiimote_pointer(0, *imlec)
''', 'utf8')


def shot(h, path):
    x, y, X, Y = win32gui.GetWindowRect(h)
    a, b = X - x, Y - y
    if a < 100 or b < 100:
        return False
    dc = win32gui.GetWindowDC(h)
    src = win32ui.CreateDCFromHandle(dc); tmp = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap(); bmp.CreateCompatibleBitmap(src, a, b); tmp.SelectObject(bmp)
    ctypes.windll.user32.PrintWindow(h, tmp.GetSafeHdc(), 2)
    im = Image.frombytes('RGB', (a, b), bmp.GetBitmapBits(True), 'raw', 'BGRX')
    im.thumbnail((640, 480)); im.save(path)
    win32gui.DeleteObject(bmp.GetHandle()); tmp.DeleteDC(); src.DeleteDC(); win32gui.ReleaseDC(h, dc)
    return True

def arka_planda_tut(p):
    """Dolphin pencerelerini ekran dışına alır ve odağı kullanıcının penceresine geri verir.

    PrintWindow ekran dışındaki pencerenin de görüntüsünü alır. Pencereyi görmek için DOL_GORUNUR=1.
    """
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32

    def pid(h):
        return win32process.GetWindowThreadProcessId(h)[1] if h else 0

    onceki = [win32gui.GetForegroundWindow()]
    disarisi = u32.GetSystemMetrics(76) + u32.GetSystemMetrics(78) + 100  # sanal ekranın sağı

    def tasi(h, _):
        if pid(h) == p.pid and win32gui.IsWindowVisible(h) and win32gui.GetWindowRect(h)[0] < disarisi:
            win32gui.SetWindowPos(h, win32con.HWND_BOTTOM, disarisi, 0, 0, 0,
                                  win32con.SWP_NOSIZE | win32con.SWP_NOACTIVATE)

    def izle():
        while p.poll() is None:
            try:
                win32gui.EnumWindows(tasi, None)
                on = win32gui.GetForegroundWindow()
                if pid(on) != p.pid:
                    onceki[0] = on or onceki[0]
                elif onceki[0] and win32gui.IsWindow(onceki[0]):
                    biz, onlar = k32.GetCurrentThreadId(), win32process.GetWindowThreadProcessId(on)[0]
                    u32.AttachThreadInput(biz, onlar, True)
                    try:
                        u32.SetForegroundWindow(onceki[0])
                    finally:
                        u32.AttachThreadInput(biz, onlar, False)
            except Exception:
                pass  # pencere o anda kapanmış olabilir
            time.sleep(0.02)

    threading.Thread(target=izle, daemon=True).start()


def run(gid, tag, secs, extra=None):
    xml, wbfs = find_game(gid)
    root = BASE / (gid + '_' + tag)
    if root.exists():
        shutil.rmtree(root, ignore_errors=True)
    u = root / 'user'; c = u / 'Config'; c.mkdir(parents=True, exist_ok=True)
    (u / 'Logs').mkdir(parents=True, exist_ok=True)
    mode = 'patch'
    target = None
    if extra and extra.get('vanilla'):
        mode = 'vanilla'
    else:
        if extra and extra.get('xroot'):
            xr = Path(extra['xroot'])
            xxml = xr / 'riivolution' / (gid + '.xml')
            patch = {'xml': xxml.as_posix(), 'root': xr.as_posix(), 'options': options_for(xxml)}
        else:
            patch = {'xml': xml.as_posix(), 'root': xml.parent.parent.as_posix(), 'options': options_for(xml)}
        yamalar = [patch]
        if not (extra and extra.get('xroot')):  # *_sistem.xml gibi ek XML'ler de yüklenir
            yamalar += [{'xml': x.as_posix(), 'root': patch['root'], 'options': options_for(x)}
                        for x in sorted(xml.parent.glob(gid + '_*.xml'))]
        desc = {'type': 'dolphin-game-mod-descriptor', 'version': 1, 'base-file': wbfs.as_posix(), 'riivolution': {'patches': yamalar}}
        tf = root / 'test.json'
        tf.write_text(json.dumps(desc, ensure_ascii=False), 'utf8')
        target = tf
    (c / 'Dolphin.ini').write_text(DOLPHIN_INI.replace('EmulationSpeed = 0.0', 'EmulationSpeed = ' + os.environ.get('DOL_SPEED', '0.0')), 'utf8')
    (c / 'Logger.ini').write_text(LOGGER_INI, 'utf8')
    wiimote_ini = WIIMOTE_INI
    plan = os.environ.get('DOL_TUSLAR')  # betikli girdi: otomatik A basışı kapanır
    if plan or os.environ.get('DOL_NOINPUT') == '1':
        wiimote_ini = '[Wiimote1]\nSource = 1\nExtension = Nunchuk\n'
    if os.environ.get('DOL_WIIMOTE'):
        wiimote_ini = os.environ['DOL_WIIMOTE'].replace('\\n', '\n')
    (c / 'WiimoteNew.ini').write_text(wiimote_ini, 'utf8')
    dok = 'DumpTextures = True\nDumpBaseTextures = True\n' if os.environ.get('DOL_DOKU') == '1' else ''  # user/Dump/Textures
    (c / 'GFX.ini').write_text('[Settings]\nShowFPS = False\nShowSpeed = False\n' + dok, 'utf8')
    args = [str(DOL), '-b', '-u', str(u), '-e', str(target if target is not None else wbfs)]
    if plan:
        tus_betigi(plan, root / 'tuslar.py')
        args += ['--script', str(root / 'tuslar.py')]
    p = subprocess.Popen(args, cwd=str(DOL.parent), startupinfo=subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=4))
    if os.environ.get('DOL_GORUNUR') != '1':
        arka_planda_tut(p)
    def windows():
        a = []
        def cb(h, _):
            if win32process.GetWindowThreadProcessId(h)[1] == p.pid and win32gui.GetWindowText(h):
                a.append((h, win32gui.GetWindowText(h)))
        win32gui.EnumWindows(cb, None)
        return a
    n = max(1, secs // 4)
    last_sig = None
    for j in range(n):
        time.sleep(4)
        if p.poll() is not None:
            break
        for h, title in windows():
            if win32gui.IsWindowVisible(h):
                if win32gui.IsIconic(h):
                    win32gui.ShowWindow(h, win32con.SW_RESTORE)
                    time.sleep(0.3)
                path = root / ('%02d_%s.png' % (j, h))
                try:
                    ok = shot(h, path)
                except Exception as e:
                    print('shot hata', e, flush=True)
        titles = [t for h, t in windows() if win32gui.IsWindowVisible(h)]
        print(gid, tag, j, titles, flush=True)
        if os.environ.get('DOL_CLICK'):
            for _ in range(int(os.environ.get('DOL_CLICK', '1'))):
                time.sleep(1.0)
                for h, title in windows():
                    if win32gui.IsWindowVisible(h):
                        try:
                            x, y, X, Y = win32gui.GetWindowRect(h)
                            cx, cy = (x + X) // 2, (y + Y) // 2 + 15
                            child = win32gui.WindowFromPoint((cx, cy)) or h
                            pcx, pcy = win32gui.ScreenToClient(child, (cx, cy))
                            lp = (pcy << 16) | (pcx & 0xFFFF)
                            win32gui.PostMessage(child, win32con.WM_MOUSEMOVE, 0, lp)
                            time.sleep(0.05)
                            win32gui.PostMessage(child, win32con.WM_LBUTTONDOWN, win32con.MK_LBUTTON, lp)
                            time.sleep(0.12)
                            win32gui.PostMessage(child, win32con.WM_LBUTTONUP, 0, lp)
                        except Exception as e:
                            print('click hata', e, flush=True)
                        break
    for h, title in windows():
        if 'Dolphin' in title or gid in title or True:
            try:
                win32gui.PostMessage(h, win32con.WM_CLOSE, 0, 0)
            except Exception:
                pass
    try:
        p.wait(4)
    except subprocess.TimeoutExpired:
        p.terminate()
        try: p.wait(3)
        except Exception: pass
    log = u / 'Logs' / 'dolphin.log'
    txt = log.read_text('utf8', 'replace') if log.exists() else ''
    errs = []
    for line in txt.splitlines():
        if re.search(r'\b(Error|Panic|Invalid|Failed|Failure|abort|assert)\b', line, re.I) and 'FileMon' not in line:
            errs.append(line.strip())
    pngs = sorted(x.name for x in root.glob('*.png'))
    print('== %s %s done rc=%s pngs=%d logbytes=%d errlines=%d' % (gid, tag, p.returncode, len(pngs), len(txt), len(errs)), flush=True)
    for e in errs[:8]:
        print('   ERR', e[:200], flush=True)
    return root

if __name__ == '__main__':
    secs = int(sys.argv[1]); tag = sys.argv[2]; ids = sys.argv[3:]
    extra = {'vanilla': os.environ.get('DOL_VANILLA') == '1', 'xroot': os.environ.get('DOL_XROOT')}
    for gid in ids:
        run(gid, tag, secs, extra)
