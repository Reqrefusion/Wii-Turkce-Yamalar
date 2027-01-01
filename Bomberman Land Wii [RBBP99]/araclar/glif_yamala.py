"""Özel Bomberman CI4 atlas fontuna 6 Türkçe glif ekle.
Mevcut gliflerin piksel ve kayıtları ile kontrol kodu tablosunu değiştirmez.
"""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
import atlas_incele as atlas
import mesaj_arac as msg
def need(ok,text):
    if not ok:raise ValueError(text)
class Geometry:
    def __init__(self,cw,ch):self.cw=cw;self.ch=ch
def align(x,n=32):return (x+n-1)//n*n
def ensure_capacity(data, width,height,cw,ch,need_count):
    texs=list(atlas.tpl(data))
    need(texs and all(t[4] in (8,9) and t[4]==texs[0][4] and t[0]==texs[0][0] for t in texs),'Tek CI4 TPL gerekli')
    capacity=sum((t[2]//cw)*(t[3]//ch) for t in texs)
    if capacity>=need_count:return data
    off=texs[0][0];count=len(texs)
    need(struct.unpack_from('>II',data)==(count,off) and not any(data[8:off]),'Beklenmeyen font TPL sarmalayıcı')
    pages=[]
    for t in texs:
        o,k,w,h,f,p,raw,pal,ptype=t
        im,pp=struct.unpack_from('>II',data,off+12+k*8)
        ih=bytearray(data[off+im:off+im+36]);ph=bytearray(data[off+pp:off+pp+12])
        pages.append([ih,ph,raw,pal,h])
    # Son kısa sayfayı aynı nominal yüksekliğe büyüt; mevcut tile satırları aynıdır.
    last=pages[-1]
    if last[4]<height:
        tileh=8 if texs[0][4]==8 else 4
        oldbytes=((width+7)//8)*((last[4]+tileh-1)//tileh)*32
        newbytes=((width+7)//8)*((height+tileh-1)//tileh)*32
        need(len(last[2])==oldbytes and last[4]%tileh==0,'CI son satır hizası')
        last[2]+=b'\0'*(newbytes-oldbytes);last[4]=height;struct.pack_into('>H',last[0],0,height)
    per=(width//cw)*(height//ch)
    while len(pages)*per<need_count:
        ih,ph,raw,pal,h=pages[-1]
        pages.append([bytearray(ih),bytearray(ph),b'\0'*len(raw),pal,h])
    n=len(pages);header=bytearray(12+n*8)
    struct.pack_into('>III',header,0,0x0020af30,n,12)
    for j,(ih,ph,raw,pal,h) in enumerate(pages):
        phpos=len(header);header+=ph;ihpos=len(header);header+=ih
        struct.pack_into('>II',header,12+j*8,ihpos,phpos)
    header+=b'\0'*(align(len(header))-len(header))
    for j,(ih,ph,raw,pal,h) in enumerate(pages):
        ip,pp=struct.unpack_from('>II',header,12+j*8)
        struct.pack_into('>I',header,pp+8,len(header));header+=pal
        header+=b'\0'*(align(len(header))-len(header))
        struct.pack_into('>I',header,ip+8,len(header));header+=raw
        header+=b'\0'*(align(len(header))-len(header))
    prefix=bytearray(align(8+52*n));struct.pack_into('>II',prefix,0,n,len(prefix))
    result=bytes(prefix+header);new=list(atlas.tpl(result))
    need(len(new)==n,'Yeni TPL sayfa sayısı')
    for old,newp in zip(texs,new):
        need(old[2]==newp[2] and old[4]==newp[4] and old[7]==newp[7] and newp[6].startswith(old[6]),'Eski font dokusu korunmadı')
    return result
def add_glyphs(fontdata,texturedata,required='ğĞıİşŞ',used=None):
    mapping=msg.font(fontdata);need(mapping is not None,'Font haritası')
    n,width,height,cw,ch=struct.unpack_from('>5H',fontdata,4)
    glyphs={c:i for i,c in mapping.items()};required=[c for c in required if ord(c) not in glyphs]
    if not required:return fontdata,texturedata
    texturedata=ensure_capacity(texturedata,width,height,cw,ch,n+len(required))
    textures=list(atlas.tpl(texturedata))
    need(textures and all(t[4] in (8,9) and t[2]==width and t[3]<=height and t[8] in (0,1,2) for t in textures),'CI4 font atlas biçimi')
    columns=width//cw;per=columns*(height//ch);capacity=sum((t[2]//cw)*(t[3]//ch) for t in textures)
    free=list(range(n,capacity))
    # Yalnız İngilizce fontlarda, gerçekten hiçbir kaynak mesajda kullanılmayan
    # Japonca glifler gerektiğinde yeni Türkçe glif için kullanılabilir.
    need(used is not None or len(free)>=len(required),'Atlas glif yuvası yok; kullanılmayan glif bilgisi gerekli')
    if len(free)<len(required):
        donors=[i for i,c in mapping.items() if c>=0x3000 and i not in used]
        free+=donors[:len(required)-len(free)]
    need(len(free)>=len(required),'Atlas glif yuvası yok')
    alphas=[]
    for t in textures:
        fn={0:atlas.ia8,1:atlas.rgb565,2:atlas.rgb5a3}[t[8]]
        alphas.append([round(fn(int.from_bytes(t[7][j:j+2],'big'))[3]*15/255) for j in range(0,len(t[7]),2)])
    mutable=bytearray(texturedata)
    def loc(gid,x,y):
        page,r=divmod(gid,per);tex=textures[page];ix=(r%columns)*cw+x;iy=(r//columns)*ch+y
        need(ix<tex[2] and iy<tex[3],'Glif koordinat sınırı')
        if tex[4]==8:
            o=tex[5]+((iy//8)*(tex[2]//8)+ix//8)*32+(iy%8)*4+(ix%8)//2
            return o,ix%2,page
        o=tex[5]+((iy//4)*(tex[2]//8)+ix//8)*32+(iy%4)*8+ix%8
        return o,2,page
    def matrix(gid):
        return [[alphas[page][mutable[o] if lo==2 else ((mutable[o]&15) if lo else (mutable[o]>>4))] for x in range(cw) for o,lo,page in [loc(gid,x,y)]] for y in range(ch)]
    def put(gid,mat):
        for y in range(ch):
            for x in range(cw):
                o,lo,page=loc(gid,x,y);v=min(range(len(alphas[page])),key=lambda i:abs(alphas[page][i]-mat[y][x]))
                mutable[o]=v if lo==2 else ((mutable[o]&0xf0)|v if lo else (mutable[o]&15)|(v<<4))
    ge=Geometry(cw,ch)
    base={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}
    def get(c):return matrix(glyphs[ord(c)])
    i=get('i');top=next(y for y,r in enumerate(i) if any(r));bottom=top
    while bottom<ch and any(i[bottom]):bottom+=1
    dot=gfx.kirp(i[top:bottom],gfx.bbox(i[top:bottom]))
    c=get('c');cc=get('ç');bot=gfx.bbox(c)[3]+1
    ced=cc[bot:]
    if any(map(any,ced)):ced=gfx.kirp(ced,gfx.bbox(ced))
    else:ced=gfx.sentetik_cengel(ge)
    append=bytearray();head=bytearray(fontdata[:16+8*n]);retired=set()
    for offset,tr in enumerate(required):
        gid=free[offset];src=base[tr];mat=get(src)
        if gid>=n:need(not any(map(any,matrix(gid))),'Yeni glif yeri boş değil')
        else:retired.add(gid)
        if tr in 'ğĞ':
            bb=gfx.bbox(mat);mat=gfx.breve_ekle(mat,gfx.breve(max(5,round((bb[2]-bb[0]+1)*.5)),max(3,round(ch*.115))),ge)
        elif tr=='ı':mat=gfx.noktasiz(mat,ge)
        elif tr=='İ':mat=gfx.nokta_ekle(mat,dot,ge)
        else:mat=gfx.cengel_ekle(mat,ced,ge)
        need(any(map(any,mat)),'Boş Türkçe glif');put(gid,mat)
        old=16+8*glyphs[ord(src)]
        w,flags=struct.unpack_from('>HH',fontdata,old+4)
        record=struct.pack('>4H',gid,ord(tr),w,flags)
        if gid<n:head[16+8*gid:24+8*gid]=record
        else:append+=record
    new=bytearray(head+append+fontdata[16+8*n:])
    struct.pack_into('>H',new,4,n+len(append)//8)
    result=msg.font(new);need(result is not None and all(result[i]==c for i,c in mapping.items() if i not in retired) and all(ord(c) in result.values() for c in required),'Glif map doğrulama')
    return bytes(new),bytes(mutable)
