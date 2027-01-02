"""Build English-locale Turkish Riivolution overlays; never modify original image."""
from pathlib import Path
import hashlib,mmap,struct,xml.etree.ElementTree as ET
import native_abe as a
import motionplus as m
import red_home as home
import strap
from font_native import FONT_ENTRIES,patch_font,validate_font
OUT=a.ROOT/'yama/riivolution'
BASE=OUT/'RD2X41/files'
XML=OUT/'RD2X41.xml'
def make():
    with a.SOURCE.open('rb') as f:
        assert a.SOURCE.stat().st_size==a.SOURCE_SIZE and hashlib.file_digest(f,'sha256').hexdigest()==a.SOURCE_SHA
    payloads={}
    with a.SOURCE.open('rb') as h,mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as b:
        tr=a.load_tr(b);ui=a.load_ui(b)
        idx=sorted(set(a.EN)|set(a.UI)|set(FONT_ENTRIES))
        # Keep directory record table native layout; patch only size, absolute data offset, expanded size.
        directory=bytearray(b[a.DIRECTORY_START:a.DIRECTORY_END])
        tail_start=(len(b)//2048)*2048
        tail=bytearray(b[tail_start:])
        manifest=[]
        for i in idx:
            e=a.entry(b,i);original=a.decode(b,e);v=original
            if i in a.EN:v=a.patch_text(v,tr)
            if i in a.UI:v=a.patch_ui(v,i,ui)
            if i in FONT_ENTRIES:
                v=patch_font(i,v)
                validate_font(i,original,v)
            raw=a.encode(b[e.offset:e.offset+e.size],v)
            off=tail_start+len(tail)
            q=200*i+100
            struct.pack_into('<I',directory,q,len(raw))
            struct.pack_into('<I',directory,q+20,off)
            struct.pack_into('<I',directory,q+28,len(v))
            tail+=raw
            assert a.decode(raw,a.Entry(i,len(raw),e.id,0,e.flags,len(v)))==v
            manifest.append((i,hex(e.id),off,len(raw),len(v),hashlib.sha256(v).hexdigest()))
        payloads['abe_dir.bin']=bytes(directory)
        payloads['abe_tail.bin']=bytes(tail)
    # Embedded English MotionPlus text and adjacent native RFNT fonts.
    dolloc,dol=m.patch_bmg()
    payloads['motionplus_bmg.bin']=dol
    for name in m.FONT_NAMES:payloads[name]=m.patch_font(name)
    root=ET.Element('wiidisc',version='1',root='/riivolution')
    ET.SubElement(root,'id',game='RD2X',developer='41')
    sec=ET.SubElement(ET.SubElement(root,'options'),'section',name='Red Steel 2')
    opt=ET.SubElement(sec,'option',id='tr',name='Türkçe metin (English)',default='1')
    ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    patch=ET.SubElement(root,'patch',id='tr_patch')
    def file(path,name,offset=0,resize=False,whole=False):
        kwargs={'disc':path,'external':'RD2X41/files/'+name}
        if whole:kwargs.update(resize='true')
        else:kwargs.update(offset=hex(offset),length=hex(len(payloads[name])),resize='true' if resize else 'false')
        ET.SubElement(patch,'file',**kwargs)
    file('/RS2.bbf','abe_dir.bin',a.DIRECTORY_START)
    file('/RS2.bbf','abe_tail.bin',tail_start,True)
    file(m.DISC_DOL,'motionplus_bmg.bin',dolloc)
    for name in m.FONT_NAMES:file(m.DISC_FONT+name,name,whole=True)
    payloads.update(home.payloads())
    for name in sorted(k for k in payloads if k.startswith(home.PREFIX)):file('/'+name,name,whole=True)
    payloads.update(strap.payloads())
    for name in sorted(k for k in payloads if k.startswith(strap.PREFIX)):file('/'+name,name,whole=True)
    import ipucu_ekranlari  # İngilizce yükleme ipucu resimleri
    ipuclari=ipucu_ekranlari.payloads();payloads.update(ipuclari)
    for name in sorted(ipuclari):file('/'+name,name,whole=True)
    ET.indent(root,space='  ')
    xml=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    return payloads,xml,manifest
def main():
    payloads,xml,manifest=make()
    BASE.mkdir(parents=True,exist_ok=True)
    # Scope only exact generated names, no deletion.
    for name,data in payloads.items():
        f=BASE/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data);print(name,len(data),hashlib.sha256(data).hexdigest())
    XML.write_bytes(xml)
    print('XML',hashlib.sha256(xml).hexdigest())
    print('ABE native entries',len(manifest))
    for row in manifest:print(*row)
# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RD2X41")

if __name__=='__main__':
    import sys
    if '--system-only' in sys.argv:strap.system_only(OUT)
    elif '--home-only' in sys.argv:home.home_only(OUT)
    elif '--check' in sys.argv:
        payloads,xml,manifest=make()
        assert XML.read_bytes()==xml and {f.relative_to(BASE).as_posix() for f in BASE.rglob('*') if f.is_file()}==set(payloads)
        for name,data in payloads.items():assert (BASE/name).read_bytes()==data,name
        print('URETIM HATA 0',len(payloads),'payloads and XML byte-exact')
    else:main()
