"""Yerel İngilizce/Fransızca DIG arşivlerinde farklı TPL dokularını saptar.
PNG/CSV araştırma çıktıları yalnız calisma/ altına yazılır; oyuna yazmaz.
"""
from pathlib import Path
import argparse,struct,hashlib,csv,collections
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBBP99/digscan/DATA/files'
FORMATS={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),8:(8,8,32),9:(8,4,32),10:(4,4,32),14:(8,8,32)}
def sha(b):return hashlib.sha256(b).hexdigest()
def entries(p):
    d=p.read_bytes();out={}
    for i in range(struct.unpack_from('>I',d)[0]*128):
        a,s,c,z=struct.unpack_from('>4I',d,i*16)
        if not a:continue
        if a*2048+s*2048>len(d):raise ValueError('DIG grup sınırı')
        for j in range(c):
            t,l,o,z=struct.unpack_from('>4I',d,a*2048+j*16)
            if o+l>s*2048:raise ValueError('DIG girdi sınırı')
            out[i,j]=d[a*2048+o:a*2048+o+l]
    return out
def tpl(x):
    o=-1
    while True:
        o=x.find(bytes.fromhex('0020af30'),o+1)
        if o<0:break
        if o+12>len(x):continue
        n,tbl=struct.unpack_from('>II',x,o+4)
        if not (0<n<500 and tbl==12 and o+tbl+8*n<=len(x)):continue
        for k in range(n):
            im,pal=struct.unpack_from('>II',x,o+tbl+k*8)
            if o+im+12>len(x):continue
            h,w,f,off=struct.unpack_from('>HHII',x,o+im)
            if f not in FORMATS or not(0<w<=4096 and 0<h<=4096):continue
            tx,ty,sz=FORMATS[f];size=((w+tx-1)//tx)*((h+ty-1)//ty)*sz
            if o+off+size>len(x):continue
            data=x[o+off:o+off+size];palette=b'';ptype=0
            if f in (8,9,10):
                if not pal or o+pal+12>len(x):continue
                count,unpack,res,ptype,poff=struct.unpack_from('>HBBII',x,o+pal)
                if o+poff+count*2>len(x):continue
                palette=x[o+poff:o+poff+count*2]
            yield (o,k,w,h,f,o+off,data,palette,ptype)
def rgb565(x):return ((x>>11&31)*255//31,(x>>5&63)*255//63,(x&31)*255//31,255)
def rgb5a3(x):
    if x&0x8000:return ((x>>10&31)*255//31,(x>>5&31)*255//31,(x&31)*255//31,255)
    return ((x>>8&15)*17,(x>>4&15)*17,(x&15)*17,(x>>12&7)*255//7)
def ia8(x):return (x&255,x&255,x&255,x>>8)
def decode(t):
    o,k,w,h,f,off,data,palette,ptype=t
    out=Image.new('RGBA',(w,h));px=out.load();tx,ty,sz=FORMATS[f];pos=0
    pl=[]
    if palette:
        fn={0:ia8,1:rgb565,2:rgb5a3}.get(ptype)
        if not fn:raise ValueError('TPL palet biçimi')
        pl=[fn(int.from_bytes(palette[i:i+2],'big')) for i in range(0,len(palette),2)]
    for by in range(0,h,ty):
        for bx in range(0,w,tx):
            b=data[pos:pos+sz];pos+=sz
            if f==14:
                for sub in range(4):
                    d=b[sub*8:sub*8+8];u,v=struct.unpack_from('>HH',d);c0,c1=rgb565(u),rgb565(v)
                    if u>v:cc=[c0,c1,tuple((2*a+b)//3 for a,b in zip(c0,c1)),tuple((a+2*b)//3 for a,b in zip(c0,c1))]
                    else:cc=[c0,c1,tuple((a+b)//2 for a,b in zip(c0,c1)),(0,0,0,0)]
                    for yy in range(4):
                        for xx in range(4):
                            x=bx+sub%2*4+xx;y=by+sub//2*4+yy
                            if x<w and y<h:px[x,y]=cc[(d[4+yy]>>(6-2*xx))&3]
                continue
            for yy in range(ty):
                for xx in range(tx):
                    if bx+xx>=w or by+yy>=h:continue
                    i=yy*tx+xx
                    if f in (0,8):
                        v=b[i//2]&15 if i%2 else b[i//2]>>4
                        color=(v*17,)*3+(255,) if f==0 else pl[v]
                    elif f in (1,2,9):
                        v=b[i]
                        if f==1:color=(v,v,v,255)
                        elif f==2:color=((v&15)*17,)*3+((v>>4)*17,)
                        else:color=pl[v]
                    elif f==6:color=(b[2*i+1],b[32+2*i],b[33+2*i],b[2*i])
                    else:
                        v=int.from_bytes(b[2*i:2*i+2],'big')
                        color={3:ia8,4:rgb565,5:rgb5a3}.get(f,lambda x:pl[x&0x3fff])(v)
                    px[bx+xx,by+yy]=color
    return out
def identity(t):return sha(t[6]+t[7])
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=Path,default=SOURCE);ap.add_argument('--hedef',type=Path,default=ROOT/'calisma/atlas');a=ap.parse_args();a.hedef.mkdir(parents=True,exist_ok=True)
    allrows=[];seen=set()
    for index,(en,fr) in enumerate((('cddata.dig','cddata3.dig'),('cddata1.dig','cddata4.dig'),('cddata2.dig','cddata5.dig'))):
        aa,bb=entries(a.kaynak/en),entries(a.kaynak/fr);rows=[];images=[]
        for loc,x in aa.items():
            if x==bb.get(loc):continue
            other={identity(t) for t in tpl(bb.get(loc,b''))}
            for tex in tpl(x):
                hsh=identity(tex)
                if hsh in other:continue
                o,k,w,h,f,off,data,pal,ptype=tex
                label=f'{index}_{loc[0]}_{loc[1]}_{o:x}_{k}'
                row=[label,en,*loc,o,k,w,h,f,off,len(data),hsh,'']
                if hsh not in seen:
                    seen.add(hsh)
                    try:img=decode(tex)
                    except (ValueError,IndexError):row[-1]='decode_error'
                    else:
                        img.save(a.hedef/(label+'.png'));images.append((label,img))
                else:row[-1]='duplicate'
                rows.append(row)
        print(en,'different textures',len(rows),'unique exports',len(images))
        allrows+=rows
        for page in range(0,len(images),20):
            sheet=Image.new('RGB',(1200,1000),'#505050');draw=ImageDraw.Draw(sheet)
            for k,(label,img) in enumerate(images[page:page+20]):
                posx=(k%4)*300;posy=(k//4)*200;draw.text((posx+2,posy+2),label,fill='white')
                img=img.copy();img.thumbnail((292,174));sheet.paste(img,(posx+2,posy+22),img)
            sheet.save(a.hedef/f'sheet{index}_{page//20:02}.png')
    with (a.hedef/'inventory.csv').open('w',encoding='utf-8-sig',newline='') as file:
        writer=csv.writer(file);writer.writerow(['id','archive','group','item','tpl_offset','texture','width','height','format','payload_offset','payload_length','sha','note']);writer.writerows(allrows)
if __name__=='__main__':main()
