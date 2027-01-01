import zlib,struct
def bind_font(b):
    # Türkçe glifleri koruyup İngilizce arayüzün istediği kaynak adlarına bağla.
    assert b[61:77].endswith(b'font_tu') or b'font_tu' in b[:96]
    a=bytearray(zlib.decompress(b[96:]).replace(b'font_tu',b'font_en'))
    pos=a.index(b'Nazhdak')
    a=a.replace(b'\x08Nazhdak',b'\x12Sweater School Xb')
    struct.pack_into('<I',a,4,len(a))
    j=a.index(b'\xff\x12')
    struct.pack_into('<I',a,j+2,struct.unpack_from('<I',a,j+2)[0]+10)
    z=zlib.compress(a,9)
    h=bytearray(b[:96].replace(b'font_tu',b'font_en'))
    struct.pack_into('>III',h,36,len(a),len(z),(len(z)+31)&~31)
    return bytes(h)+z+bytes(-len(z)%32)
