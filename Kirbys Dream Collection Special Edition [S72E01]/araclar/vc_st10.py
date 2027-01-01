"""S72E01 native Game Boy VC ST10 error messages. No ROM or executable writes."""
from pathlib import Path
import csv,struct,subprocess
GAME=Path(__file__).resolve().parent.parent
REPO=GAME.parent
ID6='S72E01'
WBFS=Path(r'E:\wbfs\Kirbys Dream Collection Special Edition [S72E01]\S72E01.wbfs')
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/S72E01/vc_text_audit'
CSV=GAME/'ceviri/vc_errors/st10.csv'
GAMES=('GB_kby1','GB_kby2')
NAME='Errors_WTRL_Err_us_en.bin'
FALLBACK=str.maketrans('ğĞİşŞ','gGIsS')
def rel(game):return Path('files/vc')/game/NAME

def source_files():
    if not all((SOURCE/rel(g)).is_file() for g in GAMES):
        SOURCE.mkdir(parents=True,exist_ok=True)
        cmd=[str(REPO/'araclar/wit/wit.exe'),'extract',str(WBFS),'--dest',str(SOURCE),'--overwrite']
        for g in GAMES:cmd+=['--files','+/'+rel(g).as_posix()]
        subprocess.run(cmd,check=True)
    return {g:(SOURCE/rel(g)).read_bytes()for g in GAMES}

def parse(raw):
    assert raw[:4]==b'ST10' and raw[10:25]==b'Unicode (UTF-8)' and raw[28:30]==b'us'
    count=struct.unpack_from('>H',raw,8)[0];assert count==6
    pos=32+16*count;records=[]
    for i in range(count):
        key,off,off2,size,size2=struct.unpack_from('>IIIHH',raw,32+16*i)
        assert off==off2==pos and size==size2 and off%4==0
        end=off+size;assert raw[end:end+1]==b'\0';aligned=(end+1+3)//4*4
        assert raw[end+1:aligned]==b'\xbb'*(aligned-end-1)
        text=raw[off:end].decode('utf-8');assert '\0' not in text
        records.append((key,text));pos=aligned
    assert pos==len(raw) and len({k for k,t in records})==count
    return raw[:32],records

def pack(raw,rows):
    header,original=parse(raw);assert len(rows)==len(original)
    table=bytearray();payload=bytearray();start=32+16*len(rows)
    for (key,en),r in zip(original,rows):
        assert f'{key:08X}'==r['ID'] and r['EN']==en and r['TR'].translate(FALLBACK)==r['RENDER_TR']
        text=r['RENDER_TR'];assert text.count('\n')==en.count('\n') and all(len(line)<=40 for line in text.split('\n'))
        data=text.encode('utf-8');off=start+len(payload);assert len(data)<65536
        table+=struct.pack('>IIIHH',key,off,off,len(data),len(data));payload+=data+b'\0';payload+=b'\xbb'*(-len(payload)%4)
    result=header+table+payload
    assert parse(result)==(header,[(key,r['RENDER_TR']) for (key,en),r in zip(original,rows)])
    return bytes(result)

def prepare():
    with CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==12 and set(r['game'] for r in rows)==set(GAMES)
    return {rel(g):pack(raw,[r for r in rows if r['game']==g]) for g,raw in source_files().items()}

def uret(yama_root):
    prepared=prepare();target=Path(yama_root)/'riivolution'/ID6
    for path,raw in prepared.items():
        dst=target/path;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw)
    print(f'ST10: {len(prepared)} VC hata dosyası, 12 metin üretildi')
    return len(prepared)
